import type { On } from "claude-code"
import type { Engine } from "claude-code/testing"
import { describe, expect, test } from "claude-code/testing"

import { BACK, EXPLAIN, LATER, MORE, NOTHING_ASKED } from "./choices"
import { NO_QUESTIONS } from "./questions"
import { CHOICE, LISTED, json, record } from "./testing"
import type { Reply } from "./testing"
import { viewing } from "./testing-view"

const ASK = "tcw work choice settle-audit APP-1 APP-2"
const TELLS = "To answer from a list, type /tcw-choices in an empty prompt"
const NONE =
    "Claude has asked no choice about several items in this conversation."
const UNREADABLE =
    "Claude asked a newer choice that cannot be shown here. Answer it in the chat."
const NEWER = "Claude asked a newer choice. To see it, type /tcw-choices again."
const PUT_LABEL = "To put these answers in the prompt box, press 1"
const NO_ANSWER = "No answer yet"
const KEYS = "Up, Down: choose · Enter: answer · Esc: close, answers are kept"
const EMPTY_THE_PROMPT = "What you type goes to the prompt."
const QUESTION = CHOICE.question

const DOCK = { placement: "dock" } as const
const AWAY = { ...DOCK, isFocused: false } as const
const high = (bodyRows: number, more: object = {}) => ({
    placement: "inline",
    scroll: { offset: 0, bodyRows },
    ...more,
})

/** A choice about this many items, each with a note, whose names have no ticket key. */
function choiceOf(count: number, more: Record<string, unknown> = {}) {
    return {
        ...CHOICE,
        items: Array.from({ length: count }, (_, at) => ({
            given: `item-${at + 1}`,
            "full-id": `app.work/item-${at + 1}`,
            note: `Note ${at + 1}`,
        })),
        ...more,
    }
}

/** A session in which Claude can ask a choice, and what the person does with it. */
function choosing(on: On) {
    on("session.version", () => ({
        value: { version: "2.1.358", base: "2.1.358" },
    }))
    const beneath = viewing(on, ["terminal"], "/w/app", { HOME: "/home/u" })
    const { clock, all, type, element, rows, field, order } = beneath
    const open = ($: Engine) => type($, "tcw-choices")
    const ask = async ($: Engine, choice: object = CHOICE) => {
        all.choice = () => json(choice)
        await beneath.run($, ASK)
    }
    /** Starts, asks this choice and opens the list. */
    const begin = async ($: Engine, choice: object = CHOICE) => {
        await beneath.start($)
        await ask($, choice)
        await beneath.endTurn($)
        await open($)
    }
    /** The list on screen: the line above it, its rows, and the one it starts at. */
    const list = async ($: Engine, more: object = {}) => {
        const key = await listKey($, more)
        const props = (await element($, key, more))?.props ?? {}
        const options = (props.options ?? []) as {
            value: string
            label: string
        }[]
        return {
            key,
            label: String(props.label),
            values: options.map(({ value }) => value),
            labels: options.map(({ label }) => label),
            value: props.value,
            hasKeyboard: props.autoFocus === true,
        }
    }
    const mounted = ($: Engine, more: object) =>
        $.ui.mount({
            plugin: "tcw",
            surface: "terminal",
            viewport: { columns: 80, rows: 24, isFullscreen: true },
            component: "Pane",
            requestId: "tcw",
            props: {
                title: "TCW",
                isFocused: true,
                bodyColumns: 80,
                placement: "full",
                scroll: { offset: 0, bodyRows: 22 },
                view: {},
                ...more,
            },
        } as never)
    const listKey = async ($: Engine, more: object) => {
        const ui = await mounted($, more)
        const [found] = await ui.findAll({ type: "Select" })
        await ui.unmount()
        if (found?.key === undefined) throw new Error("no list")
        return found.key
    }
    /** Whether Enter in the line of the final page, or a pick in the list, does anything. */
    const enter = async ($: Engine) => {
        const ui = await mounted($, {})
        const [found] = await ui.findAll({ type: "Select" })
        if (found?.key !== undefined) {
            const options = found.props.options as { value: string }[]
            const value = String(found.props.value ?? options[0]?.value)
            await ui.select({ key: found.key, value })
        } else {
            const [input] = await ui.findAll({ type: "Input" })
            await ui.input({ key: input?.key ?? "", text: "", kind: "submit" })
        }
        await ui.unmount()
        await clock.settle()
    }
    /** Types in the line of the final page, as often as `times` says before a new drawing. */
    const write = async (
        $: Engine,
        text: string,
        more: object = {},
        times = 1
    ) => {
        const { key } = await field($, more)
        const ui = await mounted($, more)
        await Promise.all(
            Array.from({ length: times }, () =>
                ui.input({ key, text, kind: "change" })
            )
        )
        await ui.unmount()
        await clock.settle()
    }
    /** Answers each item in turn with these rows. */
    const answer = async ($: Engine, ...values: string[]) => {
        for (const value of values) await beneath.pick($, value)
    }
    const words = async ($: Engine, more: object = {}) =>
        (await rows($, more)).join("\n")
    return {
        ...beneath,
        open,
        ask,
        begin,
        list,
        enter,
        write,
        answer,
        words,
        order,
    }
}

