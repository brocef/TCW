import type { On, RenderSurface } from "claude-code"
import type { Engine } from "claude-code/testing"
import { describe, expect, test } from "claude-code/testing"

import type { Reply } from "./testing"
import { showing } from "./reading"
import {
    asWritten,
    FULL_ITEM,
    LISTED,
    TERMINAL,
    json,
    machine,
} from "./testing"
import type { Pane, Place } from "./types"

const DOWN: Reply = { exitCode: 5, stderr: "Jira cannot be reached\n" }
const SPEC = "/w/app/i/spec.md"
const FULL_ID = "app.work/APP-2-sort-orders"

const props = {
    title: "TCW",
    isFocused: true,
    bodyColumns: 80,
    placement: "full",
    scroll: { offset: 0, bodyRows: 22 },
    view: {},
} as const

const ON_SCREEN = { isShown: true, isFocused: true, isPlaced: true }

/** A session with `tcw` answering, and what the mod asked of the screen. */
function session(
    on: On,
    {
        list = (): Reply | Promise<Reply> => json(LISTED),
        show = (): Reply | Promise<Reply> => json(FULL_ITEM),
        files = { [SPEC]: "# The spec\n\nIts words." } as Record<
            string,
            string
        >,
        documents = json({ documents: FULL_ITEM.documents }) as Reply,
        surfaces = ["terminal"] as RenderSurface[],
        root = "/w/app",
        canMove = true,
    } = {}
) {
    const opened: Record<string, unknown>[] = []
    const commands: string[] = []
    const closed: string[] = []
    const panes: ({ id: string; title: string } & typeof ON_SCREEN)[] = []
    const beneath = machine(
        on,
        (args) => {
            if (args[1] === "list") return list()
            return args[1] === "show" ? show() : documents
        },
        root
    )
    on("ui.open", (_, e) => {
        opened.push({ ...e })
        panes.push({ id: "tcw", title: "TCW", ...ON_SCREEN })
        return { value: { isPlaced: true } }
    })
    on("ui.close", (_, e) => {
        closed.push(e.id)
        return { value: undefined }
    })
    on("session.surfaces", () => ({ value: surfaces }))
    on("fs.read", (_, e) => {
        const text = files[asWritten(e.path)]
        return text === undefined ? { deny: "ENOENT" } : { value: text }
    })
    on("command.run", (_, e) => {
        commands.push(e.command)
        return {}
    })
    const start = async ($: Engine) => {
        await $.session.start(TERMINAL)
        await beneath.clock.settle()
    }
    on("ui.panes", () => ({ value: panes }))
    on("ui.focus", { plugin: "*" }, (_, e, next) =>
        canMove ? ({ value: {} } as never) : next(e)
    )
    const ask = ($: Engine, input: Record<string, unknown>) =>
        $.tool.call({ tool: "mcp__tcw__ask_questions", ...input } as never)
    const close = ($: Engine, number: string) =>
        $.tool.call({
            tool: "mcp__tcw__close_questions",
            questions: [{ number, as: "answered" }],
        } as never)
    const run = async (
        $: Engine,
        args: string,
        columns = 80,
        isFullscreen = true,
        command = "tcw-work-item"
    ) => {
        const result = await $.command.run({
            command,
            args,
            origin: { kind: "composer" },
            presentation: { isFullscreen, columns },
        })
        await beneath.clock.settle()
        return result
    }
    const shows = () => beneath.runs.filter((args) => args[1] === "show")
    return {
        ...beneath,
        opened,
        closed,
        close,
        commands,
        panes,
        start,
        run,
        ask,
        shows,
    }
}

async function drawn(
    $: Engine,
    more: Partial<Record<keyof typeof props, unknown>> = {}
) {
    const ui = await $.ui.mount({
        plugin: "tcw",
        surface: "terminal",
        viewport: { columns: 80, rows: 24, isFullscreen: true },
        component: "Pane",
        requestId: "tcw",
        props: { ...props, ...more } as typeof props,
    })
    const words = async () =>
        [
            ...(await ui.findAll({ type: "Text" })),
            ...(await ui.findAll({ type: "Button" })),
            ...(await ui.findAll({ type: "Markdown" })),
        ]
            .map((one) => one.text)
            .join("\n")
    const pressLabel = async (label: string) => {
        const found = (await ui.findAll({ type: "Button" })).find(
            (one) => one.text.trim() === label
        )
        if (found?.key === undefined) throw new Error(`no button ${label}`)
        await ui.press({ key: found.key })
    }
    return { ui, words, pressLabel }
}

