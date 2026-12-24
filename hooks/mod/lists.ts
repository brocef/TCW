import { STAGES } from "./commands"
import { folderOf, isFinished, pathOf } from "./items"
import { clean } from "./texts"
import type {
    ItemList,
    ListedCapability,
    ListedItem,
    ListedTerm,
    Place,
    RecordList,
} from "./types"

/** The lists that `/tcw-browse` opens, by the word it takes for each. */
export const LIST_NAMES = ["work", "taxonomy", "capabilities"] as const

/** How many entries of a list are drawn. A search finds the others. */
export const ENTRIES_DRAWN = 100

/** The priorities, the most urgent first. An item without one comes after them. */
const PRIORITIES = ["highest", "high", "medium", "low", "lowest"]

/** What stands for the status of a capability that `tcw` cannot tell. */
const NO_STATUS = "no status"

/** Something in a list that a person can open. */
export type ListEntry = {
    /** Its full identifier. */
    id: string
    /** The line with its name, and the one that says more. Neither is cut. */
    lines: string[]
    /** The entries it is nested under, by their identifiers. */
    above: string[]
    /** How many of those are in the list with it. */
    depth: number
    place: Place
}

export type Group = {
    title: string
    /** How many of its entries the search leaves, also of those that are not drawn. */
    count: number
    entries: ListEntry[]
}

/** What a list shows for what was typed. */
export type Listing = {
    groups: Group[]
    /** How many entries the search leaves, and how many the list has. */
    matching: number
    total: number
    /** How many of those that match are not drawn. */
    notDrawn: number
    /** How many finished items are left out because nothing was typed. */
    finished: number
}

/** The items with the most urgent first, and those of one priority in the order they had. */
export function byPriority(items: ListedItem[]): ListedItem[] {
    return [...items].sort(
        (one, other) =>
            placeIn(PRIORITIES, one.priority) -
            placeIn(PRIORITIES, other.priority)
    )
}

/** The project's items under their stages, the most urgent first. */
export function workListing(list: ItemList, find: string): Listing {
    const words = wordsOf(find)
    const items =
        words.length > 0
            ? list.items
            : list.items.filter((item) => !isFinished(item))
    const byId = new Map(list.items.map((item) => [item.id, item]))
    const groups = groupsOf(byPriority(items), ({ stage }) => stage)
        .sort(([one], [other]) => placeIn(STAGES, one) - placeIn(STAGES, other))
        .map(([title, items]) => ({
            title,
            entries: items.map((item) => itemEntry(byId, item)),
        }))
    return {
        ...narrowed(groups, words),
        total: list.items.length,
        finished: list.items.length - items.length,
    }
}

type ById = Map<string, ListedItem>

function itemEntry(byId: ById, item: ListedItem): Found {
    const { id, key, title, priority, tags, blockedBy } = item
    const blockers = blockedBy.flatMap((blocker) =>
        nameOfBlocker(byId, blocker)
    )
    const more = [
        priority ?? "",
        tags.join(", "),
        blockers.length > 0 ? `blocked by ${blockers.join(", ")}` : "",
    ].filter((one) => one !== "")
    return {
        id,
        lines: linesOf(
            key === null ? title : `${key}  ${title}`,
            more.join(" · ")
        ),
        above: [],
        place: { kind: "item", id },
    }
}

/** A blocker's key or folder; nothing for a finished one. One not listed may still block. */
function nameOfBlocker(byId: ById, id: string): string[] {
    const blocker = byId.get(id)
    if (blocker === undefined) return [folderOf(id)]
    return isFinished(blocker) ? [] : [blocker.key ?? folderOf(blocker.id)]
}

/** The titles of the two kinds of term, in the order in which they are listed. */
const KINDS = new Map([
    ["Vocabulary", "Vocabulary"],
    ["Feature", "Features"],
])

/**
 * The project's terms under their kinds, each followed by those nested under it.
 *
 * Where the project overrides an inherited term, `tcw` lists only the project's own, and the
 * parents and links of other terms still name the inherited one. Both have the same path, so
 * terms are found by that, and never by their full identifiers.
 */
export function termListing(
    list: RecordList<ListedTerm>,
    find: string
): Listing {
    const byPath = pathsOf(list)
    const parentOf = (term: ListedTerm) => {
        const parent =
            term.parent === null ? undefined : byPath.get(pathOf(term.parent))
        return parent?.kind === term.kind ? parent : undefined
    }
    const children = new Map<ListedTerm, ListedTerm[]>()
    for (const term of list.rows) {
        const parent = parentOf(term)
        if (parent !== undefined)
            children.set(parent, [...(children.get(parent) ?? []), term])
    }
    const seen = new Set<ListedTerm>()
    const entries: Found[] = []
    const add = (term: ListedTerm, above: string[]) => {
        if (seen.has(term)) return
        seen.add(term)
        entries.push(termEntry(list, byPath, term, above))
        for (const child of children.get(term) ?? [])
            add(child, [...above, term.id])
    }
    const addGroup = (kind: string) => {
        entries.length = 0
        const terms = list.rows.filter((term) => term.kind === kind)
        for (const term of terms)
            if (parentOf(term) === undefined) add(term, [])
        // What is left has parents that form a circle.
        for (const term of terms) add(term, [])
        return { title: KINDS.get(kind) ?? kind, entries: [...entries] }
    }
    const kinds = new Set([
        ...KINDS.keys(),
        ...list.rows.map((one) => one.kind),
    ])
    return {
        ...narrowed([...kinds].map(addGroup), wordsOf(find)),
        total: list.rows.length,
        finished: 0,
    }
}

