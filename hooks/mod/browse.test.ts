import type { On } from "claude-code"
import type { Engine } from "claude-code/testing"
import { describe, expect, test } from "claude-code/testing"

import type { Reply } from "./testing"
import { LISTED, TERMINAL, json, record } from "./testing"
import { viewing } from "./testing-view"

const DOWN: Reply = { exitCode: 5, stderr: "Jira cannot be reached\n" }
const ORDERS = "app.work/APP-1-orders"
const NUMBERS = "app.work/APP-3-number-orders"

/** A session in this version of Claude Code. */
function browsing(on: On, version = "2.1.357") {
    on("session.version", () => ({ value: { version, base: version } }))
    return viewing(on)
}

/** An item with two tags and two blockers, of which one is finished, among others. */
const MANY = {
    items: [
        record("APP-1", "Orders", { stage: "review", priority: "low" }),
        record("APP-2", "Sort orders", {
            priority: "medium",
            tags: ["cli", "work"],
            "blocked-by": [ORDERS, NUMBERS],
        }),
        record("APP-3", "Number orders", { stage: "completed" }),
        record("APP-4", "Print orders", { priority: "high" }),
    ],
}
/** The work list without its title, field and keys. */
const listed = (rows: string[]) =>
    rows.slice(
        rows.findIndex((row) => / · \d+/.test(row) && !/read at/.test(row))
    )

describe("/tcw-browse opens the work list", () => {
    for (const args of ["", "work", "  work "])
        test(`with "${args}": unfinished items under their stages, the most urgent first`, async ($, on) => {
            const { start, type, rows, all } = browsing(on)
            all.list = () => json(MANY)
            await start($)
            expect(await type($, "tcw-browse", args)).toEqual({})
            const shown = await rows($)
            expect(shown[0]).toBe("Work")
            expect(shown[1]).toMatch(/^3 unfinished of 4 · read at \d\d:\d\d/)
            expect(listed(shown)).toEqual([
                "spec · 2",
                "  APP-4  Print orders",
                "     high",
                "  APP-2  Sort orders",
                "     medium · cli, work · blocked by APP-1",
                "review · 1",
                "  APP-1  Orders",
                "     low",
                "1 finished: type a word to find it",
            ])
        })

    test("and with another word opens nothing, and says which there are", async ($, on) => {
        const { start, type, panes, runs } = browsing(on)
        await start($)
        const before = runs.length
        const { text } = (await type($, "tcw-browse", "wrok")) as {
            text: string
        }
        expect(text).toContain('no list called "wrok"')
        expect(text).toContain("/tcw-browse work")
        expect(panes).toEqual([])
        expect(runs).toHaveLength(before)
    })

    test("reads the list again, and shows the last one meanwhile", async ($, on) => {
        const { start, type, rows, all, lists, clock } = browsing(on)
        await start($)
        all.list = async () => {
            await clock.sleep(20_000)
            return json(MANY)
        }
        await type($, "tcw-browse")
        expect(lists()).toBe(2)
        const before = await rows($)
        expect(before[1]).toContain("reading…")
        expect(before).toContain("  APP-1  Orders")
        await clock.advance(20_000)
        const after = await rows($)
        expect(after[1]).not.toContain("reading…")
        expect(after).toContain("  APP-4  Print orders")
    })

    test("and is there at once while the first list is still being read", async ($, on) => {
        const { type, rows, all, clock } = browsing(on)
        all.list = async () => {
            await clock.sleep(20_000)
            return json(MANY)
        }
        await $.session.start(TERMINAL)
        await type($, "tcw-browse")
        const shown = await rows($)
        expect(shown[0]).toBe("Work")
        expect(shown).toContain("reading…")
        expect(shown.join("\n")).not.toContain("no work items")
        // No read may outlive its test, nor the one that follows it.
        all.list = () => json(MANY)
        await clock.advance(20_000)
    })
})