/** Has the session run in this Claude Code; null for one that cannot say. */
function inVersion(on: On, version: string | null) {
    on("session.version", () =>
        version === null
            ? { deny: "there is no such call" }
            : { value: { version, base: version } }
    )
}

test("the whole window is not offered in 2.1.333, where the key would do nothing", async ($, on) => {
    const { start, run } = session(on)
    inVersion(on, "2.1.333")
    await start($)
    await run($, "APP-2")
    const { words } = await drawn($, { placement: "inline" })
    expect(await words()).not.toContain("whole window")
})

describe("the top of the pane stays in place while the rest scrolls", () => {
    const scrolling = async ($: Engine, on: On, version: string | null) => {
        const { start, run } = session(on)
        inVersion(on, version)
        await start($)
        await run($, "APP-2")
        const { ui, words } = await drawn($)
        expect(await words()).toContain("Priority: high")
        const boxes = await ui.findAll({ type: "Box" })
        return boxes.filter((box) => box.props.overflowY === "scroll").length
    }

    test("from 2.1.337 on", async ($, on) => {
        expect(await scrolling($, on, "2.1.337")).toBe(1)
    })

    test("in a later version, whatever its number of digits", async ($, on) => {
        expect(await scrolling($, on, "2.1.1000")).toBe(1)
    })

    test("not in 2.1.336, which would draw nothing", async ($, on) => {
        expect(await scrolling($, on, "2.1.336")).toBe(0)
    })

    test("not in one that cannot say its version", async ($, on) => {
        expect(await scrolling($, on, null)).toBe(0)
    })
})

describe("opening an item", () => {
    test("shows everything the item has", async ($, on) => {
        const { start, run } = session(on)
        await start($)
        await run($, "APP-2")
        const { words } = await drawn($)
        const all = await words()
        for (const part of [
            "Sort orders",
            "APP-2 · spec · read at",
            "Priority: high",
            "Tags: cli, work",
            "APP-1  Orders",
            "APP-4  Sort by customer",
            "APP-3  Number orders",
            "capabilities.yaml",
            "implement handoff-1.md",
            "review round 1",
            "review round 2, accepted",
            "People cannot find **new** orders.",
            "**2026-01-06 10:00 UTC**\n\nKeep the old order.",
            "**2026-01-05 10:00 UTC, Ada**\n\nAgreed.",
        ])
            expect(all).toContain(part)
        expect(all).not.toContain("557058")
        expect(all).not.toContain("review round 1,")
        expect(all).not.toContain("Ctrl+X")
    })

    test("names who wrote a comment, and never by an account ID", async ($, on) => {
        const at = "2026-01-06T10:00:00Z"
        const id = "557058:1f-2a"
        const comments = [
            { at, author: id, "author-name": "Grace", text: "One." },
            { at, author: id, "author-name": null, text: "Two." },
            { at, author: "Ada", "author-name": null, text: "Three." },
        ]
        const { start, run } = session(on, {
            show: () => json({ ...FULL_ITEM, comments }),
        })
        await start($)
        await run($, "APP-2")
        const text = await (await drawn($)).words()
        expect(text).toContain("**2026-01-06 10:00 UTC, Grace**")
        expect(text).toContain("**2026-01-06 10:00 UTC**")
        expect(text).toContain("**2026-01-06 10:00 UTC, Ada**")
        expect(text).not.toContain(id)
    })

    test("by its key, its folder or its full identifier reads the same item", async ($, on) => {
        const { start, run, shows } = session(on)
        await start($)
        for (const name of [
            "APP-2",
            "APP-2-sort-orders",
            FULL_ID,
            ` ${FULL_ID} `,
        ])
            await run($, name)
        expect(shows()).toEqual(
            Array(4).fill(["work", "show", "--json", "--", FULL_ID])
        )
    })

    test("passes on a name that is not in the list, even one like an option", async ($, on) => {
        const { start, run, shows } = session(on)
        await start($)
        await run($, "other.work/x")
        await run($, "--help")
        expect(shows().map((args) => args.slice(2))).toEqual([
            ["--json", "--", "other.work/x"],
            ["--json", "--", "--help"],
        ])
    })

    test("takes the whole window only where a pane cannot sit beside the chat", async ($, on) => {
        const { start, run, opened } = session(on)
        await start($)
        await run($, "APP-2", 80)
        await run($, "APP-2", 109)
        await run($, "APP-2", 110)
        await run($, "APP-2", 200, false)
        const full = { placement: "full", closeOnEscape: true }
        expect(
            opened.map(({ placement, closeOnEscape, focus }) => ({
                placement,
                closeOnEscape,
                focus,
            }))
        ).toEqual([
            { ...full, focus: true },
            { ...full, focus: true },
            { focus: true },
            { ...full, focus: true },
        ])
    })

    test("asks for no more than a pane in the desktop app", async ($, on) => {
        const { start, run, opened } = session(on, { surfaces: ["desktop"] })
        await start($)
        await run($, "APP-2", 80, false)
        expect(opened).toHaveLength(1)
        expect(opened[0]).not.toHaveProperty("placement")
    })

    test("says how to reach the pane when it does not have the keyboard", async ($, on) => {
        const { start, run } = session(on)
        await start($)
        await run($, "APP-2")
        const { words } = await drawn($, { isFocused: false })
        expect(await words()).toContain(
            "What you type goes to the prompt. To use the keys here, press Ctrl+X, then Tab. After that, Ctrl+X, then X closes this."
        )
    })
})