describe("the line in the chat", () => {
    test("comes once, at the end of the turn in which Claude asked", async ($, on) => {
        const { start, ask, endTurn, said } = choosing(on)
        await start($)
        await ask($)
        expect(said).toEqual([])
        await endTurn($, { agentId: "a1" })
        expect(said).toEqual([])
        await endTurn($)
        expect(said).toEqual([TELLS])
        await endTurn($)
        expect(said).toEqual([TELLS])
    })
    test("comes after a tcw that is slower than the turn, which does not wait", async ($, on) => {
        const { start, run, all, endTurn, said, clock } = choosing(on)
        await start($)
        all.choice = async () => {
            await clock.sleep(3000)
            return json(CHOICE)
        }
        await run($, ASK)
        await endTurn($)
        expect(said).toEqual([])
        await clock.advance(3000)
        expect(said).toEqual([TELLS])
    })
    test("comes again for a choice that is asked again", async ($, on) => {
        const { begin, ask, endTurn, said } = choosing(on)
        await begin($)
        await ask($)
        await endTurn($)
        expect(said).toEqual([TELLS, TELLS])
    })
    const SILENT: [string, Reply][] = [
        ["without any option", json({ ...CHOICE, options: [] })],
        ["about one item", json(choiceOf(1))],
        ["that cannot be shown", { stdout: "x" }],
    ]
    for (const [name, reply] of SILENT)
        test(`does not come for a choice ${name}`, async ($, on) => {
            const { start, run, all, endTurn, said } = choosing(on)
            await start($)
            all.choice = () => reply
            await run($, ASK)
            await endTurn($)
            expect(said).toEqual([])
        })
    test("does not come without a choice", async ($, on) => {
        const { start, endTurn, said } = choosing(on)
        await start($)
        await endTurn($)
        expect(said).toEqual([])
    })
    test("does not come for a choice that was there when the mod started", async ($, on) => {
        const { start, endTurn, said, give } = choosing(on)
        await start($)
        const items = CHOICE.items.map(({ given, "full-id": id, note }) => ({
            given,
            id,
            note,
        }))
        give("choosing", { ...NOTHING_ASKED, next: { ...CHOICE, items } })
        await endTurn($)
        expect(said).toEqual([])
    })
    test("does not come when a later choice of the turn cannot be shown", async ($, on) => {
        const { start, ask, run, endTurn, said } = choosing(on)
        await start($)
        await ask($)
        await run($, `cd x && ${ASK}`)
        await endTurn($)
        expect(said).toEqual([])
    })
    test("does not come in the conversation after /clear", async ($, on) => {
        const { start, ask, endTurn, said, setId, forget } = choosing(on)
        await start($)
        await ask($)
        setId("s2")
        forget("choosing")
        await endTurn($)
        expect(said).toEqual([])
    })
})

