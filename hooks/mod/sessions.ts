import type { EngineInterface } from "claude-code"

/** It answers in about a tenth of a second. Nothing on screen waits for it. */
const TIME_LIMIT = 5000

/**
 * The IDs of the sessions that are open on this computer, by Claude Code's own list, or
 * null when that cannot be told. The list must hold the session that asks, whose ID is
 * `own`: one that does not is of another settings folder, or of a Claude Code that keeps
 * it otherwise.
 *
 * It runs the `claude` that is found first on PATH, which may be another version than
 * the one running: a mod cannot learn where its own program is.
 */
export async function openSessions(
    $: EngineInterface,
    own: string
): Promise<Set<string> | null> {
    try {
        const { exitCode, stdout } = await $.process.run(
            ["claude", "agents", "--json"],
            { timeoutMs: TIME_LIMIT }
        )
        const all: unknown = JSON.parse(stdout)
        if (exitCode !== 0 || !Array.isArray(all)) return null
        const ids = all.map((one) => one.sessionId as unknown)
        // One without an ID may be any session.
        if (!ids.every((id) => typeof id === "string")) return null
        return ids.includes(own) ? new Set(ids) : null
    } catch {
        return null
    }
}
