import { STAGES } from "./commands"
import { folderOf, isFinished, itemNamed } from "./items"
import { clean } from "./texts"
import type { ItemList, ListedItem, Place } from "./types"

/** How many entries of a list are drawn. A search finds the others. */
export const ENTRIES_DRAWN = 100

/** The priorities, the most urgent first. An item without one comes after them. */
const PRIORITIES = ["highest", "high", "medium", "low", "lowest"]

/** Something in a list that a person can open. */
export type ListEntry = {
    /** Its full identifier. */
    id: string
    /** The line with its name, and the one that says more. Neither is cut. */
    lines: string[]
    /** Under how many other entries of the list it is nested. */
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

/** The project's items under their stages, the most urgent first. */
export function workListing(list: ItemList, find: string): Listing {
    const words = wordsOf(find)
    const items =
        words.length > 0
            ? list.items
            : list.items.filter((item) => !isFinished(item))
    const byPriority = [...items].sort(
        (one, other) =>
            placeIn(PRIORITIES, one.priority) -
            placeIn(PRIORITIES, other.priority)
    )
    const groups = groupsOf(byPriority, ({ stage }) => stage)
        .sort(([one], [other]) => placeIn(STAGES, one) - placeIn(STAGES, other))
        .map(([title, items]) => ({
            title,
            entries: items.map((item) => itemEntry(list, item)),
        }))
    return {
        ...narrowed(groups, words),
        total: list.items.length,
        finished: list.items.length - items.length,
    }
}

function itemEntry(list: ItemList, item: ListedItem): ListEntry {
    const { id, key, title, priority, tags, blockedBy } = item
    const blockers = blockedBy.flatMap((blocker) =>
        nameOfBlocker(list, blocker)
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
        depth: 0,
        place: { kind: "item", id },
    }
}

/** A blocker's key or folder; nothing for a finished one. One not listed may still block. */
function nameOfBlocker(list: ItemList, id: string): string[] {
    const blocker = itemNamed(list, id)
    if (blocker === undefined) return [folderOf(id)]
    return isFinished(blocker) ? [] : [blocker.key ?? folderOf(blocker.id)]
}

/** Each text on one line, without those that say nothing. */
function linesOf(...texts: string[]): string[] {
    return texts
        .map((text) => clean(text).replace(/\s*\n\s*/g, " "))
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

function wordsOf(find: string): string[] {
    return find
        .toLowerCase()
        .split(/\s+/)
        .filter((word) => word !== "")
}

/** The entries that hold every word, in their lines, their group's title or identifier. */
function narrowed(
    groups: Omit<Group, "count">[],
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
        const some = entries.slice(0, room)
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