describe("the line of keys ends with what Escape does", () => {
    const LONG =
        "Up, Down, PgUp, PgDn: scroll if there is more · Tab, Enter: open"
    const SHORT = "Up, Down, PgUp, PgDn: scroll · Tab, Enter: open"
    /** The line and how it is cut, in a pane this wide at this place. */
    const lineIn = async (
        $: Engine,
        on: On,
        bodyColumns: number,
        placement: string
    ) => {
        const { start, run } = session(on)
        await start($)
        await run($, "APP-2")
        const { ui } = await drawn($, { bodyColumns, placement })
        const line = (await ui.findAll({ type: "Text" })).find(({ text }) =>
            text.includes("Esc: ")
        )
        return [line?.text, line?.props.wrap]
    }

    test("in the whole window, in full", async ($, on) => {
        expect((await lineIn($, on, 80, "full"))[0]).toBe(
            `${LONG} · Esc: close`
        )
    })

    test("beside the chat at 160 columns, in fewer words", async ($, on) => {
        const [line, wrap] = await lineIn($, on, 71, "dock")
        expect(line).toBe(`${SHORT} · Esc: prompt`)
        // In a narrower one it takes another row.
        expect(wrap).toBe("wrap")
    })

    test("in the small box at 80 columns, in one row", async ($, on) => {
        const [line, wrap] = await lineIn($, on, 76, "inline")
        expect(line).toBe(`${SHORT} · Esc: close`)
        expect(wrap).toBe("truncate-end")
    })

    test("in a narrower one, without the keys that scroll", async ($, on) => {
        expect((await lineIn($, on, 56, "inline"))[0]).toBe(
            "Tab, Enter: open · Esc: close"
        )
    })

    // Claude Code keeps three columns of those it says the pane has.
    for (const [more, line] of [
        [3, LONG],
        [2, SHORT],
    ] as const)
        test(`with ${more} columns more than the line in full`, async ($, on) => {
            const whole = `${LONG} · Esc: close`
            expect((await lineIn($, on, whole.length + more, "full"))[0]).toBe(
                `${line} · Esc: close`
            )
        })
})

