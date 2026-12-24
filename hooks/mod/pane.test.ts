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
            "What you type goes to the prompt. To use the keys here, empty the prompt and press Ctrl+X, then Tab. After that, Ctrl+X, then X closes this."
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
            isBeside: false,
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
        isBeside: false,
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
    const BACKGROUND = "First line.\n\n```\nlet a"

    test("shows the open ones by group, then what was assumed", async ($, on) => {
        const { start, run, ask } = session(on)
        await start($)
        await ask($, {
            title: "Sorting",
            questions: [
                { text: "Which order?", background: BACKGROUND, item: "APP-2" },
                { text: "Which day?", assumption: "Monday", item: "nothing" },
            ],
        })
        await ask($, {
            group: "1",
            title: "Later",
            asked_by: "checker",
            questions: [{ text: "Which page?" }],
        })
        await run($, "", 80, true, QUESTIONS)
        const { ui, words } = await drawn($)
        const texts = (await ui.findAll({ type: "Text" })).map(
            ({ text }) => text
        )
        expect(texts.slice(texts.indexOf("Open"))).toEqual([
            "Open",
            "1 Sorting",
            "1.1 Which order?",
            "About APP-2",
            "1.3 Later",
            "1.3.1 Which page?",
            "Asked by checker",
            "Assumed",
            "1 Sorting",
            "1.2 Which day?",
            "Assumed: Monday",
            "About nothing",
        ])
        expect(
            (await ui.findAll({ type: "Markdown" })).map(({ text }) => text)
        ).toEqual([`${BACKGROUND}\n\`\`\``])
        const all = await words()
        expect(all).toContain("Questions for you")
        expect(all).toContain("2 open, 1 assumed")
        expect(all).not.toContain("read again")
    })

    test("says how to answer, with the number of the first one that waits", async ($, on) => {
        const { start, run, ask, close } = session(on)
        const HOW = "To answer, type its number and your answer in the prompt"
        const seen = async () => {
            const { ui, words } = await drawn($)
            const all = await words()
            await ui.unmount()
            return all
        }
        await start($)
        await run($, "", 80, true, QUESTIONS)
        expect(await seen()).not.toContain(HOW)
        await ask($, { questions: [{ text: "A?" }, { text: "B?" }] })
        expect(await seen()).toContain(`${HOW}, such as: 1.1. Yes`)
        await close($, "1.1")
        expect(await seen()).toContain(`${HOW}, such as: 1.2. Yes`)
    })

    test("says that Escape closes it where it does", async ($, on) => {
        const { start, run, ask } = session(on)
        await start($)
        await ask($, { questions: [{ text: "A?" }] })
        await run($, "", 80, true, QUESTIONS)
        for (const [placement, does] of [
            ["inline", "close"],
            ["full", "close"],
            ["dock", "prompt"],
        ] as const) {
            const { ui, words } = await drawn($, { placement })
            expect(await words()).toContain(`Esc: ${does}`)
            await ui.unmount()
        }
    })

    test("names only keys that do something there", async ($, on) => {
        const { start, run, ask } = session(on)
        const seen = async () => {
            const { ui, words } = await drawn($)
            const all = await words()
            await ui.unmount()
            return all
        }
        const SCROLL = "Up, Down, PgUp, PgDn: scroll if there is more"
        await start($)
        await run($, "", 80, true, QUESTIONS)
        await ask($, { questions: [{ text: "A?" }] })
        expect(await seen()).toContain(`${SCROLL} · Esc: close`)
        await ask($, { questions: [{ text: "B?", item: "APP-2" }] })
        expect(await seen()).toContain(
            `${SCROLL} · Tab, Enter: open · Esc: close`
        )
    })

    test("draws a question and its assumption as written, and only the background as Markdown", async ($, on) => {
        const { start, run, ask } = session(on)
        await start($)
        const text = "Rename __init__ to *<b>*, `x` & [y](z) <!-- or not?"
        await ask($, {
            questions: [
                { text, background: "<!-- never closed" },
                { text, assumption: `Yes: ${text}` },
            ],
        })
        await run($, "", 80, true, QUESTIONS)
        const { ui } = await drawn($)
        const texts = (await ui.findAll({ type: "Text" })).map(
            (one) => one.text
        )
        for (const line of [
            `1.1 ${text}`,
            `1.2 ${text}`,
            `Assumed: Yes: ${text}`,
        ])
            expect(texts).toContain(line)
        expect(
            (await ui.findAll({ type: "Markdown" })).map((one) => one.text)
        ).toEqual(["<!-- never closed"])
    })

    test("shows a list too long for one drawing in parts, each question once", async ($, on) => {
        const { start, run, ask } = session(on)
        await start($)
        for (let n = 0; n < 40; n += 1)
            await ask($, {
                questions: [{ text: `Q${n}?`, background: "x".repeat(1_990) }],
            })
        await run($, "", 80, true, QUESTIONS)
        const { words, pressLabel } = await drawn($)
        const first = await words()
        expect(first).toContain("part 1 of 2")
        await pressLabel("next part")
        const all = `${first}\n${await words()}`
        for (let n = 1; n <= 40; n += 1)
            expect(all.split(`\n${n}.1 Q${n - 1}?`)).toHaveLength(2)
    })

    test("has the questions first where the pane is a few rows above the prompt", async ($, on) => {
        const { start, run, ask } = session(on)
        await start($)
        await ask($, { questions: [{ text: "A?", item: "APP-2" }] })
        await run($, "", 80, true, QUESTIONS)
        const order = async (placement: string) => {
            const { ui } = await drawn($, { placement })
            const texts = (await ui.findAll({ type: "Text" })).map(
                ({ text }) => text
            )
            await ui.unmount()
            return texts.filter((text) =>
                /^(Questions for|1 open|1.1 |Work items)/.test(text)
            )
        }
        expect(await order("inline")).toEqual([
            "Questions for you: 1 open, 0 assumed",
            "1.1 A?",
            "Work items",
        ])
        expect(await order("dock")).toEqual([
            "Questions for you",
            "1 open, 0 assumed",
            "Work items",
            "1.1 A?",
        ])
    })

    test("opens an item a question is about, and b returns", async ($, on) => {
        const { start, run, ask } = session(on)
        await start($)
        await ask($, {
            questions: [
                { text: "A?", item: "APP-2" },
                { text: "B?", item: "APP-2" },
                { text: "C?", item: "gone" },
            ],
        })
        await run($, "", 80, true, QUESTIONS)
        const { ui, words, pressLabel } = await drawn($)
        const links = (await ui.findAll({ type: "Button" })).filter((one) =>
            one.key?.startsWith("open")
        )
        expect(links.map(({ text }) => text.trim())).toEqual([
            "APP-2  Sort orders",
        ])
        await pressLabel("APP-2  Sort orders")
        expect(await words()).toContain("Priority: high")
        await ui.press({ key: "back" })
        expect(await words()).toContain("Questions for you")
    })

    test("follows the list while it is open", async ($, on) => {
        const { start, run, ask } = session(on)
        await start($)
        await run($, "", 80, true, QUESTIONS)
        const { words } = await drawn($)
        expect(await words()).toContain("No question is open or assumed.")
        await ask($, { questions: [{ text: "New?" }] })
        expect(await words()).toContain("1.1 New?")
    })

    test("holds twelve questions with the longest background whole", async ($, on) => {
        const { start, run, ask } = session(on)
        await start($)
        await ask($, {
            questions: Array.from({ length: 12 }, (_, n) => ({
                text: `Q${n + 1}?`,
                background: `${"x".repeat(1990)} end ${n + 1}`,
            })),
        })
        await run($, "", 80, true, QUESTIONS)
        const all = await (await drawn($)).words()
        for (let n = 1; n <= 12; n += 1) expect(all).toContain(` end ${n}`)
        expect(all).not.toContain("next part")
    })

    test("takes the same place on screen as an item, and reads nothing from tcw", async ($, on) => {
        const { start, run, opened, runs } = session(on)
        await start($)
        const before = runs.length
        await run($, "", 80, true, QUESTIONS)
        await run($, "", 160, true, QUESTIONS)
        expect(opened[0]).toMatchObject({ placement: "full" })
        expect(opened[1]?.placement).toBeUndefined()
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

    test("the strip is away while the list is beside the chat, and no longer", async ($, on) => {
        const { start, run, ask, panes } = session(on)
        await start($)
        await ask($, { questions: [{ text: "A?", item: "APP-2" }] })
        const isThere = await stripped($)
        expect(await isThere()).toBe(true)
        await run($, "", 160, true, "tcw-questions")
        expect(await isThere()).toBe(false)
        // Going from the list to an item takes the list off the screen.
        const { ui, pressLabel } = await drawn($, { placement: "dock" })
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

    test("the strip stays when the list was not opened beside the chat", async ($, on) => {
        const { start, run, ask } = session(on)
        await start($)
        await ask($, { questions: [{ text: "A?" }] })
        await run($, "", 80, true, "tcw-questions")
        expect(await (await stripped($))()).toBe(true)
    })

    test("the strip comes back when a narrow window moves the pane from beside the chat, and goes again", async ($, on) => {
        const { start, run, ask } = session(on)
        await start($)
        await ask($, { questions: [{ text: "A?" }] })
        await run($, "", 160, true, "tcw-questions")
        const { ui } = await drawn($, { placement: "dock" })
        // Each time, the strip is drawn after the pane, as Claude Code does.
        expect(await (await stripped($))()).toBe(false)
        await ui.redraw({ ...props, placement: "inline" })
        expect(await (await stripped($))()).toBe(true)
        await ui.redraw({ ...props, placement: "dock" })
        expect(await (await stripped($))()).toBe(false)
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