describe("the field", () => {
    const typed = async ($: Engine, on: On, text: string, version?: string) => {
        const session = browsing(on, version)
        session.all.list = () => json(MANY)
        await session.start($)
        await session.type($, "tcw-browse")
        await session.fill($, text)
        return session
    }

    test("narrows the list to what holds every word, finished items too", async ($, on) => {
        const { rows, lists } = await typed($, on, "NUMBER orders")
        const shown = await rows($)
        expect(shown[1]).toContain("1 of 4")
        expect(listed(shown)).toEqual([
            "completed · 1",
            "  APP-3  Number orders",
        ])
        expect(lists()).toBe(2)
    })

    test("is not given what is typed: that would replace the letters typed since", async ($, on) => {
        const { field, fill } = await typed($, on, "ord")
        const before = await field($)
        expect(before.props.value).toBe("")
        await fill($, "orders")
        const after = await field($)
        expect([after.key, after.props.value]).toEqual([before.key, ""])
    })

    test("keeps its text on Enter, which would empty it", async ($, on) => {
        const { submit, field } = await typed($, on, "zebra")
        const keys = [(await field($)).key]
        for (const _ of [1, 2]) {
            await submit($, "zebra")
            const { key, props } = await field($)
            expect(props.value).toBe("zebra")
            keys.push(key)
        }
        expect(new Set(keys).size).toBe(3)
    })

    test("says so when nothing matches, and names no key for an entry", async ($, on) => {
        const { rows } = await typed($, on, "orders zebra")
        const all = (await rows($)).join("\n")
        expect(all).toContain("Nothing here holds: orders zebra")
        expect(all).not.toContain("Down:")
        expect(all).not.toContain("finished")
    })

    test("has the keyboard first, and no button stands between it and the first entry", async ($, on) => {
        const { start, type, field, order } = browsing(on)
        await start($)
        await type($, "tcw-browse")
        const { key, props } = await field($)
        expect(props.autoFocus).toBe(true)
        const keys = await order($)
        expect(keys[keys.indexOf(key) + 1]).toBe(
            "entry 0 app.work/APP-2-sort-orders"
        )
    })

    test("gives the keyboard to the first entry on Enter, and opens nothing", async ($, on) => {
        const { submit, moves, rows } = await typed($, on, "orders")
        moves.length = 0
        await submit($, "orders")
        expect(moves).toEqual([
            `keyboard to entry 0 app.work/APP-4-print-orders`,
        ])
        const shown = await rows($)
        expect(shown[0]).toBe("Work")
        // Claude Code does not tell a mod of a move that the mod itself makes.
        expect(shown.join("\n")).toContain("Enter: open")
    })

    test("goes to the first match when a text and Enter arrive at once", async ($, on) => {
        const { start, type, paste, moves, all } = browsing(on)
        all.list = () => json(MANY)
        await start($)
        await type($, "tcw-browse")
        moves.length = 0
        await paste($, "sort")
        expect(moves).toEqual([
            `keyboard to entry 0 app.work/APP-2-sort-orders`,
        ])
    })

    test("does nothing on Enter when nothing matches", async ($, on) => {
        const { submit, moves } = await typed($, on, "zebra")
        moves.length = 0
        await submit($, "zebra")
        expect(moves).toEqual([])
    })
})

describe("/tcw-browse again, while the pane is still there", () => {
    for (const [name, args] of [
        ["with another list", "taxonomy"],
        ["with the same list", "work"],
    ] as const)
        test(`${name} has an empty field, and not the one with the old text`, async ($, on) => {
            const { start, type, fill, field, clock, rows } = browsing(on)
            await start($)
            await type($, "tcw-browse")
            const before = await field($)
            await fill($, "zebra")
            await clock.advance(1000)
            await type($, "tcw-browse", args)
            const after = await field($)
            expect(after.key).not.toBe(before.key)
            expect(after.props.value).toBe("")
            expect((await rows($)).join(" ")).not.toContain("zebra")
        })

    test("also after /clear, which empties what the mod kept", async ($, on) => {
        const { start, type, field, clock, forget } = browsing(on)
        await start($)
        await type($, "tcw-browse")
        const before = await field($)
        forget("pane")
        await clock.advance(1000)
        await type($, "tcw-browse")
        expect((await field($)).key).not.toBe(before.key)
    })
})

