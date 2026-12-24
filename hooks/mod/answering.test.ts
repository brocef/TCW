import type { On, RenderSurface } from "claude-code"
import type { Engine } from "claude-code/testing"
import { describe, expect, test } from "claude-code/testing"

import { NO_QUESTIONS } from "./questions"
import { viewing } from "./testing-view"
import type { Question, QuestionList, SavedQuestions } from "./types"

const FILE = "/home/u/.claude/tcw-questions/s1.json"
const DOCK = { placement: "dock" } as const
/** Beside the chat, while the keys go to the prompt. */
const AWAY = { ...DOCK, isFocused: false } as const
const PROPS = {
    title: "TCW",
    isFocused: true,
    bodyColumns: 80,
    placement: "full",
    scroll: { offset: 0, bodyRows: 22 },
    view: {},
} as const
const NO_ANSWER = "No answer written yet"
const UP_HERE = "Go up here: 1 puts them in the prompt"
const CLOSED = "    Claude closed this question as answered."

/** A session with the questions 1.1 to 1.3 and 2.1, and 2.2, which is assumed. */
function answering(
    on: On,
    { version = "2.1.357", surfaces = ["terminal"] as RenderSurface[] } = {}
) {
    on("session.version", () => ({ value: { version, base: version } }))
    const beneath = viewing(on, surfaces, "/w/app", { HOME: "/home/u" })
    const { clock, files } = beneath
    const ask = async ($: Engine, input: Record<string, unknown>) => {
        await $.tool.call({
            tool: "mcp__tcw__ask_questions",
            ...input,
        } as never)
        await clock.settle()
    }
    const close = async ($: Engine, ...numbers: string[]) => {
        await $.tool.call({
            tool: "mcp__tcw__close_questions",
            questions: numbers.map((number) => ({ number, as: "answered" })),
        } as never)
        await clock.settle()
    }
    const open = ($: Engine) => beneath.type($, "tcw-questions")
    const five = async ($: Engine) => {
        await beneath.start($)
        await ask($, {
            title: "Prices",
            questions: [
                { text: "Euros?", background: "About euros.", item: "APP-2" },
                { text: "Who?", background: "About who." },
                { text: "When?" },
            ],
        })
        await ask($, {
            title: "Release",
            asked_by: "checker",
            questions: [
                { text: "Friday?" },
                { text: "Name?", assumption: "Export" },
            ],
        })
    }
    /** Does something with a field: that of a question's number, or "put", the top line. */
    const inField = async (
        $: Engine,
        name: string,
        act: (key: string) => Promise<unknown>
    ) => {
        const key = (await beneath.order($)).find((one) =>
            one?.startsWith(`${name}#`)
        )
        if (key === undefined) throw new Error(`no field ${name}`)
        await act(key)
        await clock.settle()
    }
    /** Where the view is while a key is pressed. */
    const place = { now: "full" }
    const mounted = ($: Engine) =>
        $.ui.mount({
            plugin: "tcw",
            surface: "terminal",
            viewport: { columns: 80, rows: 24, isFullscreen: true },
            component: "Pane",
            requestId: "tcw",
            props: { ...PROPS, placement: place.now },
        } as never)
    const input = (
        $: Engine,
        name: string,
        kind: "change" | "submit",
        text: string
    ) =>
        inField($, name, async (key) => {
            const ui = await mounted($)
            await ui.input({ key, text, kind } as never)
            await ui.unmount()
        })
    const write = ($: Engine, name: string, text: string) =>
        input($, name, "change", text)
    const enter = ($: Engine, name: string, text = "") =>
        input($, name, "submit", text)
    /** Goes to a field as with Up and Down. */
    const go = ($: Engine, name: string) =>
        inField($, name, (key) => beneath.tabTo($, key))
    /** The question that has the mark, by its number. */
    const chosen = async ($: Engine, more: object = {}) =>
        (await beneath.rows($, more))
            .map((row) => /^❯ ([\d.]+) /.exec(row)?.[1])
            .find((number) => number !== undefined)
    /** The numbers of the questions, from top to bottom. */
    const numbers = async ($: Engine, more: object = {}) =>
        (await beneath.order($, more)).flatMap(
            (key) => /^([\d.]+)#/.exec(key ?? "")?.[1] ?? []
        )
    const answers = () =>
        Object.fromEntries(
            (beneath.listNow()?.questions ?? []).flatMap(
                ({ number, answer }) =>
                    answer?.text === undefined ? [] : [[number, answer.text]]
            )
        )
    /** What the top line says. */
    const topLine = async ($: Engine, more: object = {}) => {
        const [, first = "", second = ""] = await beneath.rows($, more)
        const isSplit = /^(Go up here|Prompt empty|To )/.test(second)
        return (isSplit ? `${first} ${second}` : first).trim()
    }
    const file = () =>
        JSON.parse(files.get(FILE)?.text ?? "null") as SavedQuestions
    return {
        ...beneath,
        ask,
        close,
        open,
        five,
        place,
        mounted,
        write,
        enter,
        go,
        chosen,
        numbers,
        answers,
        topLine,
        file,
    }
}

/** The strip above the prompt. */
const stripOf = ($: Engine) =>
    $.ui.mount({
        plugin: "tcw",
        surface: "terminal",
        viewport: { columns: 160, rows: 50, isFullscreen: true },
        component: "AbovePrompt",
        props: {
            hasSurvey: false,
            isCollapsed: false,
            isWorking: false,
            maxRows: 20,
            bodyColumns: 155,
            scroll: { offset: 0, bodyRows: 20 },
            view: {},
        },
    } as never)

/** Counts how often each value of the mod is written from now on. */
function counting(on: On) {
    const writes: string[] = []
    on("state.set", { plugin: "tcw" }, (_, e, next) => {
        writes.push(e.key)
        return next(e)
    })
    return writes
}