describe("moving around", () => {
    test("a document opens, and back returns without asking tcw again", async ($, on) => {
        const { start, run, shows } = session(on)
        await start($)
        await run($, "APP-2")
        const { ui, words, pressLabel } = await drawn($)
        await pressLabel("spec")
        expect(await words()).toContain("Sort orders: spec")
        expect(await words()).toContain("# The spec\n\nIts words.")
        await ui.press({ key: "back" })
        expect(await words()).toContain("Priority: high")
        expect(await ui.find({ key: "back" })).toBeUndefined()
        expect(shows()).toHaveLength(1)
    })

    test("a parent, a child and a blocker open the same way", async ($, on) => {
        const { start, run, shows } = session(on)
        await start($)
        for (const [label, id] of [
            ["APP-1  Orders", "app.work/APP-1-orders"],
            ["APP-4  Sort by customer", "app.work/APP-4-sort-by-customer"],
            ["APP-3  Number orders", "app.work/APP-3-number-orders"],
        ] as const) {
            await run($, "APP-2")
            const { ui, pressLabel } = await drawn($)
            await pressLabel(label)
            expect(shows().at(-1)?.at(-1)).toBe(id)
            await ui.unmount()
        }
    })

    test("only r asks tcw again, however long the pane is open", async ($, on) => {
        const { start, run, runs, clock } = session(on)
        await start($)
        await run($, "APP-2")
        const { ui } = await drawn($)
        const before = runs.length
        await clock.advance(60 * 60 * 1000)
        expect(runs).toHaveLength(before)
        await ui.press({ key: "read again" })
        expect(runs).toHaveLength(before + 1)
    })

    for (const [how, older] of [
        ["fails", DOWN],
        ["is older text", json({ ...FULL_ITEM, request: "The older text." })],
    ] as const) {
        test(`of two reads of an item, the one asked for last is shown when the first ${how}`, async ($, on) => {
            const answers: ((reply: Reply) => void)[] = []
            const { start, run, clock } = session(on, {
                show: () => new Promise<Reply>((done) => answers.push(done)),
            })
            await start($)
            await run($, "APP-2")
            const { ui, words } = await drawn($)
            // Not waited for: it ends when its answer comes.
            void ui.press({ key: "read again" })
            await clock.settle()
            expect(answers).toHaveLength(2)
            answers[1]?.(json({ ...FULL_ITEM, request: "The newer text." }))
            await clock.settle()
            answers[0]?.(older)
            await clock.settle()
            expect(await words()).toContain("The newer text.")
            expect(await words()).not.toContain("Jira cannot be reached")
        })

        test(`and so when the first was asked for before the list was there, and ${how}`, async ($, on) => {
            const answers: ((reply: Reply) => void)[] = []
            let list = () => {}
            const listed = new Promise<void>((done) => (list = done))
            const { start, run, shows, clock } = session(on, {
                list: () => listed.then(() => json(LISTED)),
                show: () => new Promise<Reply>((done) => answers.push(done)),
            })
            await start($)
            await run($, "APP-2")
            list()
            await clock.settle()
            await run($, "APP-2")
            expect(shows().map((args) => args.at(-1))).toEqual([
                "APP-2",
                FULL_ID,
            ])
            answers[1]?.(json({ ...FULL_ITEM, request: "The newer text." }))
            await clock.settle()
            answers[0]?.(older)
            await clock.settle()
            const { words } = await drawn($)
            expect(await words()).toContain("The newer text.")
            expect(await words()).not.toContain("reading…")
        })
    }

    test("a read cut off by a reload of the mod is no longer said to go on", async ($, on) => {
        // What was kept when the mod stopped, until the new one keeps its own.
        const kept = {
            trail: [{ kind: "item", id: FULL_ID }],
            isOpen: false,
            part: 0,
            isReading: true,
            problem: null,
            copies: [],
            document: null,
        }
        const saved: { isReading: boolean }[] = []
        const { start } = session(on)
        on("state.get", { plugin: "tcw", key: "pane" }, (_, e, next) =>
            saved.length > 0
                ? next(e)
                : {
                      value: {
                          value: { shape: "pane-2", value: kept },
                          version: 0,
                      },
                  }
        )
        on("state.set", { plugin: "tcw", key: "pane" }, (_, e, next) => {
            saved.push(e.value.value)
            return next(e)
        })
        await start($)
        expect(saved.map((one) => one.isReading)).toEqual([false])
        expect(saved[0]).toEqual({ ...kept, isReading: false })
    })

    test("a long document is read part by part to its last line", async ($, on) => {
        const text = `${"Some words here.\n\n".repeat(5_100)}The last line.`
        const { start, run } = session(on, { files: { [SPEC]: text } })
        await start($)
        await run($, "APP-2")
        const { ui, words, pressLabel } = await drawn($)
        await pressLabel("spec")
        expect(await words()).toContain("part 1 of 2")
        expect(await ui.find({ key: "previous" })).toBeUndefined()
        await ui.press({ key: "next" })
        expect(await words()).toContain("part 2 of 2")
        expect(await words()).toContain("The last line.")
        expect(await ui.find({ key: "next" })).toBeUndefined()
        await ui.press({ key: "previous" })
        expect(await words()).toContain("part 1 of 2")
    })

    test("lines wrapped by hand are joined in a document alone", async ($, on) => {
        const { start, run } = session(on, {
            show: () =>
                json({
                    ...FULL_ITEM,
                    request: "Add a box\r\nRemove the menu",
                    comments: [
                        {
                            at: "2026-01-06T10:00:00Z",
                            author: "Ada",
                            text: "First\nSecond",
                        },
                    ],
                }),
            files: {
                [SPEC]: "---\na: 1\nb: 2\n---\nThe spec\nis wrapped.\n",
            },
        })
        await start($)
        await run($, "APP-2")
        const { words, pressLabel } = await drawn($)
        const item = await words()
        expect(item).toContain("Add a box\nRemove the menu")
        expect(item).toContain("Ada**\n\nFirst\nSecond")
        await pressLabel("spec")
        const spec = await words()
        expect(spec).toContain("a: 1\nb: 2")
        expect(spec).toContain("The spec is wrapped.")
    })

    test("a file that is not Markdown, and properties at the top, are shown as code", async ($, on) => {
        const { start, run } = session(on, {
            files: {
                "/w/app/i/capabilities.yaml": "new:\n  - a/b",
                "/w/app/i/review/round-2.md":
                    "---\nverdict: accepted\n---\n# Round 2",
            },
        })
        await start($)
        await run($, "APP-2")
        const { ui, words, pressLabel } = await drawn($)
        await pressLabel("capabilities.yaml")
        expect(await words()).toContain("````yaml\nnew:\n  - a/b\n````")
        await ui.press({ key: "back" })
        await pressLabel("review round 2, accepted")
        expect(await words()).toContain(
            "```yaml\nverdict: accepted\n```\n# Round 2"
        )
    })
})

