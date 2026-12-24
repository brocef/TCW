import { describe, expect, test } from "claude-code/testing"

import { FULL_ITEM, LISTED, json, record } from "./testing"
import { viewing } from "./testing-view"

const ID = "app.work/APP-2-sort-orders"
const STAGE = "tcw work stage prompt spec APP-2"
const NO_ITEM = "This session has no work item now."

/** What `tcw work show` prints for the item once it is at another stage. */
const at = (stage: string, more: object = {}) =>
    json({ ...FULL_ITEM, item: { ...FULL_ITEM.item, stage, ...more } })

describe("the view", () => {
    test("shows the item in hand, its blockers with their stages, and its documents", async ($, on) => {
        const { start, run, type, text, shows, clock } = viewing(on)
        await start($)
        await run($, STAGE)
        expect(shows()).toEqual([])
        await type($)
        expect(shows()).toEqual([ID])
        const words = (await text($)).split("\n").map((line) => line.trim())
        const time = new Date(clock.now()).toLocaleTimeString([], {
            hour: "2-digit",
            minute: "2-digit",
        })
        for (const said of [
            "Working on: Sort orders",
            `APP-2 · spec · read at ${time}`,
            "Blocked by",
            "APP-3  Number orders (completed)",
            "Documents",
            "spec",
            "review round 2, accepted",
        ])
            expect(words, said).toContain(said)
        expect(words.join()).not.toContain("People cannot find")
    })

    test("says what brings an item in hand while there is none", async ($, on) => {
        const { start, type, text, shows } = viewing(on)
        await start($)
        await type($)
        const words = await text($)
        expect(words).toContain("Progress of work")
        expect(words).toContain(NO_ITEM)
        expect(shows()).toEqual([])
    })

    test("has no item once it is completed", async ($, on) => {
        const { start, run, type, text, all } = viewing(on)
        await start($)
        await run($, STAGE)
        await type($)
        expect(await text($)).toContain("Sort orders")
        const { items } = LISTED
        all.list = () =>
            json({
                items: items.map((one) => ({ ...one, stage: "completed" })),
            })
        all.show = () => at("completed")
        await run($, "tcw work advance APP-2")
        expect(await text($)).toContain(NO_ITEM)
    })

    test("opens a document and a blocker, and b returns without reading again", async ($, on) => {
        const { start, run, type, text, press, shows } = viewing(on)
        await start($)
        await run($, STAGE)
        await type($)
        await press($, "spec")
        expect(await text($)).toContain("Its words.")
        await press($, "back")
        expect(await text($)).toContain("APP-3  Number orders (completed)")
        expect(shows()).toHaveLength(1)
        await press($, "APP-3  Number orders (completed)")
        await press($, "back")
        expect(await text($)).toContain("review round 2, accepted")
        expect(shows()).toHaveLength(2)
    })

    test("says why the last move did not happen, and when", async ($, on) => {
        const { start, run, type, text, tool, clock, panes } = viewing(on)
        await start($)
        tool.answer = () => ({
            result: "",
            isError: true,
            text: `Exit code 3\n${"x".repeat(3000)}\nno plan is written`,
        })
        await run($, "tcw work advance APP-2")
        const time = new Date(clock.now()).toLocaleTimeString([], {
            hour: "2-digit",
            minute: "2-digit",
        })
        await clock.advance(600_000)
        await type($)
        const words = (await text($)).split("\n")
        const said = words.indexOf(
            `The last move did not change the stage, at ${time}:`
        )
        expect(said).toBeGreaterThan(-1)
        expect(words).toContain("no plan is written")
        expect(words.join("\n").match(/x+/g)?.at(-1)).toHaveLength(1981)
        panes.length = 0
        await clock.advance(2 * 86_400_000)
        await type($)
        const day = new Date(clock.now() - 2 * 86_400_000).toLocaleDateString(
            [],
            { month: "short", day: "numeric" }
        )
        expect(await text($)).toContain(`the stage, at ${day}, ${time}:`)
        tool.answer = () => ({ result: {}, text: "plan" })
        await run($, "tcw work advance APP-2")
        expect(await text($)).not.toContain("did not change the stage")
    })

    test("does not say so any more once the item was read at another stage", async ($, on) => {
        const { start, run, type, text, tool, all, press } = viewing(on)
        await start($)
        tool.answer = () => ({ result: "", isError: true, text: "Exit code 3" })
        await run($, "tcw work advance APP-2")
        await type($)
        expect(await text($)).toContain("did not change the stage")
        // Moved in Jira, whose search still gives the old stage.
        all.show = () => at("plan")
        await press($, "read again")
        expect(await text($)).toContain("APP-2 · plan · read at")
        expect(await text($)).not.toContain("did not change the stage")
    })

    test("says so when a refused command printed nothing", async ($, on) => {
        const { start, run, type, text, tool } = viewing(on)
        await start($)
        tool.answer = () => ({ result: "", isError: true, text: "Exit code 3" })
        await run($, "tcw work advance APP-2")
        await type($)
        expect(await text($)).toContain("The command printed nothing.")
    })

    test("turns to another item that comes in hand, also behind a document", async ($, on) => {
        const { start, run, type, text, press, shows, all } = viewing(on)
        all.show = (name) =>
            name.includes("APP-4")
                ? json({
                      ...FULL_ITEM,
                      item: record("APP-4", "Sort by customer"),
                  })
                : json(FULL_ITEM)
        await start($)
        await type($)
        await run($, STAGE)
        expect(await text($)).toContain("Sort orders")
        await press($, "spec")
        await run($, "tcw work stage prompt spec APP-4")
        expect(await text($)).toContain("Its words.")
        await press($, "back")
        expect(await text($)).toContain("Sort by customer")
        expect(shows()).toEqual([ID, "app.work/APP-4-sort-by-customer"])
    })
})

