import type { On } from "claude-code"
import type { Engine } from "claude-code/testing"
import { describe, expect, test } from "claude-code/testing"

import { viewing } from "./testing-view"

const ASK = {
    decision: "ask",
    reason: "The path is outside the project.",
    rule: "Bash(rm:*)",
} as const

const PLACE = { component: "Pane", requestId: "tcw", plugin: "tcw" } as const

const mounted = ($: Engine) =>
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
        },
    } as never)

/** Types in the list's field, or presses Enter there. */
async function input($: Engine, kind: "change" | "submit") {
    const ui = await mounted($)
    const field = (await ui.findAll({ type: "Input" }))[0]
    await ui.input({ key: field?.key, text: "o", kind } as never)
}

async function press($: Engine) {
    const ui = await mounted($)
    const button = (await ui.findAll({ type: "Button" }))[0]
    await ui.press({ key: button?.key } as never)
}

function focus($: Engine, kind: string) {
    const element = "read again"
    return $.ui.focus({ ...PLACE, element, origin: { kind } } as never)
}

/** Up or Page Down where Claude Code scrolls with it, or the mod's own scrolling. */
function roll($: Engine, kind: string) {
    const place = { offset: 0, by: 1, bodyRows: 10, contentRows: 20 }
    return $.ui.scroll({ ...PLACE, ...place, origin: { kind } } as never)
}

/** A session whose shell commands Claude Code decides with `verdict.is`. */
function deciding(on: On) {
    const beneath = viewing(on)
    const { clock, panes } = beneath
    const verdict = { is: ASK as object }
    on("tool.check", () => verdict.is as never)
    on("ui.scroll", () => ({}))
    on("turn.start", (_, e) => ({ turnId: e.turnId }))
    /** Asks whether a command may run, and notes when the answer came. */
    const check = ($: Engine, more: object = {}) => {
        const began = clock.now()
        const asked = { after: null as number | null, answer: null as unknown }
        void $.tool
            .check({
                tool: "Bash",
                input: { command: "rm x" },
                tool_use_id: "t1",
                ...more,
            } as never)
            .then((answer) => {
                asked.after = clock.now() - began
                asked.answer = answer
            })
        return asked
    }
    /** Raises what a key raises, this many times and this far apart. */
    const repeat = async (
        key: () => Promise<unknown>,
        times: number,
        apart: number
    ) => {
        for (let count = 0; count < times; count += 1) {
            await key()
            await clock.advance(apart)
        }
    }
    const open = async ($: Engine) => {
        await beneath.start($)
        await beneath.type($, "tcw-browse")
    }
    /** The keyboard goes to the prompt, and the pane stays. */
    const leave = () => {
        for (const pane of panes) pane.isFocused = false
    }
    return { ...beneath, verdict, check, press: repeat, open, leave }
}

describe("a permission question while the pane has the keyboard", () => {
    test("comes 1.5 seconds later when no key is pressed", async ($, on) => {
        const { open, check, clock } = deciding(on)
        await open($)
        const asked = check($)
        await clock.advance(1400)
        expect(asked.after).toBe(null)
        await clock.advance(200)
        expect(asked).toEqual({ after: 1500, answer: ASK })
    })
    test("comes 1.5 seconds after the last key", async ($, on) => {
        const { open, check, clock, press } = deciding(on)
        await open($)
        const asked = check($)
        await press(() => roll($, "person"), 5, 500)
        expect(asked.after).toBe(null)
        await clock.advance(2000)
        // The last key came after 2 seconds, and was noticed at the next look.
        expect(asked).toEqual({ after: 3600, answer: ASK })
    })
    test("comes after 8 seconds, however many keys follow", async ($, on) => {
        const { open, check, press } = deciding(on)
        await open($)
        const asked = check($)
        await press(() => roll($, "person"), 20, 500)
        expect(asked).toEqual({ after: 8000, answer: ASK })
    })
    test("comes at once when the pane loses the keyboard", async ($, on) => {
        const { open, check, clock, leave } = deciding(on)
        await open($)
        const asked = check($)
        await clock.advance(500)
        leave()
        await clock.advance(1000)
        expect(asked).toEqual({ after: 600, answer: ASK })
    })
    test("waits for each of two at once", async ($, on) => {
        const { open, check, clock } = deciding(on)
        await open($)
        const one = check($)
        await clock.advance(700)
        const other = check($, { tool_use_id: "t2", agentId: "a1" })
        await clock.advance(3000)
        expect([one.after, other.after]).toEqual([1500, 1500])
    })
    test("comes at once when the mod cannot tell where the keyboard is", async ($, on) => {
        const { open, check, clock, panes } = deciding(on)
        await open($)
        const during = check($)
        await clock.advance(500)
        // The mod's own code then throws.
        panes.splice(0, 1, null as never)
        await clock.advance(1000)
        const from = check($)
        await clock.settle()
        expect(during).toEqual({ after: 600, answer: ASK })
        expect(from).toEqual({ after: 0, answer: ASK })
    })
})

