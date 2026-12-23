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
 * `/w/app`, a clock, the mod's store, and `tcw`. A string in place of a reply is the
 * reason `tcw` could not be run. Answers the clock, each time `tcw` was started, each
 * list of items the mod kept, the commands and tools it registered, and its store.
 * `listed` holds the names of the tools Claude Code has.
 * `setId` goes to another conversation, and `forget` empties the question list, as
 * Claude Code does for one it swaps in. What is put in `broken` fails from then on.
 */
export function machine(
    on: On,
    tcw: (args: string[]) => Reply | string | Promise<Reply | string>,
    root = "/w/app",
    env: Record<string, string> = {}
) {
    const runs: string[][] = []
    const lists: ItemList[] = []
    const registered: Record<string, unknown>[] = []
    const tools: Record<string, unknown>[] = []
    const listed: string[] = []
    const store = new Map<string, unknown>()
    const agents: { id: string; name?: string; description: string }[] = []
    const broken = new Set<"store" | "tools">()
    let id = "s1"
    let isForgotten = false
    const clock = mock.clock(on, { now: Date.UTC(2026, 0, 5, 12, 0) })
    mock.env(on, env)
    on("session.info", () => ({
        value: { transcriptPath: "/t.jsonl", platform: "macos" },
    }))
    on("session.root", () => ({ value: root }))
    on("fs.exists", (_, e) => ({
        value: e.path === "/w/app/.tcw/tcw-config.yaml",
    }))
    on("session.start", (_, e) => ({ cwd: e.cwd }))
    on("tool.call", () => ({ result: {} }))
    on("command.register", (_, e) => {
        registered.push({ ...e })
        return { value: { command: e.name } }
    })
    on("tool.register", (_, e) => {
        if (broken.has("tools")) return { deny: "no tools" }
        tools.push({ ...e })
        return { value: { tool: `mcp__tcw__${e.name}` } }
    })
    on("tool.list", () => ({
        value: listed.map((name) => ({ name })) as never,
    }))
    on("session.id", () => ({ value: id }))
    on("agent.list", () => ({ value: agents as never }))
    on("store.get", (_, e) =>
        broken.has("store") ? { deny: "no disk" } : { value: store.get(e.key) }
    )
    on("store.set", (_, e) => {
        if (broken.has("store")) return { deny: "no disk" }
        store.set(e.key, e.value)
        return { value: undefined }
    })
    on("state.get", { plugin: "tcw", key: "questions" }, async (_, e, next) => {
        const read = await next(e)
        return isForgotten && read.deny === undefined
            ? { value: { ...read.value, value: undefined } }
            : read
    })
    on("state.set", { plugin: "tcw", key: "questions" }, (_, e, next) => {
        isForgotten = false
        return next(e)
    })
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
    return {
        runs,
        clock,
        lists,
        registered,
        tools,
        listed,
        store,
        agents,
        broken,
        setId: (next: string) => {
            id = next
        },
        forget: () => {
            isForgotten = true
        },
    }
}

/** What `tcw work show --json` prints for an item with everything a pane shows. */
export const FULL_ITEM = {
    item: record("APP-2", "Sort orders", {
        priority: "high",
        tags: ["cli", "work"],
        parent: "app.work/APP-1-orders",
        children: ["app.work/APP-4-sort-by-customer"],
        "blocked-by": ["app.work/APP-3-number-orders"],
    }),
    request: "People cannot find **new** orders.",
    comments: [
        {
            at: "2026-01-06T10:00:00Z",
            author: "557058:1f-2a",
            text: "Keep the old order.",
        },
        { at: "2026-01-05T10:00:00Z", author: "Ada", text: "Agreed." },
    ],
    documents: [
        {
            stage: null,
            kind: "declaration",
            path: "/w/app/i/capabilities.yaml",
        },
        { stage: "spec", kind: "document", path: "/w/app/i/spec.md" },
        {
            stage: "implement",
            kind: "handoff",
            path: "/w/app/i/implement/handoff-1.md",
        },
        {
            stage: "review",
            kind: "round",
            number: 1,
            path: "/w/app/i/review/round-1.md",
        },
        {
            stage: "review",
            kind: "round",
            number: 2,
            verdict: "accepted",
            path: "/w/app/i/review/round-2.md",
        },
    ],
}

export const LISTED = {
    items: [
        record("APP-1", "Orders"),
        FULL_ITEM.item,
        record("APP-3", "Number orders", { stage: "completed" }),
        record("APP-4", "Sort by customer"),
    ],
}