describe("the line of keys names only what does something there", () => {
    const SCROLL = "PgUp, PgDn: scroll if there is more"
    const OPEN = "Tab: choose, Enter: open"

    test("with something to open, in the width of the small box at 80 columns", async ($, on) => {
        const { start, run, type, text } = viewing(on)
        await start($)
        await run($, STAGE)
        await type($)
        const words = (await text($)).split("\n")
        const line = `${OPEN} · ${SCROLL} · Esc: close`
        expect(words).toContain(line)
        // Beside the chat the view stays when the keyboard goes back to the prompt.
        expect(await text($, { placement: "dock" })).toContain(
            `${OPEN} · ${SCROLL} · Esc: prompt`
        )
        expect(line.length).toBeLessThanOrEqual(76)
    })

    test("without an item, a document or another session's item to open", async ($, on) => {
        const { start, type, press, text, put, areOpen } = viewing(on)
        await start($)
        await type($)
        expect(await text($)).toContain(`\n${SCROLL} · Esc: close`)
        expect(await text($)).not.toContain("Enter")
        put("s2", { item: null, stage: null })
        put("s3", { project: "lib" })
        areOpen({ sessionId: "s2" }, { sessionId: "s3" })
        await press($, "read again")
        expect(await text($)).toContain("no work item")
        expect(await text($)).not.toContain("Enter")
        await press($, "show all projects")
        expect(await text($)).toContain(`${OPEN} · ${SCROLL}`)
        await press($, "show this project only")
        put("s4")
        await press($, "read again")
        expect(await text($)).toContain(`${OPEN} · ${SCROLL}`)
    })

    test("with an item that has only a parent and children, which the view does not show", async ($, on) => {
        const { start, run, type, text, all } = viewing(on)
        all.show = () =>
            json({
                ...FULL_ITEM,
                item: { ...FULL_ITEM.item, "blocked-by": [] },
                documents: [],
            })
        await start($)
        await run($, STAGE)
        await type($)
        expect(await text($)).toContain("Working on")
        expect(await text($)).not.toContain("Enter: open")
    })

    test("in an item that leads nowhere", async ($, on) => {
        const { start, type, text, all } = viewing(on)
        const alone = { parent: null, children: [], "blocked-by": [] }
        all.show = () =>
            json({
                ...FULL_ITEM,
                item: { ...FULL_ITEM.item, ...alone },
                documents: [],
            })
        await start($)
        await type($, "tcw-work-item", "APP-2")
        expect(await text($)).toContain("No documents")
        expect(await text($)).not.toContain("Enter: open")
        all.show = () => json(FULL_ITEM)
        await type($, "tcw-work-item", "APP-2")
        expect(await text($)).toContain("Enter: open")
    })

    test("in a document that was opened from it, where nothing can be opened", async ($, on) => {
        const { start, run, type, press, text } = viewing(on)
        await start($)
        await run($, STAGE)
        await type($)
        await press($, "spec")
        expect(await text($)).toContain("Its words.")
        expect(await text($)).not.toContain("Enter: open")
    })
})