describe("/tcw-choices", () => {
    test("waits until Claude has finished, unlike the other commands", async ($, on) => {
        const { start, registered } = choosing(on)
        await start($)
        const own = registered.find(({ name }) => name === "tcw-choices")
        expect(own?.description).toBe(
            "Answer what Claude asked about several items, from a list"
        )
        expect(own?.immediate).not.toBe(true)
        const others = registered.filter(({ name }) => name !== "tcw-choices")
        expect(others.length).toBeGreaterThan(3)
        for (const one of others) expect(one.immediate).toBe(true)
    })
    test("says when there is no choice, also after /clear", async ($, on) => {
        const { start, begin, open, panes, forget, setId } = choosing(on)
        await start($)
        expect(await open($)).toMatchObject({ text: NONE })
        expect(panes).toEqual([])
        await begin($)
        expect(panes).toHaveLength(1)
        setId("s2")
        forget("choosing")
        expect(await open($)).toMatchObject({ text: NONE })
    })
    test("says when the newer choice cannot be shown", async ($, on) => {
        const { begin, run, open, words } = choosing(on)
        await begin($)
        await run($, `cd x && ${ASK}`)
        const shown = await words($)
        expect(shown).toContain(UNREADABLE)
        expect(shown).not.toContain(NEWER)
        expect(await open($)).toMatchObject({ text: UNREADABLE })
    })
    test("waits for a choice that is being read", async ($, on) => {
        const { start, run, all, clock, type, list } = choosing(on)
        await start($)
        all.choice = async () => {
            await clock.sleep(2000)
            return json(CHOICE)
        }
        await run($, ASK)
        const opened = type($, "tcw-choices")
        await clock.advance(2000)
        expect(await opened).toEqual({})
        expect((await list($)).label).toBe("1 of 2, APP-1")
    })
    test("asks for as many rows as the window has, and closes with Escape", async ($, on) => {
        const { begin, openings } = choosing(on)
        await begin($)
        expect(openings).toHaveLength(1)
        expect(openings[0]).toMatchObject({
            id: "tcw",
            focus: true,
            placement: "full",
            closeOnEscape: true,
            rows: 1000,
        })
    })
    // Beside the chat another view may be there already, and its field had the keyboard.
    test("puts the keyboard in the list, and on the final page in its line", async ($, on) => {
        const { begin, answer, list, open, moves, field } = choosing(on)
        await begin($)
        expect(moves).toEqual([`keyboard to ${(await list($)).key}`])
        await answer($, "keep", "discard")
        moves.length = 0
        await open($)
        expect(moves).toEqual([`keyboard to ${(await field($)).key}`])
    })
    test("opens also where the keyboard cannot be moved", async ($, on) => {
        const { start, ask, open, ring, list, moves } = choosing(on)
        await start($)
        await ask($)
        ring.refusal = "not now"
        expect(await open($)).toEqual({})
        expect(moves).toEqual([])
        expect((await list($)).label).toBe("1 of 2, APP-1")
    })
    test("goes on at the same item once the pane was closed", async ($, on) => {
        const { begin, answer, panes, open, list } = choosing(on)
        await begin($)
        await answer($, "discard")
        const before = await list($)
        panes.length = 0
        await open($)
        const after = await list($)
        expect(after.label).toBe("2 of 2, APP-2")
        // Claude Code remembers a list by its key.
        expect(after.key).not.toBe(before.key)
    })
    test("shows a newer choice, which leaves the rows on screen until then", async ($, on) => {
        const { begin, answer, ask, open, list, words } = choosing(on)
        await begin($)
        await answer($, "discard")
        const before = await list($)
        expect(await words($)).not.toContain(NEWER)
        await ask($, choiceOf(3))
        expect(await list($)).toEqual(before)
        expect(await words($)).toContain(NEWER)
        await open($)
        expect((await list($)).label).toBe("1 of 3, item-1")
        expect(await words($)).not.toContain(NEWER)
    })
    test("asks again about an item whose note has changed", async ($, on) => {
        const { begin, answer, ask, open, list } = choosing(on)
        await begin($, choiceOf(3))
        await answer($, "keep", "discard", "keep")
        const again = choiceOf(3)
        const [, second] = again.items
        if (second !== undefined) second.note = "Another note"
        await ask($, again)
        await open($)
        expect(await list($)).toMatchObject({
            label: "2 of 3, item-2",
            value: undefined,
        })
    })
    test("asks again where the option that was picked says something else now", async ($, on) => {
        const { begin, answer, ask, open, list } = choosing(on)
        await begin($, choiceOf(3))
        await answer($, "discard", "keep", "keep")
        const options = CHOICE.options.map((one) =>
            one.id === "keep"
                ? { ...one, label: "Close it as not wanted" }
                : one
        )
        await ask($, choiceOf(3, { options }))
        await open($)
        expect(await list($)).toMatchObject({
            label: "2 of 3, item-2",
            value: undefined,
        })
    })
    test("reads the items again where the conversation has none", async ($, on) => {
        const { begin, ask, open, forget, list, clock } = choosing(on)
        await begin($)
        forget("choosing", "items")
        await ask($)
        await open($)
        await clock.settle()
        expect((await list($)).label).toBe("1 of 2, APP-1")
    })
    test("leaves the question list as it was", async ($, on) => {
        const { begin, answer, write, listNow, give } = choosing(on)
        give("questions", NO_QUESTIONS)
        await begin($)
        const before = listNow()
        await answer($, "keep", "keep")
        await write($, "1")
        expect(listNow()).toBe(before)
    })
})

