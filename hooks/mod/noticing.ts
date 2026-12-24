import { atom, read, update } from "claude-code"
import type { EngineInterface, On } from "claude-code"

import { NOTHING_ASKED, isTooLong, opened } from "./choices"
import { choiceCommand } from "./commands"
import { readChoice } from "./tcw"
import type { AskedChoice, Choosing } from "./types"

/**
 * Notices a choice that Claude asks with `tcw work choice`, and keeps it with the
 * conversation, beside the person's answers.
 */

const choosing = atom(
    { plugin: "tcw", key: "choosing" } as const,
    NOTHING_ASKED,
    { shape: "choosing-1" }
)

/** The choice that Claude asked last, and the person's answers. */
export async function keptChoice($: EngineInterface): Promise<Choosing> {
    return read($, choosing)
}

export async function changeChoice(
    $: EngineInterface,
    change: (last: Choosing) => Choosing
): Promise<Choosing> {
    // Kept with the conversation, as the questions are; see `changeQuestions`.
    return update($, choosing, change, { lasts: "transcript" })
}

/** The reads of all choices so far. Each waits for the one before, so that the last counts. */
let reading: Promise<void> = Promise.resolve()
/** Whether the person was not told yet of the choice that was noticed last. */
let isToTell = false

/**
 * Reads the choice again that a shell command asked, if it asked one. `folder` is the one
 * that the shell was in before the command.
 */
export function noteChoice(
    $: EngineInterface,
    command: string,
    folder: string
): void {
    const asked = choiceCommand(command)
    if (asked !== null)
        reading = reading
            .then(() => keepChoice($, asked, folder))
            // What cannot be kept, as when Claude Code exits meanwhile, is not shown.
            .catch(() => {})
}

/**
 * Keeps a choice as the next one. Only `/tcw-choices` shows it, so that the rows on screen
 * cannot change under the person's keys.
 */
async function keepChoice(
    $: EngineInterface,
    asked: string[] | "unreadable",
    folder: string
): Promise<void> {
    const id = await $.session.id()
    const next =
        asked === "unreadable" ? asked : await askAgain($, asked, folder)
    // After `/clear` the choice belongs to a conversation that is gone.
    if (next === null || (await $.session.id()) !== id) return
    await changeChoice($, (last) => ({
        ...last,
        next: JSON.stringify(next) === JSON.stringify(last.shown) ? null : next,
    }))
    isToTell = next !== "unreadable"
}

/** The choice as `tcw` prints it, or null when there is nothing to pick for several items. */
async function askAgain(
    $: EngineInterface,
    args: string[],
    folder: string
): Promise<AskedChoice | "unreadable" | null> {
    const answer = await readChoice($, args, folder)
    // `tcw` ran and said that the command is wrong, or nothing tells what was asked.
    if (!answer.isAnswered)
        return answer.exitCode === null ? "unreadable" : null
    const { items, options } = answer.value
    if (items.length < 2 || options.length === 0) return null
    return isTooLong(answer.value) ? "unreadable" : answer.value
}

/** What is said of a newer choice that has no list. */
export const UNREADABLE =
    "Claude asked a newer choice that cannot be shown here. Answer it in the chat."

/**
 * Has the view show the newest choice. Answers what to say instead when there is none that
 * can be shown.
 */
export async function openChoice($: EngineInterface): Promise<string | null> {
    await reading
    const { shown, next } = await changeChoice($, opened)
    if (next === "unreadable") return UNREADABLE
    return shown === null
        ? "Claude has asked no choice about several items in this conversation."
        : null
}

/**
 * Tells the person of the list at the end of the turn in which Claude asked. Claude does not
 * receive the line. A mod may listen for the end of a turn only once.
 */
export function tellOfChoice(on: On): void {
    on("turn.complete", async ($, e, next) => {
        const done = await next(e)
        // Afterwards, so that a slow `tcw` does not hold up the end of the turn.
        if (e.agentId === undefined) $.clock.after(0, () => tellNow($))
        return done
    })
}

async function tellNow($: EngineInterface): Promise<void> {
    await reading
    if (!isToTell) return
    isToTell = false
    // After `/clear` there is no choice any more.
    const { shown, next } = await keptChoice($)
    if (shown !== null || next !== null)
        // Typed after answers that wait in the prompt, it would be sent with them.
        $.ui.log("To answer from a list, type /tcw-choices in an empty prompt")
}