describe("what counts as a key", () => {
    const EVENTS: [string, boolean, ($: Engine) => Promise<unknown>][] = [
        ["a letter in a field", true, ($) => input($, "change")],
        ["Enter in a field", true, ($) => input($, "submit")],
        ["a button", true, press],
        ["a move of the keyboard", true, ($) => focus($, "person")],
        ["a move that the mod makes", false, ($) => focus($, "plugin")],
        ["scrolling", true, ($) => roll($, "person")],
        ["scrolling by the mod", false, ($) => roll($, "plugin")],
    ]
    for (const [name, counts, act] of EVENTS)
        test(`${name}: ${counts ? "yes" : "no"}`, async ($, on) => {
            const { open, check, clock } = deciding(on)
            await open($)
            const asked = check($)
            await clock.advance(1000)
            await act($)
            await clock.advance(1000)
            expect(asked.after).toBe(counts ? null : 1500)
        })
    test("a row that is picked: yes", async ($, on) => {
        const { start, type, check, clock } = deciding(on)
        await start($)
        // The list of the items that Claude has named.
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
        await type($, "tcw-work-item")
        const asked = check($)
        await clock.advance(1000)
        const ui = await mounted($)
        await ui.select({ key: "pick", value: "app.work/APP-1-orders" })
        await clock.advance(1000)
        expect(asked.after).toBe(null)
    })
})

describe("nothing is held", () => {
    for (const decision of ["allow", "deny"])
        test(`when Claude Code decides to ${decision}`, async ($, on) => {
            const { open, check, clock, verdict } = deciding(on)
            await open($)
            verdict.is = { decision, reason: "A rule says so." }
            const asked = check($)
            await clock.settle()
            expect(asked).toEqual({ after: 0, answer: verdict.is })
        })
    test("while the keyboard is in the prompt, or no pane is open", async ($, on) => {
        const { open, check, clock, leave, panes } = deciding(on)
        await open($)
        leave()
        const beside = check($)
        await clock.settle()
        panes.length = 0
        const without = check($)
        await clock.settle()
        expect(beside).toEqual({ after: 0, answer: ASK })
        expect(without).toEqual({ after: 0, answer: ASK })
    })
    test("when another mod only wants to know", async ($, on) => {
        const { open, check, clock } = deciding(on)
        await open($)
        const asked = check($, { tool_use_id: undefined })
        await clock.settle()
        expect(asked).toEqual({ after: 0, answer: ASK })
    })
})