describe("the list", () => {
    test("goes from the first item to the message, with going back", async ($, on) => {
        const { begin, answer, list, write, box, panes, words, clock } =
            choosing(on)
        await begin($, choiceOf(4))
        const at = async () => {
            const { label, value, hasKeyboard } = await list($)
            expect(hasKeyboard).toBe(true)
            return [label, value]
        }
        expect(await at()).toEqual(["1 of 4, item-1", undefined])
        await answer($, "keep", "recommend")
        expect(await at()).toEqual(["3 of 4, item-3", undefined])
        await answer($, BACK)
        expect(await at()).toEqual(["2 of 4, item-2", "recommend"])
        await answer($, "discard", LATER, "discuss")
        const final = await words($)
        expect(final).toContain(QUESTION)
        for (const line of [
            "1  Leave it as it is",
            "1  Discard it",
            "1  Talk about it first",
            "1  No answer",
        ])
            expect(final).toContain(line)
        expect(final).not.toContain("Do what the audit recommends")
        expect(final).toContain(PUT_LABEL)
        await clock.advance(60_000)
        await write($, "1")
        expect(box.text).toBe(
            [
                "Answers to the TCW choice settle-audit:",
                "- item-1: Leave it as it is (keep)",
                "- item-2: Discard it (discard)",
                "- item-4: Talk about it first (discuss)",
                "No answer: item-3",
                "",
            ].join("\n")
        )
        expect(box.fills).toBe(1)
        // It covered the prompt.
        expect(panes).toEqual([])
    })
    test("marks exactly the options of the project's own", async ($, on) => {
        const { begin, list } = choosing(on)
        await begin($)
        expect((await list($)).labels).toEqual([
            "Leave it as it is (this project's)",
            "Do what the audit recommends",
            "Discard it",
            "Talk about it first",
            "No answer now",
            "What these options mean",
        ])
    })
    test("has what the item is about above it where that fits, and the keys below", async ($, on) => {
        const { begin, list, rows, answer } = choosing(on)
        await begin($)
        // The first: six rows with the line above them, and three of what it is about.
        const HEAD = [QUESTION, "APP-1  Orders", "Discard: done in APP-3"]
        expect(await rows($, high(11))).toEqual([...HEAD, KEYS])
        expect((await list($, high(11))).label).toBe("1 of 2, APP-1")
        expect(await rows($, high(10))).toEqual(HEAD)
        expect((await list($, high(10))).label).toBe("1 of 2, APP-1")
        expect(await rows($, high(9))).toEqual([KEYS])
        expect((await list($, high(9))).label).toBe(
            "1 of 2, APP-1, Discard: done in APP-3"
        )
        expect(await rows($, high(7))).toEqual([])
        await answer($, "keep")
        expect(await rows($, high(22))).toEqual([
            QUESTION,
            "APP-2  Sort orders",
            KEYS,
        ])
        expect((await list($, high(6))).label).toBe(
            "2 of 2, APP-2, Sort orders"
        )
    })
    test("counts the rows of a long note", async ($, on) => {
        const { begin, rows } = choosing(on)
        const choice = choiceOf(2)
        const note = "word ".repeat(40).trim()
        if (choice.items[0] !== undefined) choice.items[0].note = note
        await begin($, choice)
        // Question, item, a note of three rows, and seven of the list.
        expect((await rows($, high(12)))[0]).toBe(QUESTION)
        expect(await rows($, high(11))).toEqual([KEYS])
    })
    test("counts the rows of a note whose words do not fill them", async ($, on) => {
        const { begin, rows, list } = choosing(on)
        const choice = choiceOf(2)
        const note = Array(4).fill("w".repeat(40)).join(" ")
        if (choice.items[0] !== undefined) choice.items[0].note = note
        await begin($, choice)
        // Each word has a row of its own, since two would be 81 columns.
        expect((await rows($, high(13)))[0]).toBe(QUESTION)
        expect((await rows($, high(12)))[0]).toBe(KEYS)
        expect((await list($, high(12))).values).toContain(EXPLAIN)
    })
    test("says beside the chat where Escape goes", async ($, on) => {
        const { begin, words } = choosing(on)
        await begin($)
        expect(await words($, DOCK)).toContain(
            "Up, Down: choose · Enter: answer · Esc: the prompt"
        )
        expect(await words($, DOCK)).not.toContain(EMPTY_THE_PROMPT)
        const away = await words($, AWAY)
        expect(away).toContain(EMPTY_THE_PROMPT)
        expect(away).not.toContain("Enter: answer")
    })
    test("tells of a newer choice before it tells of the keys", async ($, on) => {
        const { begin, ask, rows } = choosing(on)
        await begin($)
        await ask($, choiceOf(3))
        expect(await rows($, high(8))).toEqual([NEWER])
        expect(await rows($, high(9))).toEqual([NEWER, KEYS])
        expect((await rows($, high(12))).slice(-2)).toEqual([NEWER, KEYS])
    })
    for (const bodyRows of [6, 11, 22])
        test(`reaches every row in a pane of ${bodyRows} rows, and starts at the answer`, async ($, on) => {
            const { begin, pick, list } = choosing(on)
            const more = high(bodyRows)
            const options = Array.from({ length: 25 }, (_, at) => ({
                ...CHOICE.options[1],
                id: `o${at}`,
                label: `Option ${at}`,
            }))
            await begin($, choiceOf(3, { options }))
            const met: string[] = []
            for (let count = 0; count < 30; count += 1) {
                const { values } = await list($, more)
                if (met.includes(values[0] ?? "")) break
                expect(values.length).toBeLessThan(bodyRows)
                expect(values.at(-1)).toBe(MORE)
                met.push(...values.slice(0, -1))
                await pick($, MORE, more)
            }
            expect(met).toEqual([
                ...options.map(({ id }) => id),
                LATER,
                EXPLAIN,
            ])
            expect((await list($, more)).values[0]).toBe("o0")
            while (!(await list($, more)).values.includes("o24"))
                await pick($, MORE, more)
            await pick($, "o24", more)
            expect(await list($, more)).toMatchObject({ value: undefined })
            while (!(await list($, more)).values.includes(BACK))
                await pick($, MORE, more)
            await pick($, BACK, more)
            const back = await list($, more)
            expect(back.value).toBe("o24")
            expect(back.values).toContain("o24")
            // On another page no row has the answer.
            await pick($, MORE, more)
            expect((await list($, more)).value).toBe(undefined)
        })
    test("takes a pick for the item that was on screen, and for no other", async ($, on) => {
        const { begin, pick, list, choiceNow } = choosing(on)
        await begin($, choiceOf(3))
        await pick($, "discard", {}, 2)
        expect((await list($)).label).toBe("2 of 3, item-2")
        expect(choiceNow()?.answers).toEqual(["discard", null, null])
    })
    test("shows no sign that cannot be drawn", async ($, on) => {
        const { begin, rows, list, pick, press } = choosing(on)
        const choice = choiceOf(2, { question: "What\u0007?" })
        choice.options = choice.options.map((one) => ({
            ...one,
            label: `Do\u0007 ${one.id}`,
            description: "Its\u0007 words",
            instruction: "Its\u0007 text",
        }))
        if (choice.items[0] !== undefined) choice.items[0].note = "A\u0007 note"
        await begin($, choice)
        const BAD = /[\u0000-\u0008]/
        expect((await rows($)).slice(0, 3)).toEqual([
            "What?",
            "item-1",
            "A note",
        ])
        expect((await list($)).labels.join("")).not.toMatch(BAD)
        await pick($, EXPLAIN)
        expect((await rows($)).join("")).not.toMatch(BAD)
        await press($, "back to the list")
        await pick($, "keep")
        await pick($, "keep")
        expect((await rows($)).slice(0, 2)).toEqual(["What?", "2  Do keep"])
    })
})

