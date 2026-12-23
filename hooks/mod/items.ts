import { atom, read, update } from "claude-code"
import type { EngineInterface } from "claude-code"

import { countMentions } from "./mentions"
import { readList, readProject } from "./tcw"
import { showsLinks } from "./terminals"
import type { ItemCopy, ItemList, ListedItem } from "./types"

const NOTHING_READ: ItemList = { items: [], readAt: null, problem: null }

const items = atom({ plugin: "tcw", key: "items" } as const, NOTHING_READ, {
    shape: "items-2",
})

/** The project's items, finished ones included, as `tcw` last listed them. */
export async function knownItems($: EngineInterface): Promise<ItemList> {
    return read($, items)
}

/**
 * The item a name stands for, by every name `tcw` accepts: a ticket key, a folder's
 * name, a child's folder under its parent's, or a full identifier.
 */
export function itemNamed(
    list: ItemList,
    name: string
): ListedItem | undefined {
    return list.items.find(
        (item) =>
            item.key === name ||
            item.id === name ||
            folderOf(item.id) === name ||
            pathOf(item.id) === name
    )
}

/** An item's folder name: the last part of its full identifier. */
export function folderOf(id: string): string {
    return id.slice(id.lastIndexOf("/") + 1)
}

/** Whether an item is finished, so that it holds up no other. */
export function isFinished({ stage }: { stage: string }): boolean {
    return stage === "completed" || stage === "discarded"
}

/**
 * Whether one of these items still holds up another. One that the list does not hold, such
 * as another project's, says nothing.
 */
export function holdsUp(list: ItemList, blockers: string[]): boolean {
    return blockers.some((id) => {
        const blocker = itemNamed(list, id)
        return blocker !== undefined && !isFinished(blocker)
    })
}

/** An item's folder, under those of the items it is a child of. */
function pathOf(id: string): string {
    return id.slice(id.indexOf("/") + 1)
}

/** `tcw`, with any options of its own such as `-C <folder>`, up to its verb. */
const TCW_WORK = String.raw`\btcw(?:\.exe)?(?:\s+--?\w[\w-]*(?:[ =](?:"[^"]*"|'[^']*'|[^\s-]\S*))?)*\s+work\s+`
const CHANGES_ITEMS = new RegExp(
    `${TCW_WORK}(?:new|edit|advance|discard|move|rename|tickets\\s+adopt)(?![\\w-])`
)

/** Whether a shell command runs a `tcw` command that changes the list of items. */
export function changesItems(command: string): boolean {
    return CHANGES_ITEMS.test(command)
}

/** What is told of each new list, once a part of the mod has asked for that. */
let tell: (list: ItemList) => void = () => {}

export function whenItemsChange(told: (list: ItemList) => void): void {
    tell = told
}

/** The address of the project's Jira site; undefined until it is asked for. */
let site: string | null | undefined
/** The read of the list that is under way, and the one that will follow it. */
let reading: Promise<ItemList> | null = null
let following: Promise<ItemList> | null = null

/** Whether a read of the list is under way, so that the one at hand is old. */
export function isReadingItems(): boolean {
    return reading !== null || following !== null
}

/** The list as the read that is under way will give it; null when there is none. */
export function comingItems(): Promise<ItemList> | null {
    return following ?? reading
}

/**
 * Reads the list again, and answers it. While a read is under way, all who ask share
 * the one that follows it, since the one under way may have started before the change
 * that they ask for.
 */
export function refreshItems($: EngineInterface): Promise<ItemList> {
    if (following !== null) return following
    if (reading === null) return beginReading($)
    const next = () => {
        following = null
        return beginReading($)
    }
    following = reading.then(next, next)
    return following
}

function beginReading($: EngineInterface): Promise<ItemList> {
    const mine = readItems($).finally(() => {
        if (reading === mine) reading = null
    })
    reading = mine
    return mine
}

/**
 * Reads the list when this conversation has none. After `/clear` and `/resume` the
 * conversation starts without what the mod kept, and Claude Code raises no
 * `session.start` for it. The event it does raise, `session.load`, is unknown to
 * 2.1.299, which would refuse the whole mod for naming it. A read that failed is
 * not tried again here: `r` in the pane does that.
 */
export async function readItemsIfNone($: EngineInterface): Promise<void> {
    const { readAt, problem } = await knownItems($)
    if (isReadingItems() || readAt !== null || problem !== null) return
    void refreshItems($)
}

async function readItems($: EngineInterface): Promise<ItemList> {
    // The site is asked for once, and only when links will be drawn.
    if (site === undefined && showsLinks()) {
        const project = await readProject($)
        site = project.isAnswered ? project.value.site : null
    }
    corrected.clear()
    const answer = await readList($, site ?? null)
    const readAt = await $.clock.now()
    // A failed read leaves the last list, with its time, beside the problem.
    const list = await update($, items, (last) =>
        answer.isAnswered
            ? {
                  items: answer.value.map((item) => ({
                      ...item,
                      ...corrected.get(item.id),
                  })),
                  readAt,
                  problem: null,
              }
            : { ...last, problem: answer.problem }
    )
    tell(list)
    await countMentions($, list)
    return list
}

/** What was read of single items since the last read of the list began. */
const corrected = new Map<string, Omit<ListedItem, "address">>()

/** Puts what was just read of an item into the kept list, and answers the list. */
export async function correctItem(
    $: EngineInterface,
    { id, key, title, stage, blockedBy }: ItemCopy
): Promise<ItemList> {
    const read = { id, key, title, stage, blockedBy }
    corrected.set(id, read)
    return update($, items, (last) => ({
        ...last,
        items: last.items.map((item) =>
            item.id === id ? { ...item, ...read } : item
        ),
    }))
}
