import type { On } from "claude-code"
import type { Engine } from "claude-code/testing"
import { describe, expect, test } from "claude-code/testing"

import type { Reply } from "./testing"
import { CHOICE, LISTED, json } from "./testing"
import { viewing } from "./testing-view"

const DOCK = { placement: "dock" } as const
const AWAY = { ...DOCK, isFocused: false } as const
const LATER = 1000

/**
 * A session in which every view has something to show: a question, a choice, and an item
 * that was mentioned. Claude Code tells a test of no `autoFocus` and of no number that the
 * keyboard's place has, so these tests hold only where the mod itself puts the keyboard.
 */
function views(on: On) {
    on("session.version", () => ({
        value: { version: "2.1.358", base: "2.1.358" },
    }))
    const session = viewing(on)
    const { clock, start, run, text, moves } = session
    /** Has Claude mention an item. */
    const mention = async ($: Engine) => {
        await $.session.append({
            door: "response",
            origin: { kind: "model", model: "m" },
            uuid: "row-1",
            message: {
                type: "assistant",
                role: "assistant",
                content: [{ type: "text", text: "Look at APP-1." }],
            },
        } as never)
        await clock.settle()
    }
    const begin = async ($: Engine) => {
        await start($)
        session.all.choice = () => json(CHOICE)
        await run($, "tcw work choice settle-audit APP-1 APP-2")
        await $.tool.call({
            tool: "mcp__tcw__ask_questions",
            title: "Export",
            questions: [{ text: "In euros only?" }],
        } as never)
        await mention($)
        moves.length = 0
    }
    /** Draws the pane, and lets pass what the mod does after a drawing. */
    const draw = async ($: Engine, more: object = DOCK) => {
        await text($, more)
        await clock.advance(LATER)
        await clock.settle()
    }
    return { ...session, mention, begin, draw }
}

/** Each view: its command, what follows that, and the element the keyboard starts on. */
const VIEWS: [string, string, RegExp][] = [
    ["tcw-work-item", "", /^keyboard to pick$/],
    ["tcw-work-item", "APP-2", /^keyboard to read again$/],
    ["tcw-browse", "", /^keyboard to find \d+$/],
    ["tcw-browse", "taxonomy", /^keyboard to find \d+$/],
    ["tcw-questions", "", /^keyboard to 1\.1#\d+$/],
    ["tcw-choices", "", /^keyboard to item 0#\d+$/],
    ["tcw-progress", "", /^keyboard to read again$/],
]

describe("the mod puts the keyboard where a view starts", () => {
    for (const [command, args, start] of VIEWS) {
        const name = `/${command} ${args}`.trim()

        test(`${name}, whatever the pane showed before`, async ($, on) => {
            const { begin, type, moves, draw } = views(on)
            await begin($)
            for (const [before, more] of VIEWS) {
                await type($, before, more)
                await draw($)
                moves.length = 0
                await type($, command, args)
                await draw($)
                expect(moves).toHaveLength(1)
                expect(moves[0]).toMatch(start)
            }
        })

        test(`${name}, once the pane gets the keyboard that the prompt had`, async ($, on) => {
            const { begin, type, moves, draw, ring } = views(on)
            await begin($)
            ring.refusal = "the pane does not hold the keyboard"
            await type($, command, args)
            await draw($, AWAY)
            ring.refusal = null
            await draw($, AWAY)
            expect(moves).toEqual([])
            await draw($)
            expect(moves).toHaveLength(1)
            expect(moves[0]).toMatch(start)
            // After that the keyboard is the person's.
            await draw($, AWAY)
            await draw($)
            expect(moves).toHaveLength(1)
        })
    }
})

test("Enter right behind a text goes to the first match, and the keyboard stays there", async ($, on) => {
    const { begin, type, submit, text, clock, moves, ring } = views(on)
    await begin($)
    ring.refusal = "the focus moved meanwhile"
    await type($, "tcw-browse")
    // The drawing plans the move that was refused before.
    await text($, DOCK)
    ring.refusal = null
    await submit($, "orders")
    await clock.advance(LATER)
    await clock.settle()
    expect(moves.at(-1)).toMatch(/^keyboard to entry /)
})

test("a move that was refused is made up for each time, not only once", async ($, on) => {
    const { begin, type, draw, moves, ring } = views(on)
    await begin($)
    for (const command of ["tcw-browse", "tcw-questions", "tcw-browse"]) {
        ring.refusal = "the focus moved meanwhile"
        await type($, command)
        ring.refusal = null
        moves.length = 0
        await draw($)
        expect(moves).toHaveLength(1)
    }
})

describe("a list to pick from that comes after its view", () => {
    /** The picker is open, and the project's items are still being read. */
    async function early($: Engine, on: On) {
        const session = views(on)
        let answer: (reply: Reply) => void = () => {}
        session.all.list = () => new Promise((resolve) => (answer = resolve))
        await session.start($)
        await session.mention($)
        session.moves.length = 0
        await session.type($, "tcw-work-item")
        await session.draw($)
        const arrive = async () => {
            answer(json(LISTED))
            await session.clock.settle()
        }
        return { ...session, arrive }
    }

    test("gets the keyboard, which was on a button that opens nothing", async ($, on) => {
        const { moves, arrive, draw } = await early($, on)
        expect(moves).toEqual(["keyboard to read again"])
        await arrive()
        await draw($)
        expect(moves.slice(1)).toEqual(["keyboard to pick"])
        await draw($)
        expect(moves).toHaveLength(2)
    })

    test("does not take it from where the person moved it", async ($, on) => {
        const { moves, arrive, draw, tabTo } = await early($, on)
        await tabTo($, "read again")
        moves.length = 0
        await arrive()
        await draw($)
        expect(moves).toEqual([])
    })

    test("does not take it while the person types in the prompt", async ($, on) => {
        const { moves, arrive, draw } = await early($, on)
        await arrive()
        await draw($, AWAY)
        expect(moves).toHaveLength(1)
        await draw($)
        expect(moves.slice(1)).toEqual(["keyboard to pick"])
    })

    test("does not take it from a field of the next view", async ($, on) => {
        const { moves, arrive, draw, type } = await early($, on)
        await type($, "tcw-browse")
        await draw($)
        moves.length = 0
        await arrive()
        await draw($)
        expect(moves).toEqual([])
    })
})

test("a list opened again after an entry had the keyboard has no key that is a letter", async ($, on) => {
    const { begin, type, tabTo, element, ring } = views(on)
    await begin($)
    await type($, "tcw-browse")
    await tabTo($, "app.work/APP-1-orders")
    const hotkey = async () => (await element($, "read again"))?.props.hotkey
    expect(await hotkey()).toBe("r")
    ring.refusal = "the pane does not hold the keyboard"
    await type($, "tcw-browse")
    expect(await hotkey()).toBeUndefined()
})

test("a button that has another place in the pane has another key, so that Claude Code waits for its drawing", async ($, on) => {
    const { begin, type, press, order } = views(on)
    await begin($)
    await type($, "tcw-work-item", "APP-2")
    expect((await order($))[0]).toBe("read again")
    await press($, "spec")
    expect((await order($)).slice(0, 2)).toEqual([
        "back",
        "read again after back",
    ])
})