describe("what the options mean", () => {
    test("shows each description, and the instruction of the project's own alone", async ($, on) => {
        const { begin, answer, rows, press, list } = choosing(on)
        await begin($)
        await answer($, "discard", EXPLAIN)
        const shown = await rows($)
        const [keep, recommend, discard, discuss] = CHOICE.options
        expect(shown).toEqual([
            "back to the list",
            "Leave it as it is (this project's)",
            keep?.description ?? "",
            `Claude is told: ${keep?.instruction}`,
            "Do what the audit recommends",
            recommend?.description ?? "",
            "Discard it",
            discard?.description ?? "",
            "Talk about it first",
            discuss?.description ?? "",
        ])
        await press($, "back to the list")
        expect((await list($)).label).toBe("2 of 2, APP-2")
    })
    test("goes back with b or Enter, and scrolls under what goes back", async ($, on) => {
        const { begin, answer, element, order, boxes } = choosing(on)
        await begin($)
        await answer($, EXPLAIN)
        const [key = ""] = await order($)
        expect((await element($, key))?.props).toMatchObject({
            hotkey: "b",
            autoFocus: true,
        })
        const scrolls = async (more: object) =>
            (await boxes($, more)).filter(
                ({ props }) => props.overflowY === "scroll"
            ).length
        expect(await scrolls(high(22))).toBe(1)
        // With few rows the whole pane scrolls.
        expect(await scrolls(high(11))).toBe(0)
    })
    test("tells of a newer choice", async ($, on) => {
        const { begin, answer, ask, words } = choosing(on)
        await begin($)
        await answer($, EXPLAIN)
        await ask($, choiceOf(3))
        expect(await words($)).toContain(NEWER)
    })
    test("says when what is typed goes to the prompt", async ($, on) => {
        const { begin, answer, words } = choosing(on)
        await begin($)
        await answer($, EXPLAIN)
        expect(await words($, AWAY)).toContain(EMPTY_THE_PROMPT)
        expect(await words($, DOCK)).not.toContain(EMPTY_THE_PROMPT)
    })
})

