import type { EngineInterface } from "claude-code"

import type { ListedItem } from "./types"

/** What `tcw` answered, or one sentence a person can act on. */
export type Answer<T> =
    { isAnswered: true; value: T } | { isAnswered: false; problem: string }

const TIME_LIMIT_SECONDS = 30
const TO_UPDATE = "To update tcw, run: pipx install --force tcw-cli"

const MISSING = `The tcw command is not installed, or Claude Code cannot find it. ${TO_UPDATE}`
const TOO_OLD = `This needs a newer tcw than the one installed. ${TO_UPDATE}`
const SLOW = `tcw did not answer within ${TIME_LIMIT_SECONDS} seconds.`

type Json = Record<string, unknown>

/** Every item of the project, finished ones included. */
export async function readList(
    $: EngineInterface
): Promise<Answer<ListedItem[]>> {
    const answer = await askTcw($, ["work", "list", "--all", "--json"])
    if (!answer.isAnswered) return answer
    const { items } = answer.value
    if (!Array.isArray(items)) return failed(TOO_OLD)
    return answered(items.map(listedItem))
}

function listedItem(record: Json): ListedItem {
    return {
        id: textOf(record["full-id"]),
        key: textOrNull(record.key),
        title: textOf(record.title),
        stage: textOf(record.stage),
    }
}

/**
 * Runs `tcw` with these arguments, without a shell, and reads the JSON object it
 * prints. A failure of any kind becomes a sentence, never an error.
 */
async function askTcw(
    $: EngineInterface,
    args: string[]
): Promise<Answer<Json>> {
    let done
    try {
        done = await $.process.run(["tcw", ...args], {
            cwd: await $.session.root(),
            timeoutMs: TIME_LIMIT_SECONDS * 1000,
        })
    } catch (error) {
        const reason = String(error instanceof Error ? error.message : error)
        if (/still running/.test(reason)) return failed(SLOW)
        return failed(
            /ENOENT|not found/i.test(reason)
                ? MISSING
                : `tcw could not be started: ${reason}`
        )
    }
    if (done.exitCode !== 0) {
        return failed(
            done.stderr.trim() || `tcw failed, with exit code ${done.exitCode}.`
        )
    }
    if (done.isStdoutTruncated)
        return failed("tcw printed more than Claude Code can read at once.")
    const value = parsed(done.stdout)
    return value === null ? failed(TOO_OLD) : answered(value)
}

function parsed(text: string): Json | null {
    try {
        const value: unknown = JSON.parse(text)
        return typeof value === "object" && value !== null
            ? (value as Json)
            : null
    } catch {
        return null
    }
}

function answered<T>(value: T): Answer<T> {
    return { isAnswered: true, value }
}

function failed(problem: string): { isAnswered: false; problem: string } {
    return { isAnswered: false, problem }
}

function textOf(value: unknown): string {
    return typeof value === "string" ? value : ""
}

function textOrNull(value: unknown): string | null {
    return typeof value === "string" ? value : null
}
