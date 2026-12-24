import type { EngineInterface, On } from "claude-code"

import { PANE } from "./reading"

/**
 * A permission question takes the keyboard from the pane at once, and an Enter or a 1 meant
 * for the pane then answers it with "Yes". So while the person presses keys there, the
 * question waits. Nothing here decides anything: Claude Code's decision goes on as it came.
 */

/** How long no key may have been pressed before the question comes, in milliseconds. */
const PAUSE = 1500
/**
 * How long a question is held at most. Claude Code gives a listener 10 seconds. Where the mode
 * is not known, all questions of one turn together are held no longer than this.
 */
const LONGEST = 8000
/** How often the mod looks whether a key was pressed. */
const STEP = 100

/** Goes up with each sign of a key in the pane. */
let keys = 0
/** How long questions were held in this turn while the mode was not known. */
let held = 0
/** Up to when that is counted, so that two that wait side by side count once. */
let counted = 0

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
    on("turn.start", (_, e, next) => {
        // The turns of subagents do not count, or their number would add up.
        if (e.agentId === undefined) held = 0
        return next(e)
    })
    on("tool.check", async ($, e, next) => {
        const verdict = await next(e)
        // Without the ID of a call another mod only wants to know, and nobody is asked.
        if (verdict.decision === "ask" && e.tool_use_id !== undefined) {
            try {
                const mode = await modeOf($)
                // The approver is who can answer this call: the person, or a host, which is
                // a program that shows the person the question. Without one nobody can. The
                // mode is the session's, and a subagent can have one of its own. Each version
                // that tells the mode names the approver too; 2.1.299 does neither.
                const isAsked =
                    mode === undefined ||
                    (e.approver !== undefined &&
                        (mode !== "auto" || isForPerson(e.tool, verdict)))
                if (isAsked)
                    await waitForPause($, next.signal, mode === undefined)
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
 * Whether the person is asked in auto mode. Claude Code says "ask" there of each call that it
 * then settles by itself, and holding those would slow a whole turn down for no question.
 */
function isForPerson(
    tool: string,
    {
        rule,
        hook,
        plugin,
        setting,
    }: { rule?: string; hook?: string; plugin?: string; setting?: string }
): boolean {
    return ASKS.test(tool) || (rule ?? hook ?? plugin ?? setting) !== undefined
}

/** The permission mode, or undefined where Claude Code does not say it, as in 2.1.325. */
async function modeOf($: EngineInterface): Promise<unknown> {
    try {
        return (await $.state.get({ plugin: "engine", key: "mode" })).value
    } catch {
        return undefined
    }
}

/**
 * Waits until the person pauses, or the pane no longer has the keyboard. With `isCounted` the
 * time goes off what is left for this turn, since the call may be one that nobody is asked
 * about, and a turn can have many.
 */
async function waitForPause(
    $: EngineInterface,
    signal: AbortSignal,
    isCounted: boolean
): Promise<void> {
    const began = await $.clock.now()
    let now = began
    let last = began
    let seen = keys
    while (
        now - last < PAUSE &&
        now + STEP - began <= LONGEST &&
        !(isCounted && held + STEP > LONGEST) &&
        (await hasKeyboard($))
    ) {
        const from = now
        await $.clock.sleep(STEP, { signal })
        now = await $.clock.now()
        if (isCounted) {
            held += Math.max(0, now - Math.max(from, counted))
            counted = now
        }
        if (keys !== seen) last = now
        seen = keys
    }
}

async function hasKeyboard($: EngineInterface): Promise<boolean> {
    return (await $.ui.panes()).some((one) => one.id === PANE && one.isFocused)
}