describe("the final page", () => {
    /** The time at which the clock of the tests stands. */
    const time = (clock: { now: () => number }) =>
        new Date(clock.now()).toLocaleTimeString([], {
            hour: "2-digit",
            minute: "2-digit",
        })
    const REFUSED =
        "Claude Code did not take them now. Press 1 to try again, or type this in the prompt:"
    const UNKNOWN =
        "Claude Code did not say whether it took them. Look in the prompt first."
    const MESSAGE = [
        "Answers to the TCW choice settle-audit:",
        "- APP-1: Leave it as it is (keep)",
        "- APP-2: Discard it (discard)",
    ].join("\n")

    test("is not left by Enter 40 times, which puts nothing in the prompt", async ($, on) => {
        const { begin, enter, box, field } = choosing(on)
        await begin($, choiceOf(12))
        for (let count = 0; count < 40; count += 1) await enter($)
        expect(box.fills).toBe(0)
        for (let count = 0; count < 3; count += 1) {
            const { props } = await field($).catch(() => ({ props: {} }))
            if ("label" in props) {
                expect(props).toMatchObject({
                    label: PUT_LABEL,
                    submitLabel: "back",
                    autoFocus: true,
                })
                return
            }
            await enter($)
        }
        throw new Error("the final page did not come")
    })
    test("goes back to the last item with Enter", async ($, on) => {
        const { begin, answer, enter, list } = choosing(on)
        await begin($)
        await answer($, "keep", "discard")
        await enter($)
        expect(await list($)).toMatchObject({
            label: "2 of 2, APP-2",
            value: "discard",
        })
    })
    test("says so without any answer, and 1 does nothing then", async ($, on) => {
        const { begin, answer, field, write, box, words } = choosing(on)
        await begin($)
        await answer($, LATER, LATER)
        expect((await field($)).props.label).toBe(NO_ANSWER)
        await write($, "1")
        expect(box.fills).toBe(0)
        const shown = await words($)
        expect(shown).toContain("2  No answer")
        expect(shown).not.toContain("Put in the prompt")
        expect(await words($, AWAY)).toContain(EMPTY_THE_PROMPT)
    })
    test("takes a 1 typed twice at once for one, and nothing but a 1", async ($, on) => {
        const { begin, answer, write, box } = choosing(on)
        await begin($)
        await answer($, "keep", "discard")
        await write($, "x")
        expect(box.fills).toBe(0)
        await write($, "1", {}, 2)
        expect(box.fills).toBe(1)
        expect(box.text).toBe(`${MESSAGE}\n`)
    })
    test("leaves the last name whole when a 1 is typed behind the text", async ($, on) => {
        const { begin, answer, write, box, open } = choosing(on)
        await begin($)
        await answer($, "keep", LATER)
        await write($, "1", DOCK)
        box.text += "1"
        expect(box.text.split("\n").slice(-2)).toEqual([
            "No answer: APP-2",
            "1",
        ])
        // The text still stands whole, so 1 on this page again leaves one copy.
        await open($)
        await write($, "1", DOCK)
        expect(box.text.match(/Answers to/g)).toHaveLength(1)
    })
    test("says when the answers were put there, also when it is opened again", async ($, on) => {
        const { begin, answer, write, words, clock, open } = choosing(on)
        await begin($)
        await answer($, "keep", "discard")
        const put = `Put in the prompt at ${time(clock)}.`
        await write($, "1")
        await clock.advance(3_600_000)
        await open($)
        const line = `${put} If it is still there, Enter sends it.`
        expect(await words($)).toContain(line)
    })
    test("stays open beside the chat, and tells nobody to empty the prompt", async ($, on) => {
        const { begin, answer, write, words, closed, clock, field } =
            choosing(on)
        await begin($)
        await answer($, "keep", "discard")
        expect(await words($, AWAY)).toContain(EMPTY_THE_PROMPT)
        const before = (await field($, DOCK)).key
        await write($, "1", DOCK)
        expect(closed).toEqual([])
        const shown = await words($, AWAY)
        expect(shown).toContain(`Put in the prompt at ${time(clock)}.`)
        expect(shown).not.toContain(EMPTY_THE_PROMPT)
        // A new line to type in, which is empty.
        expect((await field($, DOCK)).key).not.toBe(before)
    })
    test("puts a changed answer in the place of the one before, and keeps other text", async ($, on) => {
        const { begin, answer, write, enter, words, box, clock } = choosing(on)
        await begin($)
        await answer($, "keep", "discard")
        box.text = "Also, thanks."
        await write($, "1", DOCK)
        expect(box.text).toBe(`Also, thanks.\n${MESSAGE}\n`)
        await enter($)
        await answer($, "keep")
        const shown = await words($, AWAY)
        expect(shown).toContain(
            `Put in the prompt at ${time(clock)}. You changed an answer since. 1 puts the new text there.`
        )
        expect(shown).not.toContain("Enter sends it")
        expect(shown).toContain(EMPTY_THE_PROMPT)
        await write($, "1", DOCK)
        expect(box.text).toBe(
            `Also, thanks.\n${MESSAGE.replace("Discard it (discard)", "Leave it as it is (keep)")}\n`
        )
    })
    test("tells of no change when only the names of the items did", async ($, on) => {
        const { begin, answer, write, enter, words, box, all, forget, open } =
            choosing(on)
        const items = CHOICE.items.map((one) => ({
            ...one,
            given: one["full-id"],
        }))
        await begin($, { ...CHOICE, items })
        await answer($, "keep", "discard")
        await write($, "1", DOCK)
        expect(box.text).toContain("- APP-2: ")
        // As after resuming, until the items were read, or without Jira.
        all.list = () => json({ items: [] })
        forget("items")
        await open($)
        const shown = await words($, AWAY)
        expect(shown).toContain("If it is still there, Enter sends it.")
        expect(shown).not.toContain("You changed an answer since.")
        expect(shown).not.toContain(EMPTY_THE_PROMPT)
        await enter($)
        await answer($, "keep")
        expect(await words($, DOCK)).toContain("You changed an answer since.")
    })
    test("tells of no change once the answer is the one of before again", async ($, on) => {
        const { begin, answer, write, enter, words } = choosing(on)
        await begin($)
        await answer($, "keep", "discard")
        await write($, "1", DOCK)
        for (const value of ["keep", "discard"]) {
            await enter($)
            await answer($, value)
        }
        expect(await words($, DOCK)).toContain("Enter sends it.")
    })
    test("tells of an answer that was changed while the text was on its way", async ($, on) => {
        const { begin, answer, write, words, box, give, choiceNow } =
            choosing(on)
        await begin($)
        await answer($, "keep", "discard")
        box.meanwhile = () =>
            give("choosing", {
                ...choiceNow(),
                answers: ["keep", "keep"],
                isChanged: true,
            })
        await write($, "1", DOCK)
        box.meanwhile = () => {}
        expect(box.text).toContain("- APP-2: Discard it (discard)")
        expect(await words($, DOCK)).toContain("You changed an answer since.")
        await write($, "1", DOCK)
        expect(await words($, DOCK)).toContain("Enter sends it.")
        expect(box.text.match(/Answers to/g)).toHaveLength(1)
    })
    test("does not promise a new text once all answers were taken away", async ($, on) => {
        const { begin, answer, write, enter, words, clock } = choosing(on)
        await begin($)
        await answer($, LATER, "discard")
        await write($, "1", DOCK)
        await enter($)
        await answer($, LATER)
        const shown = await words($, DOCK)
        expect(shown).toContain(
            `Put in the prompt at ${time(clock)}. You took all answers away since. That text stays there.`
        )
        expect(shown).not.toContain("1 puts the new text")
        expect(shown).toContain(NO_ANSWER)
    })
    test("shows the message when Claude Code refuses it, and leaves the prompt alone", async ($, on) => {
        const { begin, answer, write, words, box, panes } = choosing(on)
        await begin($)
        await answer($, "keep", "discard")
        box.text = "Mine"
        box.refusal = "dialog"
        await write($, "1")
        expect(box.text).toBe("Mine")
        const shown = await words($)
        expect(shown).toContain(REFUSED)
        expect(shown).toContain(MESSAGE)
        expect(shown).not.toContain("Put in the prompt at")
        expect(panes).toHaveLength(1)
        box.refusal = null
        await write($, "1")
        expect(box.text).toBe(`Mine\n${MESSAGE}\n`)
    })
    test("keeps what was put there before a refusal", async ($, on) => {
        const { begin, answer, write, enter, words, box, open } = choosing(on)
        await begin($)
        await answer($, "keep", "discard")
        await write($, "1", DOCK)
        await enter($)
        await answer($, "keep")
        box.refusal = "dialog"
        await write($, "1", DOCK)
        await open($)
        expect(await words($, DOCK)).toContain("You changed an answer since.")
        box.refusal = null
        await write($, "1", DOCK)
        expect(box.text.match(/Answers to/g)).toHaveLength(1)
    })
    test("shows no message to type once all answers were taken away", async ($, on) => {
        const { begin, answer, write, enter, words, box } = choosing(on)
        await begin($)
        await answer($, LATER, "discard")
        box.refusal = "dialog"
        await write($, "1")
        await enter($)
        await answer($, LATER)
        expect(await words($)).not.toContain(REFUSED)
        expect(await words($)).toContain(NO_ANSWER)
    })
    test("says to look when Claude Code did not answer, and names no time then", async ($, on) => {
        const { begin, answer, write, words, box, open, panes } = choosing(on)
        await begin($)
        await answer($, "keep", "discard")
        await write($, "1", DOCK)
        box.refusal = "no answer"
        await write($, "1", DOCK)
        const shown = await words($)
        expect(shown).toContain(UNKNOWN)
        expect(shown).not.toContain("Put in the prompt at")
        expect(panes).toHaveLength(1)
        await open($)
        const again = await words($)
        expect(again).not.toContain(UNKNOWN)
        expect(again).not.toContain("Put in the prompt at")
    })
    test("has its line to type in first where not all fits", async ($, on) => {
        const { begin, answer, rows, boxes, ask, open } = choosing(on)
        await begin($, choiceOf(5))
        await answer($, "keep", "recommend", "discard", "discuss", LATER)
        const COUNTS = [
            QUESTION,
            "1  Leave it as it is",
            "1  Do what the audit recommends",
            "1  Discard it",
            "1  Talk about it first",
            "1  No answer",
        ]
        const line = `${PUT_LABEL} `
        expect(await rows($, high(7))).toEqual([...COUNTS, line])
        expect(await rows($, high(6))).toEqual([line, ...COUNTS])
        // What does not fit scrolls under the line, where a part of the pane can.
        const scrolls = async (more: object) =>
            (await boxes($, more)).some(
                ({ props }) => props.overflowY === "scroll"
            )
        expect(await scrolls(high(6))).toBe(false)
        await ask($, choiceOf(2, { question: "x ".repeat(700) }))
        await open($)
        await answer($, "keep", "keep")
        expect(await scrolls(high(16))).toBe(true)
    })
    test("tells of a newer choice", async ($, on) => {
        const { begin, answer, ask, words } = choosing(on)
        await begin($)
        await answer($, "keep", "discard")
        await ask($, choiceOf(3))
        expect(await words($)).toContain(NEWER)
    })
    test("gives a message without titles and notes", async ($, on) => {
        const { all, begin, answer, write, box } = choosing(on)
        all.list = () =>
            json({
                items: [
                    { ...LISTED.items[0], title: "MARKED-TITLE" },
                    record("APP-9", "MARKED-TITLE"),
                ],
            })
        const choice = {
            ...CHOICE,
            items: CHOICE.items.map((one) => ({ ...one, note: "MARKED-NOTE" })),
        }
        await begin($, choice)
        await answer($, "keep", "recommend")
        await write($, "1")
        expect(box.text).toContain("- APP-1: ")
        expect(box.text).not.toContain("MARKED")
    })
})