describe("in a permission mode", () => {
    const BARE = { decision: "ask", reason: "It needs approval." }
    /** Whether Claude Code's decision about a call is held in this mode. */
    const isHeld = async (
        $: Engine,
        on: On,
        mode: string | undefined,
        /** Who can answer the call, as Claude Code says it; undefined for nobody. */
        approver: string | undefined,
        verdict: object,
        more: object = {}
    ) => {
        // "?" is a Claude Code that refuses to say it.
        on("state.get", { plugin: "engine", key: "mode" }, () =>
            mode === "?"
                ? { deny: "no such value" }
                : { value: { value: mode, version: 1 } as never }
        )
        const all = deciding(on)
        await all.open($)
        all.verdict.is = verdict
        const asked = all.check($, { approver, ...more })
        await all.clock.settle()
        const isWaiting = asked.after === null
        await all.clock.advance(2000)
        expect(asked.answer).toEqual(verdict)
        return isWaiting
    }
    test("in auto mode, a call that Claude Code settles without the person is not held", async ($, on) => {
        expect(await isHeld($, on, "auto", "person", BARE)).toBe(false)
    })
    for (const more of [
        { rule: "Bash(rm:*)" },
        { hook: "PreToolUse" },
        { plugin: "guard" },
        { setting: "permissions.blockReadsOutsideWorkingDirectories" },
    ])
        test(`in auto mode, one that a ${Object.keys(more)[0]} has asked about is`, async ($, on) => {
            expect(
                await isHeld($, on, "auto", "person", { ...BARE, ...more })
            ).toBe(true)
        })
    for (const tool of ["AskUserQuestion", "ExitPlanMode"])
        test(`in auto mode, ${tool} is, since only a person can answer it`, async ($, on) => {
            expect(await isHeld($, on, "auto", "person", BARE, { tool })).toBe(
                true
            )
        })
    // A subagent can have a mode of its own, and only the session's is told.
    for (const mode of ["default", "acceptEdits", "plan", "dontAsk"]) {
        // "host" is a program that shows the question to the person, such as VS Code.
        for (const approver of ["person", "host"])
            test(`in the mode ${mode}, one that a ${approver} can answer is`, async ($, on) => {
                expect(await isHeld($, on, mode, approver, BARE)).toBe(true)
            })
        test(`in the mode ${mode}, one that nobody can answer is not`, async ($, on) => {
            expect(await isHeld($, on, mode, undefined, ASK)).toBe(false)
        })
    }
    test("in auto mode, one that a host can answer and a rule has asked about is", async ($, on) => {
        expect(await isHeld($, on, "auto", "host", ASK)).toBe(true)
    })
    test("in auto mode, one that a host can answer and nothing has asked about is not", async ($, on) => {
        expect(await isHeld($, on, "auto", "host", BARE)).toBe(false)
    })
    test("in auto mode, one that nobody can answer is not", async ($, on) => {
        expect(await isHeld($, on, "auto", undefined, ASK)).toBe(false)
    })
    // 2.1.299 never says who can answer, and does not tell the mode.
    for (const mode of [undefined, "?"])
        for (const approver of ["person", undefined])
            test(`in the mode ${mode}, each is, with the approver ${approver}`, async ($, on) => {
                expect(await isHeld($, on, mode, approver, BARE)).toBe(true)
            })
})

describe("in one turn", () => {
    /** A key every 0.5 seconds for this long, while this question is due. */
    const hold = async (
        $: Engine,
        all: ReturnType<typeof deciding>,
        seconds: number,
        more: object = {}
    ) => {
        const asked = all.check($, more)
        await all.press(() => roll($, "person"), seconds * 2, 500)
        return asked
    }
    const turn = ($: Engine, agentId?: string) =>
        $.turn.start({ text: "", turnId: "turn-2", agentId } as never)
    /** Claude Code says this mode, or none, as in 2.1.325. */
    const say = (on: On, value: string | undefined) =>
        on("state.get", { plugin: "engine", key: "mode" }, () => ({
            value: { value, version: 1 } as never,
        }))

    test("nothing is held after 8 seconds in all, when the mode is not known", async ($, on) => {
        const all = deciding(on)
        await all.open($)
        const first = await hold($, all, 4)
        await all.clock.advance(2000)
        expect(first.after).toBe(5100)
        const second = await hold($, all, 6)
        expect(second).toEqual({ after: 2900, answer: ASK })
        // Also one that a rule asks about, as ASK is.
        const third = await hold($, all, 1)
        expect(third).toEqual({ after: 0, answer: ASK })
    })
    test("two that wait side by side count once", async ($, on) => {
        const all = deciding(on)
        await all.open($)
        const one = all.check($)
        await all.clock.advance(1000)
        const other = all.check($, { tool_use_id: "t2", agentId: "a1" })
        await all.clock.advance(2000)
        expect([one.after, other.after]).toEqual([1500, 1500])
        // 2.5 of the 8 seconds have gone.
        expect((await hold($, all, 8)).after).toBe(5500)
    })
    test("the next turn starts anew, but not one of a subagent", async ($, on) => {
        const all = deciding(on)
        await all.open($)
        await hold($, all, 9)
        await turn($, "a1")
        expect((await hold($, all, 1)).after).toBe(0)
        await turn($)
        expect((await hold($, all, 9)).after).toBe(8000)
    })
    for (const mode of ["default", "auto"])
        test(`each is held for its own 8 seconds in the mode ${mode}`, async ($, on) => {
            say(on, mode)
            const all = deciding(on)
            await all.open($)
            const more = { approver: "person" }
            expect((await hold($, all, 9, more)).after).toBe(8000)
            expect((await hold($, all, 9, more)).after).toBe(8000)
        })
})