test("in the small box above the prompt no row is left empty before the item", async ($, on) => {
    const { start, run, type, gapOf } = viewing(on)
    await start($)
    await run($, STAGE)
    await type($)
    expect(await gapOf($, { placement: "inline" })).toBe(0)
    expect(await gapOf($)).toBe(1)
})

/** What this session tells the others of its item. */
const told = (store: Map<string, unknown>) => {
    const { stage, isBlocked } = store.get("session:s1") as Record<
        string,
        unknown
    >
    return [stage, isBlocked]
}

test("a later list counts again, once the item was read at another stage", async ($, on) => {
    const { start, run, type, all, panes, store } = viewing(on)
    await start($)
    await run($, STAGE)
    all.show = () => at("plan")
    await type($)
    expect(told(store)[0]).toBe("plan")
    panes.length = 0
    // Another session sent it back, and this list was asked for after that.
    await run($, "tcw work edit APP-3 --tag cli")
    expect(told(store)[0]).toBe("spec")
})

test("what was read counts for more than what a move printed before", async ($, on) => {
    const { start, run, type, all, store, tool, panes } = viewing(on)
    await start($)
    tool.answer = () => ({ result: "", text: "plan" })
    await run($, "tcw work advance APP-2")
    expect(told(store)[0]).toBe("plan")
    // Sent back meanwhile, so the list is right again and not late.
    all.show = () => at("spec")
    await type($)
    expect(told(store)[0]).toBe("spec")
    // A list read later, with the view closed, does not bring the printed one back.
    panes.length = 0
    tool.answer = () => ({ result: "", text: "" })
    await run($, "tcw work edit APP-3 --tag cli")
    expect(told(store)[0]).toBe("spec")
})

test("the others learn that a blocker is finished when it was read", async ($, on) => {
    const { start, run, type, all, store } = viewing(on)
    all.list = () =>
        json({
            items: [
                FULL_ITEM.item,
                record("APP-3", "Number orders", { stage: "review" }),
            ],
        })
    await start($)
    await run($, STAGE)
    expect(told(store)).toEqual(["spec", true])
    all.show = () =>
        json({
            ...FULL_ITEM,
            item: record("APP-3", "Number orders", { stage: "completed" }),
        })
    await type($, "tcw-work-item", "APP-3")
    expect(told(store)).toEqual(["spec", false])
})