/** A list with this many questions, each with this answer. */
function listOf(count: number, answer?: Question["answer"]): QuestionList {
    return {
        ...NO_QUESTIONS,
        counts: { "": 1, 1: count },
        titles: { 1: "Many" },
        changed: 1,
        questions: Array.from({ length: count }, (_, at) => ({
            number: `1.${at + 1}`,
            state: "open" as const,
            text: `Q${at + 1}?`,
            ...(answer === undefined ? {} : { answer }),
        })),
    }
}

describe("the view", () => {
    test("has a field under each question, open ones first", async ($, on) => {
        const { five, open, rows } = answering(on)
        await five($)
        await open($)
        expect(await rows($)).toEqual([
            "Questions for you: 4 open, 1 assumed",
            `${NO_ANSWER} `,
            "1 Prices",
            "❯ 1.1 Euros?",
            "    Your answer ",
            "Up, Down: another question · Esc: close, answers are kept",
            "About APP-2",
            "About euros.",
            "  1.2 Who?",
            "    Your answer ",
            "  1.3 When?",
            "    Your answer ",
            "2 Release",
            "  2.1 Friday?",
            "    Your answer ",
            "  2.2 Name?",
            "    Claude goes ahead with this: Export",
            "    To overrule it, type here ",
            "Work items",
            "  APP-2  Sort orders",
        ])
    })

    test("draws questions, assumptions and answers as they were written", async ($, on) => {
        const { start, ask, open, rows, write, go } = answering(on)
        await start($)
        const text = "Rename __init__ to *<b>*, `x` & [y](z) <!-- or not?"
        await ask($, {
            questions: [
                { text, background: "<!-- never closed\n\n```\nlet a" },
                { text, assumption: `Yes: ${text}` },
            ],
        })
        await open($)
        await write($, "1.1", text)
        await go($, "1.2")
        const all = await rows($)
        expect(all).toContain(`  1.1 ${text}`)
        expect(all).toContain(`    Your answer ${text}`)
        expect(all).toContain(`    Claude goes ahead with this: Yes: ${text}`)
        // A code block that is left open is closed, so that nothing after it is code.
        await go($, "1.1")
        expect(await rows($)).toContain("<!-- never closed\n\n```\nlet a\n```")
    })

    test("shows who asked and the background of the chosen question alone", async ($, on) => {
        const { five, open, text, go } = answering(on)
        await five($)
        await open($)
        expect(await text($)).toContain("About euros.")
        expect(await text($)).not.toContain("About who.")
        await go($, "1.2")
        expect(await text($)).toContain("About who.")
        expect(await text($)).not.toContain("About euros.")
        await go($, "2.1")
        expect(await text($)).toContain("Asked by checker")
    })

    for (const [name, more] of [
        [
            "in 2.1.336, where Page Down does nothing in a field",
            { version: "2.1.336" },
        ],
        [
            "in the desktop app, also in an old one",
            {
                version: "2.1.336",
                surfaces: ["desktop"] as RenderSurface[],
            },
        ],
        ["in the desktop app", { surfaces: ["desktop"] as RenderSurface[] }],
    ] as [string, Parameters<typeof answering>[1]][])
        test(`shows all backgrounds ${name}`, async ($, on) => {
            const { five, open, element, text } = answering(on, more)
            await five($)
            await open($)
            if (more?.surfaces === undefined) {
                expect(await text($)).toContain("About who.")
                expect(await element($, "read")).toBeDefined()
                return
            }
            const ui = await $.ui.mount({
                plugin: "tcw",
                surface: "desktop",
                component: "Pane",
                requestId: "tcw",
                props: { ...PROPS, placement: "dock" },
            } as never)
            const shown = await ui.findAll({ type: "Markdown" })
            expect(shown.map((one) => one.text)).toEqual([
                "About euros.",
                "About who.",
            ])
            expect(await ui.find({ key: "read" })).toBeUndefined()
            const said = (await ui.findAll({ type: "Text" })).map(
                (one) => one.text
            )
            expect(said.join("\n")).toContain("Up, Down: ")
            expect(said.join("\n")).not.toContain("top row")
        })

    test("before 2.1.337 a button above the top line lets the keyboard scroll, and Enter there goes to the first question", async ($, on) => {
        const { five, open, order, press, moves, go, chosen } = answering(on, {
            version: "2.1.336",
        })
        await five($)
        await open($)
        expect((await order($)).slice(0, 2)).toEqual(["read", "put#0"])
        // Also without the keyboard: nothing may come above a field when that comes back.
        expect((await order($, AWAY)).slice(0, 2)).toEqual(["read", "put#0"])
        await go($, "2.1")
        await press(
            $,
            "To read long texts: PgDn, PgUp here. Enter here: the first question"
        )
        expect(moves.at(-1)).toBe("keyboard to 1.1#0")
        expect(await chosen($)).toBe("1.1")
    })

    test("since 2.1.337 the top line is the first thing the keyboard can go to", async ($, on) => {
        const { five, open, order } = answering(on)
        await five($)
        await open($)
        expect((await order($))[0]).toBe("put#0")
    })

    test("without a question says so, and follows the list", async ($, on) => {
        const { start, open, ask, text, moves } = answering(on)
        await start($)
        await open($)
        expect(await text($)).toContain("No question is open or assumed.")
        expect(moves.at(-1)).toBe("keyboard to put#0")
        await ask($, { questions: [{ text: "New?" }] })
        expect(await text($)).toContain("1.1 New?")
        expect(await text($)).not.toContain("No question is open")
    })

    test("an item that a question is about opens, and back returns to a field", async ($, on) => {
        const { five, open, press, text, moves, write, chosen } = answering(on)
        await five($)
        await open($)
        await write($, "1.1", "Yes")
        await press($, "APP-2  Sort orders")
        expect(await text($)).toContain("Priority: high")
        moves.length = 0
        await press($, "back")
        expect(await text($)).toContain("Questions for you")
        // 1.1 has its answer.
        expect(moves).toEqual(["keyboard to 1.2#0"])
        expect(await chosen($)).toBe("1.2")
    })
})

