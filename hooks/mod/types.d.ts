export type ListedItem = {
    id: string
    key: string | null
    title: string
    stage: string
    /** Where a link to it leads: its ticket, or its folder in this checkout. */
    address: string | null
    priority: string | null
    tags: string[]
    /** The full identifiers of the items it waits for, finished ones included. */
    blockedBy: string[]
}

export type ItemList = {
    items: ListedItem[]
    readAt: number | null
    problem: string | null
}

/** A term, as `tcw taxonomy list` gives it. */
export type ListedTerm = {
    id: string
    name: string
    /** "Vocabulary" or "Feature". */
    kind: string
    /** The ID of the project it belongs to. */
    owner: string
    parent: string | null
    /** The full identifiers of the terms it links to. */
    links: string[]
}

/** A capability, as `tcw capabilities list` gives it. */
export type ListedCapability = {
    id: string
    name: string
    owner: string
    /** Null when `tcw` cannot tell, since a parent project is missing. */
    status: string | null
}

/** The project's terms or its capabilities, inherited ones included. */
export type RecordList<T> = {
    rows: T[]
    /** The active project's ID; null when `tcw` did not say it. */
    project: string | null
    readAt: number | null
    problem: string | null
}

/** A term as it was last read. */
export type TermCopy = ListedTerm & {
    labels: [string, string][]
    description: string
    readAt: number
}

/** A capability as it was last read. */
export type CapabilityCopy = ListedCapability & {
    /** Its fields but the status, each with its values. */
    fields: [string, string[]][]
    text: string
    readAt: number
}

export type RecordCopies = {
    terms: TermCopy[]
    capabilities: CapabilityCopy[]
}

export type Comment = { at: string; author: string | null; text: string }

export type DocumentFile = { path: string; label: string }

/** An item as it was last read. */
export type ItemCopy = {
    id: string
    key: string | null
    title: string
    stage: string
    priority: string | null
    tags: string[]
    parent: string | null
    children: string[]
    blockedBy: string[]
    request: string | null
    comments: Comment[]
    documents: DocumentFile[]
    /** Null when only its documents could be listed. */
    readAt: number | null
}

/** Something the pane can show. */
export type Place =
    | { kind: "picker" }
    | { kind: "questions" }
    /** The choice that Claude asked last about several items. */
    | { kind: "choice" }
    /** What the session works on. Its ID is that of the item in hand. */
    | { kind: "progress"; id: string | null }
    | { kind: "item"; id: string }
    | { kind: "document"; id: string; path: string; label: string }
    | ListPlace
    | RecordPlace

/** A term or a capability, by its full identifier. A place's `id` is a work item's. */
export type RecordPlace = { kind: "term" | "capability"; ref: string }

/** A list of the project's records. */
export type ListPlace = {
    kind: "list"
    of: "work" | "taxonomy" | "capabilities"
    /** What the person typed to narrow it. */
    find: string
    /**
     * The text its field was last given, and a number that is another one each time it is
     * given one: at first the time at which the list was opened.
     */
    field: { text: string; number: number }
    /** The full identifier of the entry that was opened from it last. */
    opened: string | null
}

export type Pane = {
    /** Where the person has been, the place on screen last. */
    trail: Place[]
    /** Whether it was opened and not closed since. */
    isOpen: boolean
    /** Which part of a long text is shown, from 0. */
    part: number
    isReading: boolean
    /** Why the item on screen could not be read just now. */
    problem: string | null
    copies: ItemCopy[]
    document: { path: string; text: string; problem: string | null } | null
}

/** How a question stands. Open and assumed ones wait for the person. */
export type QuestionState = "open" | "assumed" | "answered" | "withdrawn"

/** What the person wrote for a question in the view, or only the mark that it was sent or removed. */
export type Answer = {
    /** When it was last written, changed, removed or sent. */
    at: number
    /** Not sent yet. Left out once it was sent or removed. */
    text?: string
    /** When a message last answered the question. Only while the question waits. */
    sentAt?: number
    /** What was in the field, when that message did not have it. Only while the question waits. */
    missed?: string
}

/**
 * A question an agent asked the person. One closed long ago has only its number and state,
 * and the mark of an answer.
 */
export type Question = {
    /** Its place in nested groups, such as 3.1.2. It never changes. */
    number: string
    state: QuestionState
    text?: string
    /** What the person needs to know to answer, in Markdown. */
    background?: string
    /** The work item it is about, as the agent named it. */
    item?: string
    /** What the agent goes ahead on without an answer. */
    assumption?: string
    /** The agent that asked, when it was not the main one. */
    askedBy?: string
    /** Its place in the order of closing. */
    closed?: number
    /** No agent is shown it. */
    answer?: Answer
}

export type QuestionList = {
    /** The highest number given inside each group. That of the top is under "". */
    counts: Record<string, number>
    /** The title of each group, by its number. */
    titles: Record<string, string>
    questions: Question[]
    /** When it last changed, in milliseconds since 1970. */
    changed?: number
    /** The IDs of the sessions whose questions were brought into this one. */
    brought?: string[]
    /** The numbers of those that the agent has not been told of yet. */
    untold?: string[]
}

/** A session's question file. */
export type SavedQuestions = {
    /** Another number is a form this version of TCW does not know. */
    shape: 1
    /** The session's ID, which is the file's name too. */
    session: string
    /** The project folder the session is in. */
    root: string
    /** When it was written. Of the sessions that ended, the last one has the latest. */
    savedAt: number
    isEnded: boolean
    /**
     * Which running copy of the mod opened the session or wrote its list last: two
     * terminals may have one session open.
     */
    writer: string
    /** The ID of the session its questions were brought back into, if they were. */
    takenBy?: string
    list: QuestionList
}