describe("the settings", () => {
    for (const setting of ["choices", "interface"])
        test(
            `with ${setting} off there is no line and no command`,
            { options: { [setting]: false } },
            async ($, on) => {
                const {
                    start,
                    ask,
                    endTurn,
                    said,
                    registered,
                    type,
                    commands,
                } = choosing(on)
                await start($)
                await ask($)
                await endTurn($)
                expect(said).toEqual([])
                const names = registered.map(({ name }) => name)
                expect(names).not.toContain("tcw-choices")
                expect(names.includes("tcw-work-item")).toBe(
                    setting === "choices"
                )
                await type($, "tcw-choices")
                expect(commands).toEqual(["tcw-choices"])
            }
        )
    test("outside a TCW project there is no line and no command", async ($, on) => {
        const { start, run, endTurn, said, registered, type, commands } =
            viewing(on, ["terminal"], "/elsewhere")
        await start($)
        await run($, ASK)
        await endTurn($)
        await type($, "tcw-choices")
        expect([said, registered, commands]).toEqual([[], [], ["tcw-choices"]])
    })
    test(
        "with choices turned off in a running session the pane closes",
        { options: { choices: false } },
        async ($, on) => {
            const { start, closed } = choosing(on)
            const before = {
                shape: "pane-2",
                value: { trail: [{ kind: "choice" }], copies: [] },
            }
            // What the mod left there before it was loaded again.
            on(
                "state.get",
                { plugin: "tcw", key: "pane" },
                async (_, e, next) => {
                    const read = await next(e)
                    return read.deny === undefined && read.value.version === 0
                        ? { value: { ...read.value, value: before as never } }
                        : read
                }
            )
            await start($)
            expect(closed).toEqual(["tcw"])
        }
    )
    test("the choice of before is there after the mod was loaded again", async ($, on) => {
        const { start, give, open, list } = choosing(on)
        await start($)
        const items = CHOICE.items.map(({ given, "full-id": id, note }) => ({
            given,
            id,
            note,
        }))
        const shown = { ...CHOICE, items }
        give("choosing", {
            ...NOTHING_ASKED,
            shown,
            answers: ["keep", null],
            at: 1,
        })
        await open($)
        expect((await list($)).label).toBe("2 of 2, APP-2")
    })
})