describe("the keyboard starts", () => {
    test("in the first question without an answer", async ($, on) => {
        const { five, open, moves, enter, chosen, element } = answering(on)
        await five($)
        await open($)
        expect(moves.at(-1)).toBe("keyboard to 1.1#0")
        expect((await element($, "1.1#0"))?.props.autoFocus).toBe(true)
        await enter($, "1.1", "Yes")
        await open($)
        expect(moves.at(-1)).toBe("keyboard to 1.2#0")
        expect(await chosen($)).toBe("1.2")
        expect((await element($, "1.2#0"))?.props.autoFocus).toBe(true)
        expect((await element($, "1.1#1"))?.props.autoFocus).toBeUndefined()
    })

    test("in one that no message answered", async ($, on) => {
        const { five, open, say, chosen } = answering(on)
        await five($)
        await say($, { text: "1.1. Yes\n1.2. No" })
        await open($)
        expect(await chosen($)).toBe("1.3")
    })

    test("in the top line when each has an answer or was answered", async ($, on) => {
        const { start, ask, open, say, enter, moves, element, chosen } =
            answering(on)
        await start($)
        await ask($, { questions: [{ text: "A?" }, { text: "B?" }] })
        await say($, { text: "1.1. Yes" })
        await open($)
        await enter($, "1.2", "No")
        await open($)
        expect(moves.at(-1)).toBe("keyboard to put#0")
        expect(await chosen($)).toBeUndefined()
        expect((await element($, "put#0"))?.props.autoFocus).toBe(true)
    })

    test("in the first question when all were answered by a message", async ($, on) => {
        const { start, ask, open, say, chosen } = answering(on)
        await start($)
        await ask($, { questions: [{ text: "A?" }, { text: "B?" }] })
        await say($, { text: "1.1. Yes\n1.2. No" })
        await open($)
        expect(await chosen($)).toBe("1.1")
    })
})

describe("the keys", () => {
    test("Enter keeps an answer and goes on, and from the last question to the top line", async ($, on) => {
        const view = answering(on)
        const { start, ask, open, enter, moves, answers } = view
        const { element, order, file } = view
        await start($)
        await ask($, { questions: [{ text: "A?" }, { text: "B?" }] })
        await open($)
        moves.length = 0
        await enter($, "1.1", "Yes")
        expect(answers()).toEqual({ "1.1": "Yes" })
        expect(file().list.questions[0]?.answer?.text).toBe("Yes")
        expect(moves).toEqual(["keyboard to 1.2#0"])
        // Enter empties a field that keeps its key.
        expect(await order($)).toEqual(["put#0", "1.1#1", "1.2#0"])
        expect((await element($, "1.1#1"))?.props.value).toBe("Yes")
        await enter($, "1.2")
        expect(answers()).toEqual({ "1.1": "Yes" })
        expect(moves.at(-1)).toBe("keyboard to put#0")
    })

    test("Enter goes to a question that came after it was drawn", async ($, on) => {
        const { start, ask, open, go, enter, moves } = answering(on)
        await start($)
        await ask($, { questions: [{ text: "A?" }] })
        await open($)
        await go($, "1.1")
        await ask($, { group: "1", questions: [{ text: "B?" }] })
        await enter($, "1.1", "Yes")
        expect(moves.at(-1)).toBe("keyboard to 1.2#0")
    })

    test("going to another field keeps what was typed, also in the file", async ($, on) => {
        const { five, open, write, go, answers, file, chosen } = answering(on)
        await five($)
        await open($)
        await write($, "1.1", "Yes")
        expect(answers()).toEqual({})
        await go($, "1.2")
        expect(answers()).toEqual({ "1.1": "Yes" })
        expect(file().list.questions[0]?.answer?.text).toBe("Yes")
        expect(await chosen($)).toBe("1.2")
        await go($, "put")
        expect(await chosen($)).toBeUndefined()
    })

    test("typing in another field keeps what was typed in the last one", async ($, on) => {
        const { five, open, write, answers, clock } = answering(on)
        await five($)
        await open($)
        await write($, "1.1", "Yes")
        await write($, "1.2", "No")
        expect(answers()).toEqual({ "1.1": "Yes" })
        await clock.advance(1000)
        expect(answers()).toEqual({ "1.1": "Yes", "1.2": "No" })
    })

    test("Enter in the top line goes to the first question", async ($, on) => {
        const { five, open, go, enter, moves, box } = answering(on)
        await five($)
        await open($)
        await enter($, "1.1", "Yes")
        await go($, "put")
        await enter($, "put")
        expect(moves.at(-1)).toBe("keyboard to 1.1#1")
        expect(box.fills).toBe(0)
    })

    test("1 in the top line puts the answers in the prompt, and other letters do nothing", async ($, on) => {
        const { five, open, write, go, box, closed, say } = answering(on)
        await five($)
        await open($)
        await write($, "1.1", "Yes")
        // An overruled assumption has the same form.
        await write($, "2.2", "No, Prices")
        await go($, "put")
        for (const text of ["y", "2", "12", " "]) await write($, "put", text)
        expect(box.fills).toBe(0)
        await write($, "put", "y1")
        expect(box.text).toBe("1.1. Yes\n2.2. No, Prices\n")
        expect(closed).toEqual(["tcw"])
        await say($)
    })

    test("1 in a question's own field is an answer, and puts nothing in the prompt", async ($, on) => {
        const { five, open, write, go, clock, box, closed, answers } =
            answering(on)
        await five($)
        await open($)
        await write($, "1.1", "1")
        await clock.advance(1000)
        await write($, "1.2", "Yes, 1")
        await go($, "2.2")
        await write($, "2.2", "1")
        await go($, "put")
        expect(answers()).toEqual({ "1.1": "1", "1.2": "Yes, 1", "2.2": "1" })
        expect(box.fills).toBe(0)
        expect(closed).toEqual([])
    })

    test("the mark goes to a question of any number", async ($, on) => {
        const { start, open, go, give, chosen } = answering(on)
        await start($)
        const list = listOf(10)
        // A question that was brought back may have three numbers.
        const brought = {
            number: "3.1.2",
            state: "open",
            text: "Old?",
        } as const
        give("questions", { ...list, questions: [...list.questions, brought] })
        await open($)
        for (const number of ["1.10", "3.1.2", "1.1"]) {
            await go($, number)
            expect(await chosen($)).toBe(number)
        }
    })

    test("1 with nothing written does nothing", async ($, on) => {
        const { five, open, write, box, closed, topLine } = answering(on)
        await five($)
        await open($)
        await write($, "put", "1")
        expect(box.fills).toBe(0)
        expect(closed).toEqual([])
        expect(await topLine($)).toBe(NO_ANSWER)
    })
})

