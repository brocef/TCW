import type { EngineInterface, On } from "claude-code"

import { PANE } from "./reading"

/**
 * A permission question takes the keyboard from the pane at once, and an Enter or a 1 meant
 * for the pane then answers it with "Yes". So while the person presses keys there, the
 * question waits. Nothing here decides anything: Claude Code's decision goes on as it came.
 */

/** How long no key may have been pressed before the question comes, in milliseconds. */
const PAUSE = 1500
/** How long a question is held at most. Claude Code gives a listener 10 seconds. */
const LONGEST = 8000
/** How often the mod looks whether a key was pressed. */
const STEP = 100

/** Goes up with each sign of a key in the pane. */
let keys = 0

/** Notes that the person pressed a key in the pane, or clicked or scrolled there. */
export function noteKey(): void {
    keys += 1
}

/** Holds each question back that Claude Code is about to ask while the pane has the keyboard. */
export function holdQuestions(on: On): void {
    on("ui.input", { requestId: PANE }, (_, e, next) => {
        noteKey()
        return next(e)
    })
    on("ui.press", { requestId: PANE }, (_, e, next) => {
        noteKey()
        return next(e)
    })
    on("ui.select", { requestId: PANE }, (_, e, next) => {
        noteKey()
        return next(e)
    })
    // Page Down, and Up and Down where they scroll. The mod scrolls too.
    on("ui.scroll", { requestId: PANE }, (_, e, next) => {
        if (e.origin.kind === "person") noteKey()
        return next(e)
    })
    on("tool.check", async ($, e, next) => {
        const verdict = await next(e)
        // Without the ID of a call another mod only wants to know, and nobody is asked.
        if (verdict.decision === "ask" && e.tool_use_id !== undefined) {
            try {
                if (await isForPerson($, e.tool, verdict))
                    await waitForPause($, next.signal)
            } catch {
                // The question comes at once, as it does without this mod.
            }
        }
        return verdict
    })
}

/** The tools whose question only a person can answer, in every mode. */
const ASKS = /^(?:AskUserQuestion|ExitPlanMode)$/

/**
 * Whether the person is asked, as far as can be told. In auto mode Claude Code says "ask" of
 * each call that it then settles by itself, and holding those would slow a whole turn down
 * for no question. Where the mode cannot be learned, as in 2.1.325, each call is held.
 */
async function isForPerson(
    $: EngineInterface,
    tool: string,
    { rule, hook, plugin }: { rule?: string; hook?: string; plugin?: string }
): Promise<boolean> {
    if (ASKS.test(tool) || (rule ?? hook ?? plugin) !== undefined) return true
    try {
        const { value } = await $.state.get({ plugin: "engine", key: "mode" })
        return value !== "auto"
    } catch {
        return true
    }
}

/** Waits until the person pauses, or the pane no longer has the keyboard. */
async function waitForPause(
    $: EngineInterface,
    signal: AbortSignal
): Promise<void> {
    const began = await $.clock.now()
    let now = began
    let last = began
    let seen = keys
    while (
        now - last < PAUSE &&
        now + STEP - began <= LONGEST &&
        (await hasKeyboard($))
    ) {
        await $.clock.sleep(STEP, { signal })
        now = await $.clock.now()
        if (keys !== seen) last = now
        seen = keys
    }
}

async function hasKeyboard($: EngineInterface): Promise<boolean> {
    return (await $.ui.panes()).some((one) => one.id === PANE && one.isFocused)
}
