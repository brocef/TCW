import type { EngineInterface } from "claude-code"

import { whyNoAnswer } from "./programs"
import type { Comment, DocumentFile, ItemCopy, ListedItem } from "./types"

/** Why there is no answer, in one sentence a person can act on. */
type Failure = {
    isAnswered: false
    problem: string
    /** The exit code of a `tcw` that ran and failed. */
    exitCode: number | null
}

/** What `tcw` answered, or why it did not. */
export type Answer<T> = { isAnswered: true; value: T } | Failure

const TIME_LIMIT_SECONDS = 30
const TO_UPDATE = "To update tcw, run: pipx install --force tcw-cli"

const MISSING = `The tcw command is not installed, or Claude Code cannot find it. ${TO_UPDATE}`
const TOO_OLD = `This needs a newer tcw than the one installed. ${TO_UPDATE}`
const SLOW = `tcw did not answer within ${TIME_LIMIT_SECONDS} seconds.`

type Json = Record<string, unknown>

/**
 * Every item of the project, finished ones included. `site` is the address of the
 * Jira site its tickets are on, when it is known.
 */
export async function readList(
    $: EngineInterface,
    site: string | null
): Promise<Answer<ListedItem[]>> {
    const answer = await askTcw($, ["work", "list", "--all", "--json"])
    if (!answer.isAnswered) return answer
    const { items } = answer.value
    if (!Array.isArray(items)) return failed(TOO_OLD)
    return answered(
        recordsOf(items).map((record) => {
            const item = listedItem(record)
            return {
                ...item,
                address: addressOf(item.key, site, textOf(record.path)),
            }
        })
    )
}

function addressOf(
    key: string | null,
    site: string | null,
    path: string
): string | null {
    if (key !== null) return site === null ? null : `${site}/browse/${key}`
    if (path === "") return null
    // `C:\a` becomes `file:///C:/a`.
    const folder = path.replace(/\\/g, "/").replace(/^(?!\/)/, "/")
    return `file://${encodeURI(folder)}`
}

/** The project's ID, and the address of its Jira site. Null where `tcw` gives none. */
export type Project = { id: string | null; site: string | null }

let project: Promise<Answer<Project>> | null = null
let lastAnswer: Answer<Project> | null = null

/** What `readProject` answered the last time, without asking; null before that. */
export function lastProject(): Answer<Project> | null {
    return lastAnswer
}

/**
 * Which project this is. One run of `tcw` serves all who ask, since neither changes
 * during a session. After one that failed, the next who asks tries again.
 */
export async function readProject(
    $: EngineInterface
): Promise<Answer<Project>> {
    project ??= askProject($).then((answer) => {
        if (!answer.isAnswered) project = null
        lastAnswer = answer
        return answer
    })
    return project
}