test("a move of the keyboard that Claude Code refuses changes no mark", async ($, on) => {
    const { five, open, go, enter, ring, chosen, answers } = answering(on)
    await five($)
    await open($)
    ring.refusal = "no"
    await go($, "2.1")
    expect(await chosen($)).toBe("1.1")
    await enter($, "1.1", "Yes")
    expect(await chosen($)).toBe("1.1")
    expect(answers()).toEqual({ "1.1": "Yes" })
})

describe("what is typed", () => {
    test("is kept apart from the list, and kept there a second after the last key", async ($, on) => {
        const { five, open, element, clock, answers, file, mounted } =
            answering(on)
        const writes = counting(on)
        await five($)
        await open($)
        const key = "1.1#0"
        const field = await element($, key)
        expect(field?.props.value).toBe("")
        const ui = await mounted($)
        writes.length = 0
        let typed = ""
        for (const letter of "abcdefghijklmnopqrstuvwxyz0123456789") {
            typed += letter
            await ui.input({ key, text: typed, kind: "change" } as never)
            await clock.advance(200)
        }
        expect(new Set(writes)).toEqual(new Set(["typing"]))
        expect(writes).toHaveLength(36)
        await clock.advance(1000)
        expect(writes.filter((one) => one === "questions")).toHaveLength(1)
        expect(answers()).toEqual({ "1.1": typed })
        expect(file().list.questions[0]?.answer?.text).toBe(typed)
        await ui.unmount()
    })

    test("is not drawn again in the field that has the keyboard, since a key pressed meanwhile would be lost", async ($, on) => {
        const { five, open, write, clock, element, go, answers } = answering(on)
        await five($)
        await open($)
        const drawn = async (more: object = {}) =>
            (await element($, "1.1#0", more))?.props.value
        for (const text of ["Yes", "Yes, and", ""]) {
            await write($, "1.1", text)
            await clock.advance(1000)
            expect(answers()["1.1"] ?? "").toBe(text)
            expect(await drawn()).toBe("")
        }
        await write($, "1.1", "No")
        await go($, "1.2")
        expect(await drawn()).toBe("No")
        await go($, "1.1")
        await write($, "1.1", "Nobody")
        await clock.advance(1000)
        expect(await drawn()).toBe("No")
        // Beside the chat, while the keys go to the prompt.
        expect(await drawn(AWAY)).toBe("Nobody")
        // Back from there, and from the top line, the field has what was typed.
        expect(await drawn(DOCK)).toBe("Nobody")
        await write($, "1.1", "None")
        await go($, "put")
        expect(await drawn(DOCK)).toBe("None")
        await go($, "1.1")
        expect(await drawn(DOCK)).toBe("None")
    })

    test("leaves its field when a message answers the question, also one from a phone", async ($, on) => {
        const { five, open, write, clock, say, order, element } = answering(on)
        await five($)
        await open($)
        await write($, "1.1", "Yes")
        await clock.advance(1000)
        await say($, { text: "1.2. No", origin: { kind: "bridge" } })
        expect(await order($)).toContain("1.1#0")
        await say($, { text: "1.1. Yes", origin: { kind: "bridge" } })
        // One with the same key and the same text would keep what was typed.
        expect(await order($)).toContain("1.1#1")
        expect((await element($, "1.1#1"))?.props.value).toBe("")
    })

    test("takes the place of the field's text where it was cut, or changed in another terminal", async ($, on) => {
        const { five, open, write, clock, element, give, listNow } =
            answering(on)
        await five($)
        await open($)
        await write($, "1.1", "x".repeat(8000))
        await clock.advance(1000)
        const drawn = async () => (await element($, "1.1#0"))?.props.value
        expect(await drawn()).toHaveLength(7920)
        const list = listNow() ?? NO_QUESTIONS
        give("questions", {
            ...list,
            questions: list.questions.map((one) => ({
                ...one,
                answer: { at: 9e12, text: "Theirs" },
            })),
        })
        expect(await drawn()).toBe("Theirs")
    })

    test("is kept without the characters that Claude Code does not draw", async ($, on) => {
        const { five, open, write, clock, answers } = answering(on)
        await five($)
        await open($)
        await write($, "1.1", "One\u001b[31m\ttwo\nthree\u0007")
        await clock.advance(1000)
        expect(answers()).toEqual({ "1.1": "One[31m\ttwo\nthree" })
    })

    test("is not kept at all when there is no room left, and the view says so until a message is sent", async ($, on) => {
        const { five, open, write, clock, answers, text, say } = answering(on)
        await five($)
        await open($)
        await write($, "1.1", "x".repeat(9000))
        await write($, "1.2", "No")
        await clock.advance(1000)
        expect(answers()["1.2"]).toBeUndefined()
        // Under the question whose answer it was, and no other.
        expect((await text($)).split("This was cut")).toHaveLength(2)
        await say($, { text: "Refused." })
        expect(await text($)).toContain("This was cut")
        await say($, { text: "1.2. No" })
        expect(await text($)).not.toContain("This was cut")
    })

    test("does not stay in a field that was cut once the keyboard leaves it, and is not drawn again before", async ($, on) => {
        const { five, open, write, go, order, element, answers, clock } =
            answering(on)
        await five($)
        await open($)
        const keys = async (more: object = {}) =>
            (await order($, more)).slice(1, 4)
        await write($, "1.1", "x".repeat(9000))
        await clock.advance(1000)
        expect(await keys()).toEqual(["1.1#0", "1.2#0", "1.3#0"])
        // Claude Code leaves what was typed in a field that keeps its key and its text.
        await go($, "1.2")
        expect(await keys()).toEqual(["1.1#1", "1.2#0", "1.3#0"])
        await write($, "1.2", "No")
        await clock.advance(1000)
        expect(answers()["1.2"]).toBeUndefined()
        expect(await keys()).toEqual(["1.1#1", "1.2#0", "1.3#0"])
        // The next answer may be typed before the mod hears of the move.
        await write($, "1.3", "Also")
        await go($, "1.3")
        expect(await keys()).toEqual(["1.1#1", "1.2#1", "1.3#0"])
        expect((await element($, "1.2#1"))?.props.value).toBe("")
        await go($, "put")
        expect(await keys()).toEqual(["1.1#1", "1.2#1", "1.3#1"])
        // Only once for each time that it was cut.
        await go($, "1.2")
        await go($, "1.1")
        expect(await keys()).toEqual(["1.1#1", "1.2#1", "1.3#1"])
        // A full answer keeps its text, so that is no new text for the field either.
        await write($, "1.1", "x".repeat(7999))
        await go($, "1.2")
        expect((await keys())[0]).toBe("1.1#2")
        expect(answers()["1.1"]).toHaveLength(7920)
    })

    test("leaves its field once with Enter, also when it was cut, and stays when it fits again", async ($, on) => {
        const { five, open, write, enter, go, order, clock } = answering(on)
        await five($)
        await open($)
        await enter($, "1.1", "x".repeat(9000))
        expect((await order($)).slice(1, 3)).toEqual(["1.1#1", "1.2#0"])
        await write($, "1.2", "No")
        await enter($, "1.2", "No")
        expect((await order($)).slice(1, 3)).toEqual(["1.1#1", "1.2#1"])
        await go($, "1.1")
        await write($, "1.1", "x".repeat(8000))
        await clock.advance(1000)
        await write($, "1.1", "Yes")
        await go($, "1.2")
        expect((await order($)).slice(1, 3)).toEqual(["1.1#1", "1.2#1"])
    })

    test("does not stay in a field that was cut when Escape gives the keyboard to the prompt", async ($, on) => {
        const { five, open, write, order, clock } = answering(on)
        await five($)
        await open($)
        await write($, "1.1", "x".repeat(9000))
        await write($, "1.2", "No")
        await clock.advance(1000)
        const keyOf = async (more: object) =>
            (await order($, more)).find((key) => key?.startsWith("1.2#"))
        expect(await keyOf(DOCK)).toBe("1.2#0")
        await keyOf(AWAY)
        await clock.advance(50)
        expect(await keyOf(AWAY)).toBe("1.2#1")
        // Escape less than a second after the last key.
        await write($, "1.2", "No")
        await keyOf(AWAY)
        await clock.advance(1000)
        expect(await keyOf(AWAY)).toBe("1.2#2")
    })

    test("is cut to 8,000 characters as it is stored, and the view says so", async ($, on) => {
        const { five, open, write, clock, answers, text, enter, say } =
            answering(on)
        // Claude Code keeps no value of more than 100,000 characters.
        const noted: number[] = []
        on("state.set", { plugin: "tcw", key: "typing" }, (_, e, next) => {
            noted.push(e.value.value?.text.length ?? 0)
            return next(e)
        })
        await five($)
        await open($)
        await write($, "1.1", "x".repeat(200_000))
        expect(noted).toEqual([8001])
        await clock.advance(1000)
        expect(answers()["1.1"]).toHaveLength(7920)
        expect(await text($)).toContain("This was cut")
        // A message that leaves the answer where it is does not end that.
        await say($, { text: "Go on" })
        expect(await text($)).toContain("This was cut")
        // Nothing is said once the answer is not there any more.
        await enter($, "1.1", "")
        expect(await text($)).not.toContain("This was cut")
    })
})

