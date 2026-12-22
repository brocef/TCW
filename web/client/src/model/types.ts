export type Axis = "work" | "taxonomy" | "capabilities"

export type JsonRecord = Record<string, unknown>

/** What a part of an answer holds when the backend could not give it: the
 * exception's message. Only the part fails; the rest of the answer stands. */
export interface TUnavailable {
    unavailable: string
}

/** One row of the stage table, for an enabled stage, in table order. The
 * client holds no stage names: every stage it shows comes from these rows. */
export interface TStageRow {
    name: string
    kind: "flow" | "terminal" | "side"
    artifact: "document" | "rounds" | "none"
    verdict: boolean
    onReject: string | null
    /** Kept by the backend rather than in the item folder. */
    external: boolean
    completion: boolean
    discard: boolean
}

export interface TProject {
    id: string
    /** Who owns an item's request, comments, stage and properties: the files
     * on disk ("local"), or the backend, when they are read-only here. */
    recordOwner: "local" | "backend"
    stages: TStageRow[]
    inboxStage: string
    startStage: string
    inboxItems: boolean
    /** The registered tags, or why they cannot be read: a parent that is not
     * on this machine, or one that passes them with a problem (TCW-109). */
    tags: string[] | TUnavailable
    scales: { priority: string[]; size: string[] }
    capabilityScales: {
        status: string[]
        priority: string[]
        lifecycle: string[]
    }
    /** Which of priority, effort and complexity a new item may set. */
    createFields: string[] | TUnavailable
    user: string | null
    people: Record<string, string>
    axes: Record<Axis, boolean>
    /** The IDs each scope covers, in scope order, those not on this machine
     * included (TCW-113 Design 6.2). */
    scopes: Record<TScope, string[]>
}

/** Which projects a list or a page covers (TCW-113 Design 1). */
export type TScope = "own" | "up" | "down" | "all"

/** One project a scoped answer covers: how it is related to the served
 * project and, when it could not be read, why (TCW-113 Design 1.8). */
export interface TScopeProject {
    id: string
    relation: "ancestor" | "current" | "descendant"
    unavailable?: string
}

/** One project's status of a capability path, under `down` or `all`
 * (TCW-113 Design 4.6). */
export interface TScopeStatus {
    project: string
    status: string | null
    inherited: boolean
    /** The object the project's view at the path comes from: its own
     * when its owner is `project`, whether or not that object sets a
     * Status. */
    "full-id": string
}

/** An item record: what `tcw work list --json` and `show --json` carry. */
export interface WorkItem {
    /** `<project>.work/<folder>` (TCW-110 Design 4.3). */
    "full-id": string
    owner: string
    /** The name only the backend uses for the item: in Jira, the ticket's
     * key. `null` when the backend has none. */
    key: string | null
    title: string
    stage: string | null
    created: string
    priority: string | null
    effort: string | null
    complexity: string | null
    tags: string[]
    assignee: string | null
    parent: string | null
    "blocked-by": string[]
    blocks: string[]
    children: string[]
    path: string
    /** Linked tickets that have no item. */
    untracked: string[]
    /** A board row the backend could not read: only its folder is known. */
    unread?: boolean
}

/** A board row when the backend cannot answer: the folder alone. */
export interface TFallbackRow {
    "full-id": string
    owner: string
    key: string | null
    path: string
}

export interface TBoard {
    items: Array<WorkItem | TFallbackRow>
    people: Record<string, string>
    fallback: boolean
    unavailable?: string
    /** Under a scope other than `own` (TCW-113 Design 6.2). */
    projects?: TScopeProject[]
}

export interface TComment {
    at: string
    author: string
    text: string
}

export interface TFileRef {
    path: string
    revision: string | null
}

export interface TDocumentRef extends TFileRef {
    present: boolean
}

export interface TRoundRef extends TFileRef {
    number: number
    verdict?: string
}

/** One stage's files, or the declaration file (`stage` null). */
export interface TStageFiles {
    stage: string | null
    artifact: "document" | "rounds" | "declaration"
    verdict?: boolean
    document?: TDocumentRef
    rounds?: TRoundRef[]
    handoffs?: TFileRef[]
}

export interface TVerdict {
    stage: string
    verdict: string
}

export interface TFinding {
    severity: string
    where: string
    message: string
}