describe("the item is read again", () => {
    test("after a command that changes an item, while the view is on screen", async ($, on) => {
        const { start, run, type, press, shows, text, all } = viewing(on)
        await start($)
        await run($, STAGE)
        await run($, "tcw work edit APP-2 --title x")
        expect(shows()).toHaveLength(0)
        await type($)
        all.show = () => at("qa", { title: "New title" })
        await run($, "tcw work edit APP-2 --title x")
        expect(shows()).toHaveLength(2)
        expect(await text($)).toContain("New title")
        await run($, "git status")
        await run($, STAGE)
        expect(shows()).toHaveLength(2)
        await press($, "spec")
        await run($, "tcw work edit APP-2 --title x")
        expect(shows()).toHaveLength(2)
    })

    test("not once the view is closed, also when another item comes in hand", async ($, on) => {
        const { start, run, type, text, shows, panes } = viewing(on)
        await start($)
        await run($, STAGE)
        await type($)
        panes.length = 0
        await run($, "tcw work edit APP-2 --title x")
        await run($, "tcw work stage prompt spec APP-4")
        expect(shows()).toEqual([ID])
        await type($)
        expect(shows()).toEqual([ID, "app.work/APP-4-sort-by-customer"])
        expect(await text($)).toContain("Sort orders")
    })

    test("on r, with the list of items for the blockers' stages", async ($, on) => {
        const { start, run, type, press, text, shows, lists, all } = viewing(on)
        await start($)
        await run($, STAGE)
        await type($)
        all.list = () =>
            json({
                items: [
                    FULL_ITEM.item,
                    record("APP-3", "Number orders", { stage: "review" }),
                ],
            })
        const before = lists()
        await press($, "read again")
        expect(shows()).toHaveLength(2)
        expect(lists()).toBe(before + 1)
        expect(await text($)).toContain("APP-3  Number orders (review)")
    })

    test("at no other time, and nothing is asked of tcw while it is open", async ($, on) => {
        const { start, run, type, runs, clock } = viewing(on)
        await start($)
        await run($, STAGE)
        await type($)
        const before = runs.length
        await clock.advance(600_000)
        expect(runs).toHaveLength(before)
    })

    test("and what was read stays in a list that was asked for before it", async ($, on) => {
        const kept: { items: { id: string; title: string }[] }[] = []
        const { start, run, type, all, clock } = viewing(on)
        on("state.set", { plugin: "tcw", key: "items" }, (_, e, next) => {
            kept.push(e.value.value as never)
            return next(e)
        })
        await start($)
        await run($, STAGE)
        all.list = async () => {
            await clock.sleep(3000)
            return json(LISTED)
        }
        all.show = () => at("spec", { title: "New title" })
        await run($, "tcw work edit APP-2 --title 'New title'")
        await type($)
        await clock.advance(3000)
        expect(kept.at(-1)?.items.find(({ id }) => id === ID)?.title).toBe(
            "New title"
        )
    })

    test("and what was read corrects the label, against a list that is late", async ($, on) => {
        const { start, run, type, all, press, text, clock } = viewing(on)
        on("ui.render", { component: "SessionMode" }, ($, e) => {
            const { Text } = $.ui.resolve(e)
            return Text({ children: e.props.modes.join(" & ") })
        })
        const label = async () => {
            const ui = await $.ui.mount({
                plugin: "tcw",
                surface: "terminal",
                component: "SessionMode",
                requestId: "session-mode",
                props: { modes: [] },
            } as never)
            const found = await ui.findAll({ type: "Text" })
            await ui.unmount()
            return found[0]?.text ?? ""
        }
        await start($)
        await run($, STAGE)
        expect(await label()).toBe("APP-2 spec")
        // Moved in Jira. Its search still gives the old stage.
        all.show = () => at("plan")
        await type($)
        expect(await label()).toBe("APP-2 plan")
        await press($, "read again")
        expect(await label()).toBe("APP-2 plan")
        expect(await text($)).toContain("APP-2 · plan · read at")
        // A list that was asked for before the item was read, and comes after it.
        all.list = async () => {
            await clock.sleep(3000)
            return json(LISTED)
        }
        all.show = () => at("qa")
        const pressed = press($, "read again")
        while ((await label()) !== "APP-2 qa") await clock.settle()
        await clock.advance(3000)
        await pressed
        expect(await label()).toBe("APP-2 qa")
    })
})

test(
    "the view closes when the setting is turned off in a running session",
    { options: { progress: false } },
    async ($, on) => {
        const { start, closed } = viewing(on)
        const before = {
            shape: "pane-2",
            value: { trail: [{ kind: "progress", id: ID }], copies: [] },
        }
        // What the mod left there before it was loaded again.
        on("state.get", { plugin: "tcw", key: "pane" }, async (_, e, next) => {
            const read = await next(e)
            return read.deny === undefined && read.value.version === 0
                ? { value: { ...read.value, value: before as never } }
                : read
        })
        await start($)
        expect(closed).toEqual(["tcw"])
    }
)