describe("the rows keep their place while the view has the keyboard", () => {
    test("when the agent closes and adds questions, and take the usual order after it", async ($, on) => {
        const { five, open, ask, close, order, numbers, clock, rows } =
            answering(on)
        await five($)
        await open($)
        const before = (await order($, DOCK)).slice(0, 6)
        await close($, "1.1")
        await close($, "2.1")
        await ask($, { group: "1", questions: [{ text: "Four?" }] })
        await ask($, { title: "Three", questions: [{ text: "Five?" }] })
        const after = await order($, DOCK)
        expect(after.slice(0, 6)).toEqual(before)
        expect(await numbers($, DOCK)).toEqual([
            ...["1.1", "1.2", "1.3", "2.1", "2.2"],
            ...["1.4", "3.1"],
        ])
        expect(
            (await rows($, DOCK)).filter((row) => row === CLOSED)
        ).toHaveLength(2)
        const usual = ["1.2", "1.3", "1.4", "3.1", "2.2"]
        expect(await numbers($, AWAY)).toEqual(usual)
        await clock.advance(50)
        // The keyboard comes back, and nothing moves again.
        expect(await numbers($, DOCK)).toEqual(usual)
    })

    test("and when it leaves and comes back within 50 milliseconds", async ($, on) => {
        const { five, open, close, numbers, clock } = answering(on)
        await five($)
        await open($)
        await close($, "1.1")
        const before = await numbers($, DOCK)
        await numbers($, AWAY)
        await clock.advance(20)
        await numbers($, DOCK)
        await clock.advance(50)
        expect(await numbers($, DOCK)).toEqual(before)
    })

    test("a drawing without the keyboard and without a change writes nothing", async ($, on) => {
        const { five, open, close, numbers, clock } = answering(on)
        const writes = counting(on)
        await five($)
        await open($)
        await close($, "1.1")
        await numbers($, AWAY)
        await clock.advance(50)
        writes.length = 0
        await numbers($, AWAY)
        await clock.advance(1000)
        expect(writes).toEqual([])
    })

    test("and the keyboard comes back to its question, or to the start when that is gone", async ($, on) => {
        const { five, open, go, close, element, numbers, clock, chosen } =
            answering(on)
        await five($)
        await open($)
        await go($, "1.3")
        await close($, "1.1")
        await numbers($, AWAY)
        await clock.advance(50)
        const starts = async (key: string) =>
            (await element($, key, AWAY))?.props.autoFocus
        expect(await starts("1.3#0")).toBe(true)
        await close($, "1.3")
        await numbers($, AWAY)
        await clock.advance(50)
        expect(await starts("1.2#0")).toBe(true)
        expect(await chosen($, DOCK)).toBe("1.2")
    })

    test("a closed question with an answer stays, after the others, until it was sent", async ($, on) => {
        const { five, open, enter, close, rows, numbers, say } = answering(on)
        await five($)
        await open($)
        await enter($, "1.1", "Yes")
        await close($, "1.1")
        await open($)
        expect(await numbers($)).toEqual(["1.2", "1.3", "2.1", "2.2", "1.1"])
        expect(await rows($)).toContain(
            `${CLOSED} Your answer below was not sent.`
        )
        expect((await rows($))[0]).toBe("Questions for you: 3 open, 1 assumed")
        await say($, { text: "1.1. Yes" })
        await open($)
        expect(await numbers($)).toEqual(["1.2", "1.3", "2.1", "2.2"])
    })
})