describe("when the list changes while the keyboard is on an entry", () => {
    /** The keyboard is on APP-1, the second of three entries. */
    const onOrders = async ($: Engine, on: On) => {
        const session = browsing(on)
        session.all.list = () => json(MANY_IN_SPEC)
        await session.start($)
        await session.type($, "tcw-browse")
        await session.tabTo($, ORDERS)
        session.moves.length = 0
        return session
    }
    const MANY_IN_SPEC = {
        items: [
            record("APP-2", "Sort orders"),
            record("APP-1", "Orders"),
            record("APP-4", "Print orders"),
        ],
    }
    const URGENT = record("APP-9", "Urgent", { priority: "highest" })
    const MORE = { items: [...MANY_IN_SPEC.items, URGENT] }

    test("it stays on that entry, by r", async ($, on) => {
        const { press, all, moves, order } = await onOrders($, on)
        all.list = () => json(MORE)
        await press($, "read again")
        expect(moves).toEqual([`keyboard to entry 2 ${ORDERS}`])
        expect(await order($)).toContain(`entry 2 ${ORDERS}`)
    })

    test("and by a command that an agent ran, time after time", async ($, on) => {
        const { run, all, moves } = await onOrders($, on)
        all.list = () => json(MORE)
        await run($, "tcw work new x")
        all.list = () => json(MANY_IN_SPEC)
        await run($, "tcw work discard APP-9 --reason x")
        expect(moves).toEqual([
            `keyboard to entry 2 ${ORDERS}`,
            `keyboard to entry 1 ${ORDERS}`,
        ])
    })

    test("it is not moved when the entry has the same place", async ($, on) => {
        const { press, all, moves } = await onOrders($, on)
        all.list = () => json({ items: MANY_IN_SPEC.items.slice(0, 2) })
        await press($, "read again")
        expect(moves).toEqual([])
    })

    test("it goes to the field when the entry is gone", async ($, on) => {
        const { press, all, moves, field, rows } = await onOrders($, on)
        all.list = () => json({ items: [MANY_IN_SPEC.items[0], URGENT] })
        await press($, "read again")
        expect(moves).toEqual([`keyboard to ${(await field($)).key}`])
        expect((await rows($)).join("\n")).toContain("Type to find")
    })

    test("it stays in the field, and on a button", async ($, on) => {
        const { run, all, moves, field, tabTo } = await onOrders($, on)
        await tabTo($, (await field($)).key)
        moves.length = 0
        all.list = () => json(MORE)
        await run($, "tcw work new x")
        await tabTo($, "read again")
        moves.length = 0
        all.list = () => json(MANY_IN_SPEC)
        await run($, "tcw work new x")
        expect(moves).toEqual([])
    })

    test("it stays where the person moved it while the list was read", async ($, on) => {
        const { press, all, moves, clock, tabTo } = await onOrders($, on)
        all.list = async () => {
            await clock.sleep(5000)
            return json(MORE)
        }
        await press($, "read again", false)
        await tabTo($, "app.work/APP-4-print-orders")
        moves.length = 0
        await clock.advance(5000)
        expect(moves).toEqual([
            "keyboard to entry 3 app.work/APP-4-print-orders",
        ])
    })

    test("it stays in what was opened meanwhile", async ($, on) => {
        const { press, all, moves, clock } = await onOrders($, on)
        all.list = async () => {
            await clock.sleep(5000)
            return json(MORE)
        }
        await press($, "read again", false)
        await press($, "APP-1  Orders")
        moves.length = 0
        await clock.advance(5000)
        expect(moves).toEqual([])
    })

    test("it stays on an entry that was opened and left, and whose answer gives it another place", async ($, on) => {
        const { press, all, moves, clock } = await onOrders($, on)
        const item = record("APP-1", "Orders", { priority: "highest" })
        all.show = async () => {
            await clock.sleep(5000)
            return json({ item, request: "", comments: [], documents: [] })
        }
        await press($, "APP-1  Orders", false)
        await press($, "back", false)
        expect(moves.at(-1)).toBe(`keyboard to entry 1 ${ORDERS}`)
        await clock.advance(5000)
        expect(moves.at(-1)).toBe(`keyboard to entry 0 ${ORDERS}`)
    })
})

