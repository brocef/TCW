import { STAGES } from "./commands"
import type { StageCommand } from "./commands"
import { clean } from "./texts"

const MOST_KEPT = 2000
const EXIT_CODE = /^Exit code (\d+)(?:\r?\n|$)/

/** Whether a move changed the item's stage, and to which, if the command printed it. */
export type Outcome =
    { isMoved: true; stage: string | null } | { isMoved: false }

/** The moves in a shell command. A dry run is none. */
export function movesIn(commands: StageCommand[]): StageCommand[] {
    return commands.filter(
        ({ verb, isDryRun }) => verb !== "prompt" && !isDryRun
    )
}

/**
 * Whether the last move in a shell command happened, or null where that cannot be told.
 * `text` is what the agent got back: Claude Code puts a failed command's exit code first.
 * `stages` are the item's stage before the command, and the one in the list read after it;
 * null where there is none.
 *
 * Neither the exit code nor the list is enough by itself. Agents often shorten the output
 * with a pipe, and the code is then lost. The list can be late, since Jira's search can lag
 * behind a move. `tcw` prints the new stage on a line of its own, which counts for more.
 */
export function judge(
    commands: StageCommand[],
    text: string,
    stages: { before: string | null; after: string | null }
): Outcome | null {
    const moves = movesIn(commands)
    const last = moves.at(-1)
    if (last === undefined || last.isBackground) return null
    const printed =
        text
            .split(/\r?\n/)
            .map((line) => line.trim())
            .filter((line) => STAGES.includes(line) && line !== stages.before)
            .at(-1) ?? null
    const isRefused = EXIT_CODE.exec(text)?.[1] === "3"
    // A later command in the same line can end with 3 too. With two moves, the first can
    // print its stage and the second be refused.
    if (printed !== null && (moves.length === 1 || !isRefused))
        return { isMoved: true, stage: printed }
    if (last.verb !== "advance") return null
    if (isRefused) return { isMoved: false }
    // The list is this folder's, and another checkout can have moved the item.
    if (last.isElsewhere || stages.before === null || stages.after === null)
        return null
    return stages.after === stages.before
        ? { isMoved: false }
        : { isMoved: true, stage: null }
}

/** The end of what a command printed, where the reason is, without its exit code. */
export function saidBy(text: string): string {
    return clean(text.replace(EXIT_CODE, "")).trim().slice(-MOST_KEPT)
}
