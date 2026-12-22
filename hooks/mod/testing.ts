import type { On } from "claude-code"
import { mock } from "claude-code/testing"

import type { ItemList } from "./types"

/** What a stand-in for `tcw` does with its arguments. */
export type Reply = {
    exitCode?: number
    stdout?: string
    stderr?: string
    isTruncated?: boolean
}

/** A record as `tcw work list --json` prints it, by its ticket key. */
export function record(
    key: string,
    title: string,
    more: Record<string, unknown> = {}
) {
    const folder = `${key}-${title.toLowerCase().replace(/ /g, "-")}`
    return {
        "full-id": `app.work/${folder}`,
        key,
        title,
        stage: "spec",
        ...more,
    }
}

export function json(value: unknown): Reply {
    return { stdout: JSON.stringify(value) }
}

export const TERMINAL = {
    cwd: "/w/app",
    surface: "terminal",
    isInteractive: true,
} as const

/**
 * Stands in for the machine beneath the mod: a session in the TCW project
 * `/w/app`, a clock, and `tcw`. A string in place of a reply is the reason `tcw`
 * could not be run. Answers the clock, each time `tcw` was started, and each list
 * of items the mod kept.
 */
export function machine(
    on: On,
    tcw: (args: string[]) => Reply | string | Promise<Reply | string>,
    root = "/w/app"
) {
    const runs: string[][] = []
    const lists: ItemList[] = []
    const clock = mock.clock(on, { now: Date.UTC(2026, 0, 5, 12, 0) })
    on("session.root", () => ({ value: root }))
    on("fs.exists", (_, e) => ({
        value: e.path === "/w/app/.tcw/tcw-config.yaml",
    }))
    on("session.start", (_, e) => ({ cwd: e.cwd }))
    on("tool.call", () => ({ result: {} }))
    on("process.run", async (_, e) => {
        const [program, ...args] = e.argv
        if (program !== "tcw") return { deny: `unexpected program ${program}` }
        runs.push(args)
        const reply = await tcw(args)
        if (typeof reply === "string") return { deny: reply }
        const {
            exitCode = 0,
            stdout = "",
            stderr = "",
            isTruncated = false,
        } = reply
        return {
            value: {
                exitCode,
                stdout,
                stderr,
                isStdoutTruncated: isTruncated,
                isStderrTruncated: false,
            },
        }
    })
    on("state.set", { plugin: "tcw", key: "items" }, (_, e, next) => {
        lists.push(e.value.value)
        return next(e)
    })
    return { runs, clock, lists }
}
