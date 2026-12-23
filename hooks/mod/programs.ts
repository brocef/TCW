/** Why a call to Claude Code failed, without the name of the call that it puts first. */
export function reasonOf(error: unknown): string {
    const reason = String(error instanceof Error ? error.message : error)
    return reason.replace(/^(?:tcw: )?\$\.[\w.]+: /, "")
}

/**
 * Why a program gave no answer: it is not there, it took too long, or the reason in
 * Claude Code's own words.
 */
export function whyNoAnswer(error: unknown): {
    kind: "missing" | "slow" | "other"
    reason: string
} {
    const reason = reasonOf(error)
    if (/still running/.test(reason)) return { kind: "slow", reason }
    if (/ENOENT|not found/i.test(reason)) return { kind: "missing", reason }
    return { kind: "other", reason }
}