async function askProject($: EngineInterface): Promise<Answer<Project>> {
    const done = await runTcw($, ["project", "config"])
    if (!done.isAnswered) return done
    // The two lines needed of the YAML that `tcw` prints. The ID stands at the margin.
    const id = /^id: *["']?([^\s"']+)/m.exec(done.value)?.[1]
    const site = /^ +site: *["']?(https?:\/\/[^\s"']+)/m.exec(done.value)?.[1]
    return answered({ id: id ?? null, site: site?.replace(/\/+$/, "") ?? null })
}

/** One item with its request, its comments and the documents it has. */
export async function readItem(
    $: EngineInterface,
    name: string
): Promise<Answer<Omit<ItemCopy, "readAt">>> {
    // `--` keeps a name that starts with a dash from being taken for an option.
    const answer = await askTcw($, ["work", "show", "--json", "--", name])
    if (!answer.isAnswered) return answer
    const { item, request, comments, documents } = answer.value
    if (!isRecord(item) || !Array.isArray(documents)) return failed(TOO_OLD)
    return answered({
        ...listedItem(item),
        parent: textOrNull(item.parent),
        children: textsOf(item.children),
        request: textOrNull(request),
        comments: recordsOf(comments).map(commentOf),
        documents: recordsOf(documents).map(documentFile),
    })
}

/** The documents an item has. Unlike `readItem`, this works without Jira. */
export async function readDocuments(
    $: EngineInterface,
    name: string
): Promise<Answer<DocumentFile[]>> {
    const answer = await askTcw($, [
        "work",
        "path",
        "--list",
        "--json",
        "--",
        name,
    ])
    if (!answer.isAnswered) return answer
    const { documents } = answer.value
    if (!Array.isArray(documents)) return failed(TOO_OLD)
    return answered(recordsOf(documents).map(documentFile))
}

/** A document's place in the item, in words: "review round 2, accepted". */
function documentFile(entry: Json): DocumentFile {
    const path = textOf(entry.path)
    const file = path.slice(
        Math.max(path.lastIndexOf("/"), path.lastIndexOf("\\")) + 1
    )
    const stage = textOf(entry.stage)
    const verdict = textOrNull(entry.verdict)
    const labels: Record<string, string> = {
        document: stage,
        round: `${stage} round ${String(entry.number)}`,
        handoff: `${stage} ${file}`,
    }
    const label = labels[textOf(entry.kind)] ?? file
    return { path, label: verdict === null ? label : `${label}, ${verdict}` }
}

function commentOf(entry: Json): Comment {
    const author = textOrNull(entry.author)
    // Jira's own ID of an account tells a reader nothing.
    const isAccountId =
        author !== null && /^(?:\w+:[\w-]+|[0-9a-f]{24})$/.test(author)
    return {
        at: textOf(entry.at),
        author:
            textOrNull(entry["author-name"]) ?? (isAccountId ? null : author),
        text: textOf(entry.text),
    }
}

function listedItem(record: Json): ListedItem {
    return {
        id: textOf(record["full-id"]),
        key: textOrNull(record.key),
        title: textOf(record.title),
        stage: textOf(record.stage),
        address: null,
        priority: textOrNull(record.priority),
        tags: textsOf(record.tags),
        blockedBy: textsOf(record["blocked-by"]),
    }
}

/** Runs `tcw` and reads the JSON object it prints. */
async function askTcw(
    $: EngineInterface,
    args: string[]
): Promise<Answer<Json>> {
    const done = await runTcw($, args)
    if (!done.isAnswered) return done
    const value = parsed(done.value)
    return value === null ? failed(TOO_OLD) : answered(value)
}

/**
 * Runs `tcw` with these arguments, without a shell. A failure of any kind becomes a
 * sentence, never an error.
 */
async function runTcw(
    $: EngineInterface,
    args: string[]
): Promise<Answer<string>> {
    let done
    try {
        done = await $.process.run(["tcw", ...args], {
            cwd: await $.session.root(),
            timeoutMs: TIME_LIMIT_SECONDS * 1000,
        })
    } catch (error) {
        const why = whyNoAnswer(error)
        if (why.kind === "slow") return failed(SLOW)
        return failed(
            why.kind === "missing"
                ? MISSING
                : `tcw could not be started: ${why.reason}`
        )
    }
    if (done.exitCode !== 0) {
        return failed(
            done.stderr.trim() ||
                `tcw failed, with exit code ${done.exitCode}.`,
            done.exitCode
        )
    }
    if (done.isStdoutTruncated)
        return failed("tcw printed more than Claude Code can read at once.")
    return answered(done.stdout)
}

function parsed(text: string): Json | null {
    try {
        const value: unknown = JSON.parse(text)
        return isRecord(value) ? value : null
    } catch {
        return null
    }
}

function answered<T>(value: T): Answer<T> {
    return { isAnswered: true, value }
}

function failed(problem: string, exitCode: number | null = null): Failure {
    return { isAnswered: false, problem, exitCode }
}

function textOf(value: unknown): string {
    return typeof value === "string" ? value : ""
}

function textOrNull(value: unknown): string | null {
    return typeof value === "string" ? value : null
}

function isRecord(value: unknown): value is Json {
    return typeof value === "object" && value !== null && !Array.isArray(value)
}

function recordsOf(value: unknown): Json[] {
    return Array.isArray(value) ? value.filter(isRecord) : []
}

function textsOf(value: unknown): string[] {
    return Array.isArray(value)
        ? value.filter((one) => typeof one === "string")
        : []
}
