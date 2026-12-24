import type { On } from "claude-code"
import { mock } from "claude-code/testing"

import type { Choosing, ItemList, QuestionList } from "./types"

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

/** What a stand-in for Claude Code's own tools gives back for a call. */
type ToolAnswer = (input: {
    tool: string
    command?: string
}) => ToolResult | Promise<ToolResult>
type ToolResult =
    { result: unknown; text?: string; isError?: true } | { deny: string }

/**
 * A path as a test writes it. On Windows, Claude Code hands `/w/app` on as `C:\\w\\app`.
 */
export function asWritten(path: string): string {
    return path.replace(/\\/g, "/").replace(/^[A-Za-z]:(?=\/)/, "")
}

/** The question files. A test may have files of its own as well. */
const SAVED = /[\\/]tcw-questions[\\/]/

/** What Claude Code empties when it swaps another conversation in. */
const KEPT = [
    "questions",
    "conversation",
    "hand",
    "typing",
    "cut",
    "answering",
    "choosing",
] as const
/** The list of items goes too, but a session reads it again at once. */
const EMPTIED = [
    ...KEPT,
    "items",
    "pane",
    "terms",
    "capabilities",
    "records",
] as const

export const TERMINAL = {
    cwd: "/w/app",
    surface: "terminal",
    isInteractive: true,
} as const

/**
 * Stands in for the machine beneath the mod: a session in the TCW project
 * `/w/app`, a clock, the mod's store, and `tcw`. A string in place of a reply is the
 * reason `tcw` could not be run. Answers the clock, each time `tcw` was started (in
 * `configs` when it was asked which project this is, and else in `runs`, with its folder at
 * the same place in `dirs`), each
 * list of items the mod kept, the commands and tools it registered, and its store.
 * `listed` holds the names of the tools Claude Code has.
 * `setId` goes to another conversation, and `forget` empties the question list, the
 * item in hand and what the mod knows of the conversation, or the one named, as Claude Code does for one it
 * swaps in. `goBackTo` gives the list as it was after that many changes, as going
 * back in a conversation does. `give` puts a value where the mod reads it, as a person who
 * types does, and `listNow` is the question list as the mod last kept it; `cutNow` is the number of the question whose
 * answer it cut last, and `choiceNow` the choice as the mod last kept it. What is
 * put in `broken` fails from then on: "remove" as in a Claude Code that cannot delete,
 * and "write" and "mkdir" where files can still be read. The files whose paths are in
 * `stuck` cannot be written or deleted, and those in `sealed` cannot be read.
 * `slow` holds how many milliseconds each of the next writes takes, and `slowStore` the
 * same for the mod's store. The store refuses as many calls as `locks.left` says, as it
 * does while another session holds its lock. `tool.answer` stands in for Claude Code's
 * own tools. `project.answer` is what `tcw project config` prints, which names no project
 * until a test says so. `counts` says how
 * often the subagents were asked for.
 * `files` holds the files outside the project by path, each with when it was written.
 * `box` is the prompt box, with how often something was put in it. It refuses that for the
 * reason in `refusal`, when there is one; with "no answer" the call fails.
 * `said` holds the lines that it wrote in the chat.
 * `claude` is not installed until a test gives `claude.answer`. `asked` holds each time
 * it was started, with its time limit.
 */