describe("the line of keys names only what does something where the keyboard is", () => {
    const keysOf = (rows: string[]) =>
        rows.filter((row) => /Esc:|read again/.test(row)).join(" | ")

    test("in the field, letters are typed: no r, and no Enter for opening", async ($, on) => {
        const { start, type, rows } = browsing(on)
        await start($)
        await type($, "tcw-browse")
        const keys = keysOf(await rows($))
        expect(keys).toBe(
            "read again | Type to find · Down: first entry · Esc: close"
        )
    })

    test("on an entry", async ($, on) => {
        const { start, type, rows, tabTo, element, field, order } = browsing(on)
        await start($)
        await type($, "tcw-browse")
        const before = await order($)
        const hotkey = async () =>
            (await element($, "read again"))?.props.hotkey
        expect(await hotkey()).toBeUndefined()
        await tabTo($, ORDERS)
        expect(await hotkey()).toBe("r")
        // Claude Code keeps the keyboard's place by its number, so none may be added.
        expect(await order($)).toEqual(before)
        expect(keysOf(await rows($))).toBe(
            "read again | Enter: open · Tab, Shift+Tab: move · Esc: close"
        )
        await tabTo($, (await field($)).key)
        expect(keysOf(await rows($))).toContain("Type to find")
        // On a button, Enter opens nothing.
        await tabTo($, "read again")
        expect(keysOf(await rows($))).toBe(
            "read again | Tab, Shift+Tab: move · Esc: close"
        )
    })

    const LONG = {
        items: Array.from({ length: 30 }, (_, at) => record(`APP-${at}`, "x")),
    }

    test("scrolling when there is more than fits", async ($, on) => {
        const { start, type, rows, all } = browsing(on)
        all.list = () => json(LONG)
        await start($)
        await type($, "tcw-browse")
        expect(keysOf(await rows($))).toContain("PgUp, PgDn: scroll")
    })

    test("but before 2.1.337 only once an entry has the keyboard", async ($, on) => {
        const { start, type, rows, all, tabTo } = browsing(on, "2.1.336")
        all.list = () => json(LONG)
        await start($)
        await type($, "tcw-browse")
        expect(keysOf(await rows($))).not.toContain("PgDn")
        await tabTo($, "app.work/APP-0-x")
        expect(keysOf(await rows($))).toContain("PgUp, PgDn: scroll")
    })

    test("Escape goes to the prompt where the list is beside the chat", async ($, on) => {
        const { start, type, rows } = browsing(on)
        await start($)
        await type($, "tcw-browse")
        expect(keysOf(await rows($, { placement: "dock" }))).toContain(
            "Esc: prompt"
        )
    })

    test("without the keyboard, only how to get it", async ($, on) => {
        const { start, type, rows } = browsing(on)
        await start($)
        await type($, "tcw-browse")
        const shown = await rows($, { isFocused: false })
        expect(shown.join("\n")).not.toContain("Esc: ")
        expect(shown.join("\n")).toContain("What you type goes to the prompt.")
    })
})

describe("an entry", () => {
    test("opens the item, and b returns to the same search with the keyboard on it", async ($, on) => {
        const { start, type, fill, press, rows, moves, shows, lists } =
            browsing(on)
        await start($)
        await type($, "tcw-browse")
        await fill($, "number")
        await press($, "APP-3  Number orders")
        expect(shows()).toEqual([NUMBERS])
        expect((await rows($)).join("\n")).toContain("People cannot find")
        const read = lists()
        moves.length = 0
        await press($, "back")
        const shown = await rows($)
        expect(shown).toContain("Find number")
        expect(shown).toContain("  APP-3  Number orders")
        expect(moves).toEqual([`keyboard to entry 0 ${NUMBERS}`])
        expect(lists()).toBe(read)
    })

    test("that is no longer there gives the keyboard to the field", async ($, on) => {
        const { start, type, press, moves, all, run, field } = browsing(on)
        await start($)
        await type($, "tcw-browse")
        await press($, "APP-1  Orders")
        all.list = () => json({ items: LISTED.items.slice(1) })
        await run($, "tcw work discard APP-1 --reason x")
        moves.length = 0
        await press($, "back")
        expect(moves).toEqual([`keyboard to ${(await field($)).key}`])
    })

    test("has lines cut to the pane, with room for what Claude Code keeps", async ($, on) => {
        const { start, type, rows, all } = browsing(on)
        const title = "A title 数字 ".repeat(40).trim()
        all.list = () =>
            json({
                items: [
                    record("APP-1", title, { tags: Array(60).fill("tag") }),
                ],
            })
        await start($)
        await type($, "tcw-browse")
        for (const bodyColumns of [40, 76, 160]) {
            const [, name = "", more = ""] = listed(
                await rows($, { bodyColumns })
            )
            expect(name).toEndWith("…")
            expect(more).toEndWith("…")
            const wide = name.match(/[数字]/g)?.length ?? 0
            expect(name.length + wide).toBeLessThanOrEqual(bodyColumns - 3)
            expect(name.length + wide).toBeGreaterThan(bodyColumns - 6)
            expect(more.length).toBe(bodyColumns - 3)
        }
        // More than Claude Code would draw of 100 entries.
        const [, name = ""] = listed(await rows($, { bodyColumns: 1000 }))
        expect(name.length).toBeLessThanOrEqual(300)
    })
})