describe("a place keeps what is said of its own subject only", () => {
    const ITEM: Place = { kind: "item", id: FULL_ID }
    const WORK: Place = {
        kind: "list",
        of: "work",
        find: "",
        field: { text: "", number: 0 },
        opened: null,
    }
    const TERMS: Place = { ...WORK, of: "taxonomy" }
    const TERM: Place = { kind: "term", ref: "app.taxonomy/order" }
    const OTHER_TERM: Place = { kind: "term", ref: "app.taxonomy/customer" }
    const on = (place: Place): Pane => ({
        trail: [place],
        isOpen: false,
        part: 2,
        isReading: true,
        problem: "Jira cannot be reached",
        copies: [],
        document: null,
    })

    for (const [name, from, to] of [
        [
            "an item and its document",
            ITEM,
            { ...ITEM, kind: "document", path: "/a", label: "a" },
        ],
        ["a list with another search", WORK, { ...WORK, find: "orders" }],
    ] as [string, Place, Place][])
        test(`kept: ${name}`, () => {
            expect(showing(on(from), [to])).toEqual({
                ...on(to),
                part: 0,
            })
        })

    for (const [name, from, to] of [
        ["two lists", WORK, TERMS],
        ["a list and an item", WORK, ITEM],
        ["two terms", TERM, OTHER_TERM],
        ["a term and the picker", TERM, { kind: "picker" }],
    ] as [string, Place, Place][])
        test(`not kept: ${name}`, () => {
            expect(showing(on(from), [to])).toEqual({
                ...on(to),
                part: 0,
                isReading: false,
                problem: null,
            })
        })
})

