import type { EngineInterface } from "claude-code"

import { whyNoAnswer } from "./programs"
import type {
    AskedChoice,
    CapabilityCopy,
    Comment,
    DocumentFile,
    ItemCopy,
    ListedCapability,
    ListedItem,
    ListedTerm,
    RecordList,
    TermCopy,
} from "./types"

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
/** How `tcw` ends when a project that this one inherits from is not on this machine. */
const PARENT_MISSING = 7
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

type Records<T> = Omit<RecordList<T>, "readAt">

/** Every term of the project, inherited ones included. */
export async function readTerms(
    $: EngineInterface
): Promise<Answer<Records<ListedTerm>>> {
    const answer = await askRecords($, "taxonomy")
    if (!answer.isAnswered) return answer
    const { rows, project, problem } = answer.value
    return answered({ rows: rows.map(listedTerm), project, problem })
}

/** Every capability of the project, inherited ones included. */
export async function readCapabilities(
    $: EngineInterface
): Promise<Answer<Records<ListedCapability>>> {
    const answer = await askRecords($, "capabilities")
    if (!answer.isAnswered) return answer
    const { rows, project, problem } = answer.value
    return answered({ rows: rows.map(listedCapability), project, problem })
}

/**
 * Lists what a project holds and inherits. When a parent is missing, that fails, and the
 * project's own records are listed beside what `tcw` said.
 */
async function askRecords(
    $: EngineInterface,
    axis: "taxonomy" | "capabilities"
): Promise<Answer<Records<Json>>> {
    const all = await askTcw($, [axis, "list", "--scope", "up", "--json"])
    const isParentMissing = !all.isAnswered && all.exitCode === PARENT_MISSING
    const answer = isParentMissing
        ? await askTcw($, [axis, "list", "--json"])
        : all
    if (!answer.isAnswered) return answer
    const rows = answer.value[axis === "taxonomy" ? "terms" : axis]
    if (!Array.isArray(rows)) return failed(TOO_OLD)
    const current = recordsOf(answer.value.projects).find(
        ({ relation }) => relation === "current"
    )
    return answered({
        rows: recordsOf(rows),
        project: textOrNull(current?.id),
        problem: all.isAnswered ? null : all.problem,
    })
}

/** One term with its labels and its description. */
export async function readTerm(
    $: EngineInterface,
    id: string
): Promise<Answer<Omit<TermCopy, "readAt">>> {
    const answer = await askTcw($, ["taxonomy", "show", "--json", "--", id])
    if (!answer.isAnswered) return answer
    const { term } = answer.value
    if (!isRecord(term)) return failed(TOO_OLD)
    return answered({
        ...listedTerm(term),
        labels: Object.entries(isRecord(term.labels) ? term.labels : {}).map(
            ([key, value]): [string, string] => [key, String(value)]
        ),
        description: textOf(term.description),
    })
}

/** One capability with its fields and its text. */
export async function readCapability(
    $: EngineInterface,
    id: string
): Promise<Answer<Omit<CapabilityCopy, "readAt">>> {
    const answer = await askTcw($, ["capabilities", "show", "--json", "--", id])
    if (!answer.isAnswered) return answer
    const { capability } = answer.value
    if (!isRecord(capability)) return failed(TOO_OLD)
    const { fields, body } = capability
    return answered({
        ...listedCapability(capability),
        fields: Object.entries(isRecord(fields) ? fields : {})
            .filter(([key]) => key !== "Status")
            .map(([key, value]): [string, string[]] => [
                key,
                (Array.isArray(value) ? value : [value])
                    .filter((one) => one !== null)
                    .map(String),
            ]),
        text: textOf(body),
    })
}

/**
 * A choice, by the arguments with which an agent asked it, in the folder in which it did.
 * `--json` stands at the end, since `tcw` on Python 3.11 refuses it before the items.
 */
export async function readChoice(
    $: EngineInterface,
    args: string[],
    folder: string
): Promise<Answer<AskedChoice>> {
    const answer = await askTcw($, [...args, "--json"], folder)
    if (!answer.isAnswered) return answer
    const { choice, question, items, options } = answer.value
    if (!Array.isArray(items) || !Array.isArray(options)) return failed(TOO_OLD)
    return answered({
        choice: textOf(choice),
        question: textOf(question),
        items: recordsOf(items).map((item) => ({
            given: textOf(item.given),
            id: textOf(item["full-id"]),
            note: textOrNull(item.note),
        })),
        options: recordsOf(options).map((option) => ({
            id: textOf(option.id),
            label: textOf(option.label),
            description: textOf(option.description),
            instruction: textOf(option.instruction),
            own: option.own === true,
        })),
    })
}

function listedTerm(record: Json): ListedTerm {
    return {
        ...namedRecord(record),
        kind: textOf(record.kind),
        parent: textOrNull(record.parent),
        links: [...textsOf(record.vocabulary), ...textsOf(record.relatesTo)],
    }
}

function listedCapability(record: Json): ListedCapability {
    return { ...namedRecord(record), status: textOrNull(record.status) }
}

/** What a term and a capability both have. One without a name goes by its path's end. */
function namedRecord(record: Json): {
    id: string
    name: string
    owner: string
} {
    const id = textOf(record["full-id"])
    return {
        id,
        name: textOf(record.name) || id.slice(id.lastIndexOf("/") + 1),
        owner: textOf(record.owner),
    }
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
    args: string[],
    folder?: string
): Promise<Answer<Json>> {
    const done = await runTcw($, args, folder)
    if (!done.isAnswered) return done
    const value = parsed(done.value)
    return value === null ? failed(TOO_OLD) : answered(value)
}

/**
 * Runs `tcw` with these arguments, without a shell, in this folder or else the session's own.
 * A failure of any kind becomes a sentence, never an error.
 */
async function runTcw(
    $: EngineInterface,
    args: string[],
    folder?: string
): Promise<Answer<string>> {
    let done
    try {
        done = await $.process.run(["tcw", ...args], {
            cwd: folder ?? (await $.session.root()),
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
