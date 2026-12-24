import { atom, update } from "claude-code"
import type { EngineInterface } from "claude-code"

import { NOTHING_ASKED, isTooLong } from "./choices"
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

async function changeChoice(
    $: EngineInterface,
    change: (last: Choosing) => Choosing
): Promise<Choosing> {
    // Kept with the conversation, as the questions are; see `changeQuestions`.
    return update($, choosing, change, { lasts: "transcript" })
}

/** The reads of all choices so far. Each waits for the one before, so that the last counts. */
let reading: Promise<void> = Promise.resolve()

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
