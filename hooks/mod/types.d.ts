export type ListedItem = {
    id: string
    key: string | null
    title: string
    stage: string
    /** Where a link to it leads: its ticket, or its folder in this checkout. */
    address: string | null
}

export type ItemList = {
    items: ListedItem[]
    readAt: number | null
    problem: string | null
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
    | { kind: "item"; id: string }
    | { kind: "document"; id: string; path: string; label: string }

export type Pane = {
    /** Where the person has been, the place on screen last. */
    trail: Place[]
    /** Whether it is beside the chat, where the person sees both. */
    isBeside: boolean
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

/** A question an agent asked the person. One closed long ago has only its number and state. */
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
}

export type QuestionList = {
    /** The highest number given inside each group. That of the top is under "". */
    counts: Record<string, number>
    /** The title of each group, by its number. */
    titles: Record<string, string>
    questions: Question[]
}

declare module "claude-code" {
    interface PluginState {
        tcw: {
            items: Shaped<ItemList>
            pane: Shaped<Pane>
            /** Full identifiers, the one mentioned last at the end. */
            mentioned: Shaped<string[]>
            questions: Shaped<QuestionList>
        }
    }
}