describe("a long list", () => {
    const items = (count: number) =>
        Array.from({ length: count }, (_, at) =>
            record(`APP-${at}`, at < 240 ? "match" : "other", {
                stage: at % 2 === 0 ? "plan" : "qa",
                tags: ["a-tag", "another-tag"],
            })
        )

    test("draws 100 entries, and says how many of a stage and of all are not there", async ($, on) => {
        const { start, type, rows, all, fill } = browsing(on)
        all.list = () => json({ items: items(300) })
        await start($)
        await type($, "tcw-browse")
        const before = await rows($)
        expect(before).toContain("plan · 100 of 150")
        expect(before.at(-1)).toBe("200 more: type a word to find them")
        await fill($, "match")
        const shown = await rows($)
        expect(shown[1]).toContain("240 of 300")
        expect(shown.filter((row) => row.startsWith("  APP-"))).toHaveLength(
            100
        )
        expect(shown).toContain("plan · 100 of 120")
        expect(shown.at(-1)).toBe("140 more: type another word to find them")
    })

    test("is drawn also when every line is as long as can be", async ($, on) => {
        const { start, type, rows, all } = browsing(on)
        all.list = () =>
            json({
                items: items(210).map((one) => ({
                    ...one,
                    title: '"quoted" '.repeat(60),
                    tags: ['"tag" '.repeat(100)],
                })),
            })
        await start($)
        await type($, "tcw-browse")
        const shown = await rows($, { bodyColumns: 400 })
        expect(shown.filter((row) => row.startsWith("  APP-"))).toHaveLength(
            100
        )
    })
})

describe("when there is nothing to list", () => {
    test("a project without items says so", async ($, on) => {
        const { start, type, rows, all } = browsing(on)
        all.list = () => json({ items: [] })
        await start($)
        await type($, "tcw-browse")
        const text = (await rows($)).join("\n")
        expect(text).toContain("This project has no work items.")
        expect(text).not.toContain("Down:")
    })

    test("a list that failed says why, alone when there was none before", async ($, on) => {
        const { start, type, rows, all } = browsing(on)
        all.list = () => ({
            exitCode: 2,
            stderr: "this project has no work store\n",
        })
        await start($)
        await type($, "tcw-browse")
        const text = (await rows($)).join("\n")
        expect(text).toContain("this project has no work store")
        expect(text).not.toContain("no work items")
        expect(text).not.toContain("0 of 0")
        expect(text).not.toContain("reading…")
    })

    test("a list that failed stands under the message, with its time", async ($, on) => {
        const { start, type, rows, all } = browsing(on)
        await start($)
        all.list = () => DOWN
        await type($, "tcw-browse")
        const shown = await rows($)
        expect(shown[1]).toMatch(/^3 unfinished of 4 · read at/)
        expect(shown[3]).toBe("Jira cannot be reached")
        expect(shown).toContain("  APP-1  Orders")
    })

    test("only finished items are counted, and found", async ($, on) => {
        const { start, type, rows, all } = browsing(on)
        all.list = () => json({ items: [LISTED.items[2]] })
        await start($)
        await type($, "tcw-browse")
        const shown = await rows($)
        expect(shown.at(-1)).toBe("1 finished: type a word to find it")
        expect(shown.join("\n")).not.toContain("no work items")
    })
})

describe("tcw is asked", () => {
    test("not at all in 10 minutes with the list open", async ($, on) => {
        const { start, type, runs, clock } = browsing(on)
        await start($)
        await type($, "tcw-browse")
        const before = runs.length
        await clock.advance(600_000)
        expect(runs).toHaveLength(before)
    })

    test("for the list again by r on an entry", async ($, on) => {
        const { start, type, press, tabTo, lists, all, rows } = browsing(on)
        await start($)
        await type($, "tcw-browse")
        await tabTo($, ORDERS)
        all.list = () => json(MANY)
        const before = lists()
        await press($, "read again")
        expect(lists()).toBe(before + 1)
        expect(await rows($)).toContain("  APP-4  Print orders")
    })
})