/** What a person types for a question, until it is put in the list. */
export type Typed = { number: string; text: string }

/** What the view of the questions keeps while it is open, and what it put in the prompt. */
export type Answering = {
    /** The number of the question whose field has the keyboard; null for the top line. */
    chosen: string | null
    /** The numbers of the questions, in the order that they keep while a person answers. */
    rows: string[]
    /** How often each field was left with Enter, by its question's number. */
    visits: Record<string, number>
    /** The lines that were put in the prompt last. */
    put: string
    /** Whether they went in, and no message was sent since. */
    isPut: boolean
    /** What became of them. */
    said: "in" | "refused" | "unknown" | null
}

/** An option of a choice. */
export type ChoiceOption = {
    id: string
    label: string
    description: string
    /** What an agent is told to do when it is picked. */
    instruction: string
    /** Whether the project defined it. */
    own: boolean
}

/** An item a choice is about: its name as the agent gave it, and its full identifier. */
export type AskedItem = { given: string; id: string; note: string | null }

/** A choice as `tcw work choice --json` prints it. */
export type AskedChoice = {
    /** Its name, such as "settle-audit". */
    choice: string
    question: string
    items: AskedItem[]
    options: ChoiceOption[]
}

/** The choice that a person answers in the view, and where they are in it. */
export type Choosing = {
    shown: AskedChoice | null
    /** The one asked after it, until the person opens it. */
    next: AskedChoice | "unreadable" | null
    /** The ID of the option picked for each item of `shown`, in its order. */
    answers: (string | null)[]
    /** The item on screen, from 0; the number of items for the final page. */
    at: number
    /** Which rows of a list that is too long; null for those that hold the answer. */
    page: number | null
    isExplained: boolean
    /** Goes up with each new list or field, since Claude Code remembers one by its key. */
    visits: number
    /** The lines that were put in the prompt last, and when. */
    put: string
    putAt: number | null
    said: "in" | "refused" | "unknown" | null
    /** Whether an answer was changed or taken away since they were put there. */
    isChanged: boolean
}

/** What the mod knows of the conversation on screen. */
export type Conversation = {
    /** Its session's ID, once its file was looked for. */
    id: string | null
    writer: string
    /** Whether its file has a form that this version of TCW does not know. */
    isForeign: boolean
    /** What the last session in this folder left. */
    left: {
        session: string
        /** How many of its questions wait. */
        count: number
        /** How many of its answers were not sent. */
        answers?: number
    } | null
    /** Whether the person is told of that above the prompt. */
    isLeftShown: boolean
}

/** The item the session works on. */
export type Hand = {
    /** Its full identifier; null before there is one. */
    id: string | null
    /** What was last known of it, for when the list of items does not hold it. */
    known: { key: string | null; stage: string | null; isBlocked: boolean }
    /**
     * The stage that the last move printed, and those the item had before. It counts while
     * the list still gives one of these, since Jira's search can be late, but not in a
     * list read after `until`; null is no limit.
     */
    printed: { stage: string; before: string[]; until: number | null } | null
    /** When the last move did not happen, and what the command said. */
    refused: { at: number; said: string } | null
}

/** What the mod saw of a subagent; null where it did not see it. */
export type AgentSeen = {
    startedAt: number | null
    /** The item it last loaded a stage of or moved, as the command named it. */
    item: string | null
    /** The stage it last loaded. */
    stage: string | null
}

export type AgentsSeen = Record<string, AgentSeen>

/** A subagent that has not ended, as the view shows it. */
export type AgentRow = AgentSeen & {
    id: string
    name: string
    state: "running" | "waiting" | "idle"
}

/**
 * What a session says of itself to the person's others, in the store that they share. A
 * session whose questions list is off has no number of questions.
 */
export type Entry = {
    /** The project's ID. */
    project: string
    /** The folder the session is in. */
    folder: string
    /** The full identifier of the item in hand; null when there is none. */
    item: string | null
    stage: string | null
    isBlocked: boolean
    openQuestions?: number
    /** When it was written. */
    at: number
    /** When a view first found the session gone. Only a view adds it. */
    goneAt?: number
}

/** Another session, as the view shows it. */
export type OtherRow = {
    /** The session's ID. */
    id: string
    entry: Entry
    /** "gone" when Claude Code does not list it; null when nothing says how it is. */
    state: "waiting" | "idle" | "busy" | "gone" | null
    /** What it waits for, in Claude Code's words. */
    waitingFor: string | null
}

/** What the view last read, and when. */
export type Watched = {
    agents: AgentRow[]
    /** The other sessions of all projects. */
    others: OtherRow[]
    /** Whether the person asked for those of all projects. */
    isAll: boolean
    /** This project's ID. */
    project: string | null
    /** Why the project is not known, how the sessions are, or what the store holds. */
    problems: {
        project: string | null
        sessions: string | null
        store: string | null
    }
    readAt: number | null
}

declare module "claude-code" {
    interface PluginState {
        tcw: {
            items: Shaped<ItemList>
            pane: Shaped<Pane>
            terms: Shaped<RecordList<ListedTerm>>
            capabilities: Shaped<RecordList<ListedCapability>>
            records: Shaped<RecordCopies>
            keyboard: Shaped<"field" | "entry" | "other">
            /** Full identifiers, the one mentioned last at the end. */
            mentioned: Shaped<string[]>
            questions: Shaped<QuestionList>
            typing: Shaped<Typed | null>
            /** The number of the question whose answer was cut last. */
            cut: Shaped<string | null>
            answering: Shaped<Answering>
            choosing: Shaped<Choosing>
            conversation: Shaped<Conversation>
            hand: Shaped<Hand>
            agents: Shaped<AgentsSeen>
            watched: Shaped<Watched>
        }
    }
}