describe("the answers in the prompt", () => {
    test("the top line says how many there are, and that they are in the prompt", async ($, on) => {
        const { five, open, write, topLine, place, closed, go, order } =
            answering(on)
        await five($)
        await open($)
        place.now = "dock"
        expect(await topLine($, DOCK)).toBe(NO_ANSWER)
        await write($, "1.1", "Yes")
        await go($, "put")
        expect(await topLine($, DOCK)).toBe(`1 written, not sent. ${UP_HERE}`)
        await write($, "put", "1")
        expect(await topLine($, DOCK)).toBe(
            "1 put in the prompt, not sent yet. Prompt empty? Press 1 again"
        )
        // Beside the chat the view stays open, and what was typed in the top line goes.
        expect(closed).toEqual([])
        expect((await order($, DOCK))[0]).toBe("put#1")
    })

    test("the top line takes two rows where its words and what Enter does do not fit on one", async ($, on) => {
        const { five, open, write, rows, go } = answering(on)
        await five($)
        await open($)
        await write($, "1.1", "Yes")
        await go($, "put")
        const one = `1 written, not sent. ${UP_HERE} `
        expect((await rows($))[1]).toBe(one)
        expect((await rows($, { bodyColumns: 74 }))[1]).toBe(one)
        expect((await rows($, { bodyColumns: 73 })).slice(1, 3)).toEqual([
            "1 written, not sent.",
            `${UP_HERE} `,
        ])
    })

    test("an answer has room for more than one row", async ($, on) => {
        const { five, open, element, boxes } = answering(on)
        await five($)
        await open($)
        // With a space at the right of what scrolls, Claude Code draws a long answer as one
        // row that ends in "…", also while it is typed.
        const all = (await boxes($)).map(({ props }) => props)
        const scrolling = all.filter((one) => one.overflowY === "scroll")
        expect(scrolling).toHaveLength(1)
        expect(all.filter((one) => one.paddingRight !== undefined)).toEqual([])
        // Beside the chat in a window of 110 columns, the answer has some 20.
        const enter = async (key: string, bodyColumns: number) =>
            (await element($, key, { bodyColumns }))?.props.submitLabel
        expect(await enter("1.1#0", 60)).toBe("next question")
        expect(await enter("1.1#0", 59)).toBe("next")
        expect(await enter("2.2#0", 59)).toBe("top line")
    })

    test("the way back to the list is told also then, and nobody is told to empty the prompt", async ($, on) => {
        const { five, open, write, text, place } = answering(on)
        await five($)
        await open($)
        place.now = "dock"
        await write($, "1.1", "Yes")
        for (const typed of [null, "1"]) {
            if (typed !== null) await write($, "put", typed)
            const shown = await text($, AWAY)
            expect(shown).toContain("To use the keys here, press Ctrl+X")
            expect(shown).not.toContain("empty the prompt")
        }
    })

    test("an answer changed after that is not in the prompt, and takes the place of the old one", async ($, on) => {
        const { five, open, write, topLine, place, box, go } = answering(on)
        await five($)
        await open($)
        place.now = "dock"
        await write($, "1.1", "Yes")
        await write($, "put", "1")
        box.text += "And thanks."
        await write($, "1.1", "No")
        await go($, "put")
        expect(await topLine($, DOCK)).toBe(`1 written, not sent. ${UP_HERE}`)
        await write($, "put", "1")
        await write($, "put", "1")
        expect(box.text).toBe("1.1. No\nAnd thanks.\n")
        // Also when Claude Code refused it once.
        await write($, "1.1", "Maybe")
        box.refusal = "dialog"
        await write($, "put", "1")
        box.refusal = null
        await write($, "put", "1")
        expect(box.text).toBe("1.1. Maybe\nAnd thanks.\n")
    })

    test("1 pressed twice changes no answer, and the message counts for the answers alone", async ($, on) => {
        const { five, open, write, go, box, say, listNow, answers } =
            answering(on)
        await five($)
        await open($)
        await write($, "1.1", "Yes")
        await write($, "1.3", "10")
        await go($, "put")
        await write($, "put", "1")
        box.text += "1"
        expect(box.text).toBe("1.1. Yes\n1.3. 10\n1")
        await say($, { text: box.text })
        expect(answers()).toEqual({})
        const all = listNow()?.questions.map(({ number, answer }) => [
            ...[number, answer?.sentAt !== undefined, answer?.missed],
        ])
        expect(all).toEqual([
            ["1.1", true, undefined],
            ["1.2", false, undefined],
            ["1.3", true, undefined],
            ["2.1", false, undefined],
            ["2.2", false, undefined],
        ])
    })

    test("opening the view again ends that", async ($, on) => {
        const { five, open, write, topLine, place } = answering(on)
        await five($)
        await open($)
        place.now = "dock"
        await write($, "1.1", "Yes")
        await write($, "put", "1")
        await open($)
        expect(await topLine($, DOCK)).toBe(`1 written, not sent. ${UP_HERE}`)
    })

    for (const [refusal, says, fillsLater] of [
        [
            "dialog",
            "Claude Code did not take them now. They are kept here. To try again, press 1",
            "1.1. Yes\n",
        ],
        [
            "no answer",
            "Claude Code did not say whether it took them. Look in the prompt first. To put them there, press 1",
            "1.1. Yes\n",
        ],
    ] as const)
        test(`when Claude Code says "${refusal}" the view stays and says so`, async ($, on) => {
            const view = answering(on)
            const { five, open, write, topLine, box, closed, answers } = view
            /** What the strip says once the person has closed the view. */
            const isSaidInPrompt = async ($: Engine) => {
                const [pane] = view.panes.splice(0)
                const strip = await stripOf($)
                const first = (await strip.find({ type: "Text" }))?.text
                await strip.unmount()
                if (pane !== undefined) view.panes.push(pane)
                return first?.includes("in the prompt")
            }
            await five($)
            await open($)
            await write($, "1.1", "Yes")
            box.refusal = refusal
            await write($, "put", "1")
            expect(await topLine($)).toBe(says)
            expect(closed).toEqual([])
            expect(answers()).toEqual({ "1.1": "Yes" })
            expect(await isSaidInPrompt($)).toBe(false)
            box.refusal = null
            // Where nothing was said, the text may have arrived all the same.
            if (refusal === "no answer") box.text = "1.1. Yes"
            await write($, "put", "1")
            expect(box.text).toBe(fillsLater)
            expect(closed).toEqual(["tcw"])
        })

    test("a message ends it, also one that answers nothing, but not one that is dropped", async ($, on) => {
        const { five, open, write, topLine, place, say, box } = answering(on)
        await five($)
        await open($)
        place.now = "dock"
        await write($, "1.1", "Yes")
        await write($, "put", "1")
        const inPrompt = /^1 put in the prompt/
        await say($, { text: "Refused." })
        expect(await topLine($, DOCK)).toMatch(inPrompt)
        // From a phone: the prompt stays as it is, and must not get a second copy.
        await say($, { text: "Go on.", origin: { kind: "bridge" } })
        expect(await topLine($, DOCK)).toBe(`1 written, not sent. ${UP_HERE}`)
        await write($, "put", "1")
        expect(box.text).toBe("1.1. Yes\n")
    })

    test("a message, or opening the view again, also ends what was said of a text that was refused", async ($, on) => {
        const { five, open, write, topLine, say, box } = answering(on)
        await five($)
        await open($)
        await write($, "1.1", "Yes")
        box.refusal = "dialog"
        for (const end of [() => say($), () => open($)]) {
            await write($, "put", "1")
            expect(await topLine($)).toContain("did not take them")
            await end()
            expect(await topLine($)).toBe(`1 written, not sent. ${UP_HERE}`)
        }
    })

    test("the strip comes back when the view closes, and says that they are there", async ($, on) => {
        const { five, open, write } = answering(on)
        const writes = counting(on)
        await five($)
        const strip = await stripOf($)
        const first = async () => (await strip.find({ type: "Text" }))?.text
        await open($)
        await write($, "1.1", "Yes")
        expect(await first()).toBeUndefined()
        writes.length = 0
        await write($, "put", "1")
        // Claude Code tells a mod nothing of a view that it closes itself, and draws the
        // strip again only when a value that it reads was written after that.
        expect(writes.at(-1)).toBe("pane")
        expect(await first()).toBe(
            "1 answer put in the prompt, not sent yet. Prompt empty? /tcw-questions"
        )
    })
})