describe("when something is wrong", () => {
    test("without Jira the last copy stays, and its documents open", async ($, on) => {
        let isDown = false
        const { start, run } = session(on, {
            show: () => (isDown ? DOWN : json(FULL_ITEM)),
        })
        await start($)
        await run($, "APP-2")
        const { ui, words, pressLabel } = await drawn($)
        isDown = true
        await ui.press({ key: "read again" })
        const all = await words()
        for (const part of [
            "Jira cannot be reached",
            "read at",
            "People cannot find",
        ])
            expect(all).toContain(part)
        await pressLabel("spec")
        expect(await words()).toContain("Its words.")
        await ui.press({ key: "back" })
        expect(await words()).toContain("Jira cannot be reached")
    })

    test("without Jira an item never read still shows its title and documents", async ($, on) => {
        const { start, run, runs } = session(on, { show: () => DOWN })
        await start($)
        await run($, "APP-2")
        expect(runs.at(-1)).toEqual([
            "work",
            "path",
            "--list",
            "--json",
            "--",
            FULL_ID,
        ])
        const { words, pressLabel } = await drawn($)
        const all = await words()
        for (const part of [
            "Sort orders",
            "not read yet",
            "Jira cannot be reached",
        ])
            expect(all).toContain(part)
        expect(all).not.toContain("no request")
        await pressLabel("spec")
        expect(await words()).toContain("Its words.")
    })

    test("a tcw that prints no documents is too old, and the pane says so", async ($, on) => {
        const { documents: _, ...older } = FULL_ITEM
        const { start, run } = session(on, {
            show: () => json(older),
            documents: {
                exitCode: 2,
                stderr: "unrecognized arguments: --list",
            },
        })
        await start($)
        await run($, "APP-2")
        const { words } = await drawn($)
        expect(await words()).toContain(
            "To update tcw, run: pipx install --force tcw-cli"
        )
        expect(await words()).not.toContain("unrecognized")
    })

    test("a document that is gone says so", async ($, on) => {
        const { start, run } = session(on, { files: {} })
        await start($)
        await run($, "APP-2")
        const { words, pressLabel } = await drawn($)
        await pressLabel("spec")
        expect(await words()).toContain("This document could not be read")
    })

    test("an answer that comes after the person went elsewhere does not replace the place", async ($, on) => {
        let finish = () => {}
        let isSlow = false
        const { start, run, clock } = session(on, {
            show: (() =>
                isSlow
                    ? new Promise<Reply>(
                          (resolve) => (finish = () => resolve(DOWN))
                      )
                    : json(FULL_ITEM)) as () => Reply,
        })
        await start($)
        await run($, "APP-2")
        isSlow = true
        await run($, "APP-1")
        isSlow = false
        await run($, "APP-2")
        finish()
        await clock.settle()
        const { words } = await drawn($)
        expect(await words()).not.toContain("Jira cannot be reached")
        expect(await words()).toContain("Priority: high")
    })
})

test("the command is registered in a TCW project, and runs while Claude answers", async ($, on) => {
    const { start, registered } = session(on)
    await start($)
    expect(registered[0]).toMatchObject({
        name: "tcw-work-item",
        immediate: true,
    })
})

describe("the size of the pane", () => {
    test("stays beside the chat when another item is opened there", async ($, on) => {
        const { start, run, opened } = session(on)
        await start($)
        await run($, "APP-2", 160)
        await drawn($, { placement: "dock" })
        // Beside the pane, the chat a link is clicked in is narrower.
        await run($, "APP-1", 90)
        expect(opened.map((one) => one.placement)).toEqual([
            undefined,
            undefined,
        ])
    })

    test("can be made the whole window once it has the keyboard", async ($, on) => {
        const { start, run, opened } = session(on)
        inVersion(on, "2.1.334")
        await start($)
        await run($, "APP-2")
        const unreached = await drawn($, {
            placement: "inline",
            isFocused: false,
        })
        expect(await unreached.words()).not.toContain("whole window")
        await unreached.ui.unmount()
        const { pressLabel } = await drawn($, { placement: "inline" })
        await pressLabel("whole window")
        expect(opened.at(-1)).toMatchObject({
            placement: "full",
            closeOnEscape: true,
        })
    })
})