test("another project's item is read when the view opens, and its label gets the rest", async ($, on) => {
    const { start, run, type, text, all, shows } = viewing(on)
    const id = "lib.work/LIB-4-read-files"
    all.show = () =>
        json({
            ...FULL_ITEM,
            item: { ...record("LIB-4", "Read files"), "full-id": id },
        })
    await start($)
    await run($, `tcw work stage prompt spec ${id}`)
    await type($)
    expect(shows()).toEqual([id])
    expect(await text($)).toContain("LIB-4 · spec · read at")
})

test("without Jira the documents are still there, and the reason", async ($, on) => {
    const { start, run, type, text, all } = viewing(on)
    await start($)
    await run($, STAGE)
    all.show = () => ({ exitCode: 5, stderr: "Jira cannot be reached\n" })
    await type($)
    const words = await text($)
    expect(words).toContain("Jira cannot be reached")
    expect(words).toContain("review round 2, accepted")
    expect(words).toContain("APP-2 · spec · not read yet")
})

describe("the command", () => {
    test("is there in a TCW project, and runs while Claude answers", async ($, on) => {
        const { start, registered } = viewing(on)
        await start($)
        expect(
            registered.find(({ name }) => name === "tcw-progress")
        ).toMatchObject({ immediate: true })
    })

    for (const setting of ["progress", "interface"])
        test(
            `is not there with the ${setting} setting off`,
            { options: { [setting]: false } },
            async ($, on) => {
                const { start, type, registered, commands } = viewing(on)
                await start($)
                const names = registered.map(({ name }) => name)
                expect(names).not.toContain("tcw-progress")
                expect(names.includes("tcw-work-item")).toBe(
                    setting === "progress"
                )
                await type($)
                expect(commands).toEqual(["tcw-progress"])
            }
        )

    test("is Claude Code's to answer outside a TCW project", async ($, on) => {
        const { start, type, commands } = viewing(on, ["terminal"], "/else")
        await start($)
        await type($)
        expect(commands).toEqual(["tcw-progress"])
    })
})

test("with no item and a list of items that cannot be read, the view says why", async ($, on) => {
    const { start, run, type, text, all } = viewing(on)
    all.list = () => ({ exitCode: 5, stderr: "Jira cannot be reached" })
    await start($)
    await run($, STAGE)
    await type($)
    const words = await text($)
    expect(words).toContain(NO_ITEM)
    expect(words).toContain("Jira cannot be reached")
})

test("until the subagents and sessions were read, the view says that it looks for them", async ($, on) => {
    const { start, type, text, claude, clock } = viewing(on)
    const LOOKS = "Looking for subagents and other sessions…"
    await start($)
    const { answer } = claude
    claude.answer = async () => {
        await clock.sleep(3000)
        return answer()
    }
    await type($)
    expect(await text($)).toContain(LOOKS)
    await clock.advance(3000)
    expect(await text($)).not.toContain(LOOKS)
    expect(await text($)).toContain("No other session is known.")
})

describe("a pane that /clear emptied", () => {
    const seen = async (
        { start, run, type, text, forget }: ReturnType<typeof viewing>,
        $: Parameters<ReturnType<typeof viewing>["text"]>[0]
    ) => {
        await start($)
        await run($, STAGE)
        await type($, "tcw-work-item", "APP-2")
        forget("pane")
        return text($)
    }

    test("says how to fill it again and how to close it", async ($, on) => {
        const words = await seen(viewing(on), $)
        expect(words).toContain(
            "type /tcw-progress, /tcw-browse or /tcw-work-item."
        )
        expect(words).toContain(
            "To close it, press Ctrl+X, then Tab, and then Ctrl+X, then X."
        )
    })

    test(
        "names no command that is turned off",
        { options: { progress: false } },
        async ($, on) => {
            const words = await seen(viewing(on), $)
            expect(words).toContain("type /tcw-browse or /tcw-work-item.")
            expect(words).not.toContain("tcw-progress")
        }
    )
})