describe("an answered question", () => {
    test("says when, and what the message did not have", async ($, on) => {
        const { five, open, write, go, say, rows, clock, element } =
            answering(on)
        await five($)
        await open($)
        await write($, "1.1", "Yes")
        await go($, "1.2")
        await write($, "1.2", "Only finance")
        await say($, { text: "1.1. Yes\n1.2. Everyone" })
        const at = new Date(clock.now()).toLocaleTimeString([], {
            hour: "2-digit",
            minute: "2-digit",
        })
        const line = `    You answered this at ${at}. Claude has not closed it yet.`
        const all = await rows($)
        expect(all).toContain(line)
        expect(all).toContain(
            `${line} Your message did not have what was written here: Only finance`
        )
        expect((await element($, "1.1#0"))?.props.value).toBe("")
    })

    for (const [count, isShort] of [
        [100, false],
        [101, true],
    ] as const)
        test(`says it in ${isShort ? "a short line" : "full"} when there are ${count}`, async ($, on) => {
            const { start, open, rows, give } = answering(on)
            await start($)
            // One more that waits for an answer does not count.
            const list = listOf(count + 1, { at: 1, sentAt: 1 })
            delete list.questions[count]?.answer
            give("questions", list)
            await open($)
            const all = await rows($)
            const says = (what: RegExp) =>
                all.filter((row) => what.test(row)).length
            expect(says(/^    Sent at \S+( [AP]M)?\.$/)).toBe(
                isShort ? count : 0
            )
            expect(says(/You answered this at/)).toBe(isShort ? 0 : count)
        })
})