describe("the top", () => {
    /** The keys of the fields and buttons in the part that scrolls by itself. */
    const scrolled = async (
        $: Engine,
        on: On,
        version: string,
        more: object = {}
    ) => {
        const session = browsing(on, version)
        await session.start($)
        await session.type($, "tcw-browse")
        const boxes = await session.boxes($, more)
        return boxes
            .filter(({ props }) => props.overflowY === "scroll")
            .map(({ text }) => text)
    }

    test("stays in place while the entries scroll, from 2.1.337 on", async ($, on) => {
        const [part = "", ...others] = await scrolled($, on, "2.1.337")
        expect(others).toEqual([])
        expect(part).toContain("APP-1  Orders")
        expect(part).not.toContain("Work")
    })

    test("scrolls with the rest before that", async ($, on) => {
        expect(await scrolled($, on, "2.1.336")).toEqual([])
    })

    test("leaves the few rows above the prompt to the field and the entries", async ($, on) => {
        const { start, type, rows, tabTo } = browsing(on, "2.1.299")
        await start($)
        await type($, "tcw-browse")
        await tabTo($, ORDERS)
        const shown = await rows($, {
            placement: "inline",
            scroll: { offset: 0, bodyRows: 6 },
        })
        expect(shown[3]).toBe("Find ")
        expect(shown[5]).toBe("  APP-2  Sort orders")
        expect(shown.at(-1)).toContain("Esc: close")
    })

    test("gives a long message one of those rows, and the whole of it after the entries", async ($, on) => {
        const { start, type, rows, all } = browsing(on, "2.1.299")
        const long = `The parent is missing:\n${"look for it ".repeat(20)}here`
        await start($)
        all.list = () => ({ exitCode: 5, stderr: long })
        await type($, "tcw-browse")
        const small = { offset: 0, bodyRows: 6 }
        const shown = await rows($, { placement: "inline", scroll: small })
        const said = shown.filter((row) => row.includes("parent is missing"))
        expect(said[0]).toMatch(/^The parent is missing: look for it .*…$/)
        expect(said[0]?.length).toBeLessThanOrEqual(80)
        expect(shown.indexOf("Find ")).toBe(shown.indexOf(said[0] ?? "") + 1)
        const end = shown.join("\n").lastIndexOf("look for it here")
        expect(end).toBeGreaterThan(shown.join("\n").indexOf("  APP-1  Orders"))

        const beside = await rows($)
        const whole = beside.join("\n")
        expect(whole.match(/parent is missing/g)).toHaveLength(1)
        expect(whole).toContain("look for it here")
    })

    test("says a short message once there", async ($, on) => {
        const { start, type, text, all } = browsing(on, "2.1.299")
        await start($)
        all.list = () => DOWN
        await type($, "tcw-browse")
        const small = { offset: 0, bodyRows: 6 }
        const shown = await text($, { placement: "inline", scroll: small })
        expect(shown.match(/Jira cannot be reached/g)).toHaveLength(1)
    })
})

test("the button for the whole window, which comes and goes, stands after the entries", async ($, on) => {
    const { start, type, order } = browsing(on)
    await start($)
    await type($, "tcw-browse")
    const inline = { placement: "inline", scroll: { offset: 0, bodyRows: 6 } }
    const unfocused = await order($, { ...inline, isFocused: false })
    const focused = await order($, inline)
    expect(unfocused).not.toContain("whole window")
    expect(focused).toEqual([...unfocused, "whole window"])
})

test("where no item was mentioned, the picker says where all of them are", async ($, on) => {
    const { start, type, text } = browsing(on)
    await start($)
    await type($, "tcw-work-item")
    expect(await text($)).toContain("/tcw-browse")
})

describe("there is no /tcw-browse", () => {
    /** What was registered, and whether the command went on to Claude Code. */
    const tried = async ($: Engine, on: On, how: object, root?: string) => {
        const session = viewing(on, ["terminal"], root)
        await $.session.start({ ...TERMINAL, ...how } as typeof TERMINAL)
        await session.clock.settle()
        await session.type($, "tcw-browse")
        return [session.registered, session.commands, session.runs]
    }
    const NONE = [[], ["tcw-browse"], []]

    test(
        "with the interface off",
        { options: { interface: false } },
        async ($, on) => {
            expect(await tried($, on, {})).toEqual(NONE)
        }
    )

    test("under claude -p", async ($, on) => {
        const headless = { surface: null, isInteractive: false }
        expect(await tried($, on, headless)).toEqual(NONE)
    })

    test("outside a TCW project", async ($, on) => {
        expect(await tried($, on, {}, "/elsewhere")).toEqual(NONE)
    })
})