describe("the pane with the questions", () => {
    const QUESTIONS = "tcw-questions"

    test("takes the same place on screen as an item, and reads nothing from tcw", async ($, on) => {
        const { start, run, opened, runs } = session(on)
        await start($)
        const before = runs.length
        await run($, "", 80, true, QUESTIONS)
        await run($, "", 160, true, QUESTIONS)
        // More rows than any window has, so that the view is as high as its text needs.
        expect(opened[0]).toMatchObject({ placement: "full", rows: 1000 })
        expect(opened[1]?.placement).toBeUndefined()
        expect(opened[1]?.rows).toBeUndefined()
        expect(runs).toHaveLength(before)
    })

    test(
        "is not offered with the questions setting off",
        { options: { questions: false } },
        async ($, on) => {
            const { start, run, registered, commands } = session(on)
            await start($)
            expect(registered.map(({ name }) => name)).toEqual([
                "tcw-work-item",
                "tcw-browse",
                "tcw-choices",
                "tcw-progress",
            ])
            await run($, "", 80, true, QUESTIONS)
            expect(commands).toEqual([QUESTIONS])
        }
    )

    for (const [name, kinds, closings] of [
        [
            "closes, when the list is turned off in a running session",
            ["questions", "picker"],
            1,
        ],
        ["with an item in it stays then", ["picker"], 0],
    ] as [string, string[], number][])
        test(name, { options: { questions: false } }, async ($, on) => {
            const { start, closed } = session(on)
            const before = {
                shape: "pane-2",
                value: { trail: kinds.map((kind) => ({ kind })), copies: [] },
            }
            // What the mod left there before it was loaded again.
            let isWritten = false
            on(
                "state.get",
                { plugin: "tcw", key: "pane" },
                async (_, e, next) => {
                    const read = await next(e)
                    return isWritten || read.deny !== undefined
                        ? read
                        : { value: { ...read.value, value: before as never } }
                }
            )
            on("state.set", { plugin: "tcw", key: "pane" }, (_, e, next) => {
                isWritten = true
                return next(e)
            })
            await start($)
            expect(closed).toHaveLength(closings)
        })

    test("opens also where the keyboard cannot be moved", async ($, on) => {
        const { start, run, ask, panes, commands } = session(on, {
            canMove: false,
        })
        await start($)
        await ask($, { questions: [{ text: "A?" }] })
        await run($, "", 80, true, QUESTIONS)
        // Claude Code would run the command itself if the mod had failed.
        expect(commands).toEqual([])
        expect(panes).toHaveLength(1)
        expect(await (await drawn($)).words()).toContain("1.1 A?")
    })

    test("is not opened outside a TCW project", async ($, on) => {
        const { start, run, opened, commands } = session(on, {
            root: "/elsewhere",
        })
        await start($)
        await run($, "", 80, true, QUESTIONS)
        expect(commands).toEqual([QUESTIONS])
        expect(opened).toEqual([])
    })

    test("runs while Claude answers", async ($, on) => {
        const { start, registered } = session(on)
        await start($)
        expect(registered.find(({ name }) => name === QUESTIONS)).toMatchObject(
            { immediate: true }
        )
    })
})

test("an item asks for no number of rows", async ($, on) => {
    const { start, run, opened } = session(on)
    await start($)
    await run($, "APP-2")
    expect(opened[0]?.rows).toBeUndefined()
})

describe("the strip and the pane", () => {
    const stripped = async ($: Engine) => {
        const ui = await $.ui.mount({
            plugin: "tcw",
            surface: "terminal",
            viewport: { columns: 160, rows: 50, isFullscreen: true },
            component: "AbovePrompt",
            props: {
                hasSurvey: false,
                isCollapsed: false,
                isWorking: false,
                maxRows: 20,
                bodyColumns: 80,
                scroll: { offset: 0, bodyRows: 20 },
                view: {},
            },
        } as never)
        return async () => (await ui.findAll({ type: "Text" })).length > 0
    }

    for (const columns of [160, 80])
        test(`the strip is away while the list is on screen in ${columns} columns, and no longer`, async ($, on) => {
            const { start, run, ask, panes } = session(on)
            await start($)
            await ask($, { questions: [{ text: "A?", item: "APP-2" }] })
            const isThere = await stripped($)
            expect(await isThere()).toBe(true)
            await run($, "", columns, true, "tcw-questions")
            expect(await isThere()).toBe(false)
            // Going from the list to an item takes the list off the screen.
            const { ui, pressLabel } = await drawn($)
            await pressLabel("APP-2  Sort orders")
            expect(await isThere()).toBe(true)
            await ui.press({ key: "back" })
            expect(await isThere()).toBe(false)
            // Closed. A test cannot raise the event that has the strip drawn again then.
            panes.length = 0
            expect(await (await stripped($))()).toBe(true)
        })

    test("the strip stays when another pane stands in front of the list", async ($, on) => {
        const { start, run, ask, panes } = session(on)
        await start($)
        await ask($, { questions: [{ text: "A?" }] })
        await run($, "", 160, true, "tcw-questions")
        panes.splice(0, 1, {
            ...ON_SCREEN,
            id: "tcw",
            title: "TCW",
            isShown: false,
        })
        expect(await (await stripped($))()).toBe(true)
    })

    test("the strip stays with an item beside the chat", async ($, on) => {
        const { start, run, ask } = session(on)
        await start($)
        await ask($, { questions: [{ text: "A?" }] })
        const isThere = await stripped($)
        await run($, "APP-2", 160)
        expect(await isThere()).toBe(true)
    })
})