describe("the lines that name keys", () => {
    const keys = async (
        $: Engine,
        rows: (engine: Engine, more?: object) => Promise<string[]>,
        more: object
    ) =>
        (await rows($, more)).filter((row) =>
            /^Up, Down|After the last/.test(row)
        )
    const LAST = "After the last question: Enter, then 1 puts all in the prompt"
    const ANOTHER = "Up, Down: another question"

    test("in each place on screen", async ($, on) => {
        const { five, open, rows, write, clock } = answering(on)
        await five($)
        await open($)
        expect(await keys($, rows, {})).toEqual([
            `${ANOTHER} · Esc: close, answers are kept`,
        ])
        expect(await keys($, rows, DOCK)).toEqual([
            `${ANOTHER} · Esc: the prompt, answers are kept`,
        ])
        expect(await keys($, rows, AWAY)).toEqual([])
        const box = {
            placement: "inline",
            scroll: { offset: 0, bodyRows: 8 },
        }
        const close = `${ANOTHER} · Esc: close, answers are kept`
        expect(await keys($, rows, box)).toEqual([LAST, close])
        await write($, "1.1", "Yes")
        await clock.advance(1000)
        expect(await keys($, rows, box)).toEqual([`1 written. ${LAST}`, close])
    })

    test("name Page Down only where the question does not fit, on one row of 80 columns", async ($, on) => {
        const { start, ask, open, rows } = answering(on)
        await start($)
        const lines = (count: number) => Array(count).fill("line").join("\n")
        await ask($, { questions: [{ text: "A?", background: lines(30) }] })
        await open($)
        const at = (bodyRows: number, bodyColumns = 80) =>
            keys($, rows, { scroll: { offset: 0, bodyRows }, bodyColumns })
        const SCROLLS = "Esc: close, answers are kept · PgDn, PgUp: scroll"
        expect(await at(22)).toEqual([`Up, Down: move · ${SCROLLS}`])
        expect(await at(22, 120)).toEqual([`${ANOTHER} · ${SCROLLS}`])
        // The question takes 35 rows, and the top three.
        expect(await at(37)).toHaveLength(1)
        expect((await at(37))[0]).toContain("PgDn")
        expect((await at(38))[0]).not.toContain("PgDn")
    })

    for (const [what, answer, height] of [
        ["no answer", undefined, 25],
        ["an answer of four rows", { at: 1, text: "a\nb\nc\nd" }, 28],
        ["the line that says when it was sent", { at: 1, sentAt: 1 }, 27],
        [
            "that line and a text that was not sent",
            { at: 1, sentAt: 1, missed: "a\nb\nc\nd" },
            30,
        ],
    ] as [string, Question["answer"], number][])
        test(`count the rows of ${what} for Page Down`, async ($, on) => {
            const { start, open, go, rows, give } = answering(on)
            await start($)
            const list = listOf(1, answer)
            const background = Array(20).fill("line").join("\n")
            const questions = list.questions.map((one) => ({
                ...one,
                background,
            }))
            give("questions", { ...list, questions })
            await open($)
            await go($, "1.1")
            const at = async (bodyRows: number) =>
                (
                    await keys($, rows, { scroll: { offset: 0, bodyRows } })
                ).join()
            // The top takes three more.
            expect(await at(height + 2)).toContain("PgDn")
            expect(await at(height + 3)).not.toContain("PgDn")
        })

    test("before 2.1.337 send the person to the top row for reading", async ($, on) => {
        const { five, open, rows } = answering(on, { version: "2.1.336" })
        await five($)
        await open($)
        const at = { scroll: { offset: 0, bodyRows: 6 } }
        expect(await keys($, rows, at)).toEqual([
            LAST,
            "Up, Down: move · Esc: close, answers are kept · top row: read on",
        ])
    })
})

test("an answer typed while another terminal wrote the file last joins that one's answers", async ($, on) => {
    const { five, open, write, go, answers, file, files, listNow } =
        answering(on)
    await five($)
    await open($)
    const last = file()
    const { changed } = last.list
    const questions = last.list.questions.map((one) =>
        one.number === "1.2"
            ? { ...one, answer: { at: 5, text: "Theirs" } }
            : one
    )
    files.set(FILE, {
        text: JSON.stringify({
            ...last,
            writer: "another",
            list: { ...last.list, questions },
        }),
        mtimeMs: 0,
    })
    await write($, "1.1", "Mine")
    await go($, "1.3")
    const both = { "1.1": "Mine", "1.2": "Theirs" }
    expect(answers()).toEqual(both)
    expect(listNow()?.changed).toBe(changed)
    const { list, writer } = file()
    expect(writer).not.toBe("another")
    expect(list.changed).toBe(changed)
    expect(list.questions.map(({ answer }) => answer?.text)).toEqual([
        ...["Mine", "Theirs"],
        ...[undefined, undefined, undefined],
    ])
})