export function machine(
    on: On,
    tcw: (args: string[]) => Reply | string | Promise<Reply | string>,
    root = "/w/app",
    env: Record<string, string> = {}
) {
    const runs: string[][] = []
    const dirs: (string | undefined)[] = []
    const configs: string[][] = []
    const lists: ItemList[] = []
    const registered: Record<string, unknown>[] = []
    const tools: Record<string, unknown>[] = []
    const listed: string[] = []
    const store = new Map<string, unknown>()
    const agents: {
        id: string
        name?: string
        description: string
        status?: string
    }[] = []
    const counts = { agentLists: 0 }
    const project: { answer: Reply | string } = {
        answer: { stdout: "work: {}\n" },
    }
    const broken = new Set<
        "store" | "tools" | "files" | "write" | "remove" | "mkdir"
    >()
    const files = new Map<string, { text: string; mtimeMs: number }>()
    const stuck = new Set<string>()
    const sealed = new Set<string>()
    const slow: number[] = []
    const slowStore: number[] = []
    const locks = { left: 0 }
    const tool: { answer: ToolAnswer } = { answer: () => ({ result: {} }) }
    const made: string[][] = []
    const asked: { args: string[]; timeoutMs: number | undefined }[] = []
    const box = {
        text: "",
        fills: 0,
        refusal: null as string | null,
        /** What happens while a text is on its way there. */
        meanwhile: () => {},
    }
    const claude: { answer: () => Reply | string | Promise<Reply | string> } = {
        answer: () => "ENOENT",
    }
    /** The lines that the mod wrote in the chat. */
    const said: string[] = []
    on("ui.log", (_, e) => {
        if (e.to !== "debug") said.push(e.text)
        return { value: undefined }
    })
    const changes: unknown[] = []
    let cut: string | null = null
    let choosing: Choosing | undefined
    const swapped = new Map<string, unknown>()
    const give = (
        key: "questions" | "typing" | "cut" | "answering" | "choosing",
        value: unknown
    ) => {
        // The shape is the one that `atom` is given in kept.ts, answering.tsx and noticing.ts.
        swapped.set(key, { shape: `${key}-1`, value })
    }
    let id = "s1"
    const clock = mock.clock(on, { now: Date.UTC(2026, 0, 5, 12, 0) })
    mock.env(on, env)
    on("session.info", () => ({
        value: { transcriptPath: "/t.jsonl", platform: "macos" },
    }))
    on("session.root", () => ({ value: root }))
    const shell = { cwd: root }
    on("session.cwd", () => ({ value: shell.cwd }))
    on("fs.exists", (_, e) => ({
        value:
            asWritten(e.path) === "/w/app/.tcw/tcw-config.yaml" ||
            files.has(asWritten(e.path)) ||
            [...files.keys()].some((path) =>
                path.startsWith(`${asWritten(e.path)}/`)
            ),
    }))
    on("fs.read", { path: SAVED }, (_, e) => {
        const file = files.get(asWritten(e.path))
        return broken.has("files") ||
            sealed.has(asWritten(e.path)) ||
            file === undefined
            ? { deny: "ENOENT" }
            : { value: file.text }
    })
    on("fs.write", async (_, e) => {
        if (
            broken.has("files") ||
            broken.has("write") ||
            stuck.has(asWritten(e.path))
        )
            return { deny: "EACCES" }
        const wait = slow.shift()
        if (wait !== undefined) await clock.sleep(wait)
        files.set(asWritten(e.path), { text: e.text, mtimeMs: clock.now() })
        return { value: undefined }
    })
    on("fs.list", (_, e) => {
        if (broken.has("files")) return { deny: "ENOENT" }
        return {
            value: [...files]
                .filter(([path]) => path.startsWith(`${asWritten(e.path)}/`))
                .map(([path, { text, mtimeMs }]) => ({
                    name: path.slice(asWritten(e.path).length + 1),
                    kind: "file" as const,
                    size: text.length,
                    mtimeMs,
                    isLink: false,
                })),
        }
    })
    on("fs.remove", (_, e) => {
        if (broken.has("remove")) return { deny: "not a function" }
        if (stuck.has(asWritten(e.path))) return { deny: "EPERM" }
        files.delete(asWritten(e.path))
        return { value: undefined }
    })
    on("session.start", (_, e) => ({ cwd: e.cwd }))
    on("tool.call", (_, e) => tool.answer(e as never) as never)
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
    on("agent.list", () => {
        counts.agentLists += 1
        return { value: agents as never }
    })
    /** Why the store refuses a call, if it does. */
    const refusal = () => {
        if (broken.has("store")) return { deny: "no disk" }
        if (locks.left === 0) return undefined
        locks.left -= 1
        return { deny: "Lock file is already being held" }
    }
    on("store.get", (_, e) => refusal() ?? { value: store.get(e.key) })
    on("store.keys", () => refusal() ?? { value: [...store.keys()] })
    on("store.delete", (_, e) => {
        const refused = refusal()
        if (refused === undefined) store.delete(e.key)
        return refused ?? { value: undefined }
    })
    on("store.set", async (_, e) => {
        const refused = refusal()
        if (refused !== undefined) return refused
        store.set(e.key, e.value)
        const wait = slowStore.shift()
        if (wait !== undefined) await clock.sleep(wait)
        return { value: undefined }
    })
    on("state.get", { plugin: "tcw", key: EMPTIED }, async (_, e, next) => {
        const read = await next(e)
        return swapped.has(e.key) && read.deny === undefined
            ? { value: { ...read.value, value: swapped.get(e.key) } as never }
            : read
    })
    on("state.set", { plugin: "tcw", key: EMPTIED }, (_, e, next) => {
        swapped.delete(e.key)
        if (e.key === "cut") cut = (e.value as { value: string | null }).value
        if (e.key === "questions") changes.push(e.value)
        if (e.key === "choosing")
            choosing = (e.value as { value: Choosing }).value
        return next(e)
    })
    on("prompt.read", () => ({
        value: { text: box.text, cursor: box.text.length },
    }))
    on("prompt.fill", (_, e, next) => {
        box.fills += 1
        box.meanwhile()
        // Nothing beneath answers it, so the call fails.
        if (box.refusal === "no answer") return next(e)
        if (box.refusal !== null)
            return { isFilled: false, refusal: box.refusal } as never
        box.text = e.mode === "append" ? box.text + e.text : e.text
        return { isFilled: true }
    })
    on("process.run", async (_, e) => {
        const [program, ...args] = e.argv
        if (program === "mkdir") {
            made.push(args)
            if (broken.has("mkdir")) return { deny: "ENOENT" }
            return {
                value: {
                    exitCode: 0,
                    stdout: "",
                    stderr: "",
                    isStdoutTruncated: false,
                    isStderrTruncated: false,
                },
            }
        }
        if (program !== "tcw" && program !== "claude")
            return { deny: `unexpected program ${program}` }
        const isConfig = program === "tcw" && args[0] === "project"
        if (isConfig) configs.push(args)
        else if (program === "tcw") {
            runs.push(args)
            const folder = e.init?.cwd
            dirs.push(folder === undefined ? undefined : asWritten(folder))
        } else asked.push({ args, timeoutMs: e.init?.timeoutMs })
        const reply = await (isConfig
            ? project.answer
            : program === "tcw"
              ? tcw(args)
              : claude.answer())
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
        dirs,
        configs,
        project,
        clock,
        shell,
        lists,
        registered,
        tools,
        listed,
        store,
        slowStore,
        locks,
        tool,
        agents,
        counts,
        broken,
        files,
        stuck,
        sealed,
        slow,
        made,
        asked,
        claude,
        box,
        said,
        setId: (next: string) => {
            id = next
        },
        forget: (...keys: (typeof EMPTIED)[number][]) => {
            for (const key of keys.length > 0 ? keys : KEPT)
                swapped.set(key, undefined)
        },
        give,
        listNow: () =>
            (changes.at(-1) as { value: QuestionList } | undefined)?.value,
        cutNow: () => cut,
        choiceNow: () => choosing,
        goBackTo: (count: number) => {
            swapped.set("questions", changes[count - 1])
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

/**
 * What `tcw taxonomy list --scope up --json` prints in `desktop`, which reads the terms of
 * `shared`, kept in another repository, and has an `invoice` of its own over `shared`'s. The
 * links and the parent still name the inherited one (`tests/test_scope_trees.py`).
 */
export const TERMS = {
    terms: [
        termRecord("desktop", "invoice", "Our invoice", {
            overrides: "shared.taxonomy/invoice",
        }),
        termRecord("desktop", "window", "Window"),
        termRecord("shared", "billing", "Billing", {
            kind: "Feature",
            vocabulary: ["shared.taxonomy/invoice"],
            relatesTo: ["shared.taxonomy/customer/address"],
        }),
        termRecord("shared", "invoice/line", "Invoice line", {
            parent: "shared.taxonomy/invoice",
        }),
    ],
    projects: [
        { id: "desktop", relation: "current" },
        { id: "shared", relation: "parent" },
    ],
}

export function termRecord(
    owner: string,
    path: string,
    name: string | null,
    more: Record<string, unknown> = {}
) {
    return {
        "full-id": `${owner}.taxonomy/${path}`,
        owner,
        parent: null,
        overrides: null,
        name,
        kind: "Vocabulary",
        labels: {},
        vocabulary: [],
        relatesTo: [],
        ...more,
    }
}

export function capabilityRecord(
    owner: string,
    path: string,
    name: string,
    status: string | null
) {
    return {
        "full-id": `${owner}.capabilities/${path}`,
        owner,
        parent: null,
        overrides: null,
        name,
        status,
    }
}

export const CAPABILITIES = {
    capabilities: [
        capabilityRecord(
            "desktop",
            "windows/open-a-window",
            "Open a window",
            "Partial"
        ),
        capabilityRecord(
            "shared",
            "orders/print-orders",
            "Print orders",
            "Supported"
        ),
        capabilityRecord("shared", "windows/close-all", "Close all", "Missing"),
        capabilityRecord("desktop", "orders/sort", "Sort orders", null),
    ],
    projects: TERMS.projects,
}

/**
 * What `tcw work choice settle-audit --json` prints for two items, where the project has an
 * option of its own in the place of TCW's `keep`.
 */
export const CHOICE = {
    schema: 2,
    choice: "settle-audit",
    question: "What should be done about the audit's advice?",
    project: "app",
    items: [
        {
            given: "APP-1",
            "full-id": "app.work/APP-1-orders",
            note: "Discard: done in APP-3",
        },
        {
            given: "APP-2",
            "full-id": "app.work/APP-2-sort-orders",
            note: null,
        },
    ],
    options: [
        {
            id: "keep",
            label: "Leave it as it is",
            description: "Only the date of the audit is noted.",
            instruction:
                "Do not change this item.\nWrite the date in a comment.",
            own: true,
        },
        {
            id: "recommend",
            label: "Do what the audit recommends",
            description: "The changes named in the item's note are made.",
            instruction: "Make the changes that the audit recommends.",
            own: false,
        },
        {
            id: "discard",
            label: "Discard it",
            description: "The item ends without its work being done.",
            instruction: "Discard this item.",
            own: false,
        },
        {
            id: "discuss",
            label: "Talk about it first",
            description: "Nothing is changed yet.",
            instruction: "Do not change this item yet.",
            own: false,
        },
    ],
}