function termEntry(
    { project }: RecordList<ListedTerm>,
    byPath: Map<string, ListedTerm>,
    { id, name, owner, links }: ListedTerm,
    above: string[]
): Found {
    const paths = [...new Set(links.map(pathOf))]
    const names = paths.map((path) => byPath.get(path)?.name ?? folderOf(path))
    return {
        id,
        lines: linesOf(
            name + fromOwner(owner, project),
            names.length > 0 ? `links to ${names.join(", ")}` : ""
        ),
        above,
        place: { kind: "term", ref: id },
    }
}

function pathsOf({ rows }: RecordList<ListedTerm>): Map<string, ListedTerm> {
    return new Map(rows.map((term) => [pathOf(term.id), term]))
}

/** The listed term that a link or a parent means: the one with the same path. */
export function termAt(
    { rows }: RecordList<ListedTerm>,
    id: string
): ListedTerm | undefined {
    return rows.find((term) => pathOf(term.id) === pathOf(id))
}

/** The terms that link to this one. */
export function linksTo(
    { rows }: RecordList<ListedTerm>,
    id: string
): ListedTerm[] {
    const path = pathOf(id)
    return rows.filter(({ links }) => links.some((one) => pathOf(one) === path))
}

/** The project's capabilities under the first part of their path, an area of the product. */
export function capabilityListing(
    list: RecordList<ListedCapability>,
    find: string
): Listing {
    const wordFor = ({ status }: ListedCapability) => status ?? NO_STATUS
    const width = Math.max(0, ...list.rows.map((one) => wordFor(one).length))
    const groups = groupsOf(
        list.rows,
        ({ id }) => pathOf(id).split("/")[0] ?? ""
    ).map(([title, rows]) => ({
        title,
        entries: rows.map((one): Found => {
            const name = one.name + fromOwner(one.owner, list.project)
            return {
                id: one.id,
                lines: linesOf(`${wordFor(one).padEnd(width)}  ${name}`),
                above: [],
                place: { kind: "capability", ref: one.id },
            }
        }),
    }))
    return {
        ...narrowed(groups, wordsOf(find)),
        total: list.rows.length,
        finished: 0,
    }
}

/** What follows the name of an inherited record. */
function fromOwner(owner: string, project: string | null): string {
    return project === null || owner === project ? "" : `  from ${owner}`
}

/** Each text on one line, without those that say nothing. */
function linesOf(...texts: string[]): string[] {
    return texts
        .map((text) => clean(text).replace(/\s*[\n\t]\s*/g, " "))
        .filter((text) => text !== "")
}

/** The place of a word in an order; after all of them when it is not in it. */
function placeIn(order: readonly string[], word: string | null): number {
    const at = order.indexOf(word ?? "")
    return at < 0 ? order.length : at
}

/** What is told apart by a title, under each title in the order in which it first comes. */
function groupsOf<T>(all: T[], titleOf: (one: T) => string): [string, T[]][] {
    const groups = new Map<string, T[]>()
    for (const one of all) {
        const title = titleOf(one)
        const group = groups.get(title)
        if (group === undefined) groups.set(title, [one])
        else group.push(one)
    }
    return [...groups]
}

/** An entry before it is known which of those above it a search leaves. */
type Found = Omit<ListEntry, "depth">

function wordsOf(find: string): string[] {
    return find
        .toLowerCase()
        .split(/\s+/)
        .filter((word) => word !== "")
}

/** The entries that hold every word, in their lines, their group's title or identifier. */
function narrowed(
    groups: { title: string; entries: Found[] }[],
    words: string[]
): Pick<Listing, "groups" | "matching" | "notDrawn"> {
    const found = groups.map(({ title, entries }) => ({
        title,
        entries: entries.filter(({ id, lines }) => {
            const text = [title, id, ...lines].join("\n").toLowerCase()
            return words.every((word) => text.includes(word))
        }),
    }))
    let room = ENTRIES_DRAWN
    let matching = 0
    const drawn: Group[] = []
    for (const { title, entries } of found) {
        matching += entries.length
        const ids = new Set(entries.map(({ id }) => id))
        const some = entries.slice(0, room).map((entry) => ({
            ...entry,
            depth: entry.above.filter((id) => ids.has(id)).length,
        }))
        room -= some.length
        if (some.length > 0)
            drawn.push({ title, count: entries.length, entries: some })
    }
    return {
        groups: drawn,
        matching,
        notDrawn: Math.max(0, matching - ENTRIES_DRAWN),
    }
}