export interface WorkDetail {
    folder: string
    item: WorkItem | TUnavailable
    /** Present only when the backend keeps the request. */
    requestText?: string | null | TUnavailable
    comments: TComment[] | TUnavailable
    commentsLimited: boolean
    people: Record<string, string>
    link: { label: string; url: string } | null
    files: TStageFiles[]
    verdicts: TVerdict[]
    /** Items skipped as unreadable while computing blocks and children. */
    warnings: string[]
}

export interface TFileContent {
    content: string
    revision: string
}

export interface TDeclarationLists {
    new: string[]
    changed: string[]
    removed: string[]
}

export interface TDeclaration {
    revision: string | null
    present: boolean
    /** The parser's message, when the file cannot be read as lists. */
    problem: string | null
    content?: string
    capabilities?: TDeclarationLists
    taxonomy?: TDeclarationLists
}

export interface TTicket {
    key: string
    summary: string | null
    status: string | null
    created: string | null
    reporter: string | null
    url: string
    description: string | null
}

/** What a taxonomy or capability record says of the object it overrides
 * (TCW-112 Design 3.3, 3.4): the full identifier of the next object in its
 * chain, or null; or, read from its own declaration alone, `partial`. */
interface TOverrides {
    overrides?: string | null
    partial?: boolean
}

export interface TaxonomyItem extends JsonRecord, TOverrides {
    /** `<project>.taxonomy/<slug>` (TCW-110 Design 4.5). */
    "full-id": string
    owner: string
    name?: string
    kind?: string
    parent?: string | null
    relates_to?: string[]
    vocabulary?: string[]
    description?: string
    modified?: string
    /** The objects of the row's group that override this one, under `down`
     * or `all` (TCW-113 Design 4.7). */
    "overridden-by"?: string[]
    /** The term's labels as the project sees them (TCW-179 spec D5.1). */
    labels?: Record<string, string>
    /** Each project's labels for a row whose group holds a descendant's
     * object, under `down` or `all` (TCW-179 spec D5.3). */
    "labels-by-project"?: TLabelsByProject[]
}

export interface TLabelsByProject {
    project: string
    "full-id": string
    labels: Record<string, string>
}

export interface CapabilityItem extends JsonRecord, TOverrides {
    /** `<project>.capabilities/<path>` (TCW-110 Design 4.5). */
    "full-id": string
    owner: string
    name?: string
    status?: string
    /** The project whose declaration sets the status: another than the owner
     * when it is inherited (TCW-128). */
    statusFrom?: string | null
    /** The full identifier of the capability this one belongs under. */
    parent?: string | null
    fields?: Record<string, string | string[]>
    body?: string
    modified?: string
    /** Each covered project's status, under `down` or `all` (TCW-113
     * Design 4.6). */
    statuses?: TScopeStatus[]
    "overridden-by"?: string[]
}

/** `GET /api/taxonomy` and `GET /api/capabilities` (TCW-113 Design 6.2). */
export interface TaxonomyList {
    terms: TaxonomyItem[]
    projects?: TScopeProject[]
}

export interface CapabilityList {
    capabilities: CapabilityItem[]
    projects?: TScopeProject[]
}

export type AxisItem = WorkItem | TaxonomyItem | CapabilityItem

export interface TaxonomyDetail {
    term: TaxonomyItem
    coreRevision: string
    /** Why the entry's inherited content could not be read, when its record
     * is `partial` (TCW-247). */
    unavailable?: string
    /** Under a scope other than `own` (TCW-113 Design 6.2). */
    projects?: TScopeProject[]
}

export interface CapabilityDetail {
    capability: CapabilityItem
    coreRevision: string
    /** As `TaxonomyDetail.unavailable`. */
    unavailable?: string
    /** The owner's own declared description, trimmed, or null when it
     * declares none: what the editor edits, never the combined `body`
     * (TCW-112 Design 4.5). */
    declaredDescription?: string | null
    /** Under a scope other than `own` (TCW-113 Design 6.2). */
    projects?: TScopeProject[]
}

export interface ApiResult<T = JsonRecord> {
    ok: boolean
    status: number
    data: T | null
    error: string
    code?: string
}

export interface TreeNode<T> {
    name: string
    path: string
    item: T | null
    children: Array<TreeNode<T>>
}
