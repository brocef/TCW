import { atom, read, update } from "claude-code"
import type { EngineInterface, On } from "claude-code"

import { countMentions } from "./mentions"
import { isActive } from "./project"
import { readList, readSite } from "./tcw"
import { showsLinks } from "./terminals"
import type { ItemList, ListedItem } from "./types"

const NOTHING_READ: ItemList = { items: [], readAt: null, problem: null }

const items = atom({ plugin: "tcw", key: "items" } as const, NOTHING_READ, {
    shape: "items-1",
})

/** The project's items, finished ones included, as `tcw` last listed them. */
export async function knownItems($: EngineInterface): Promise<ItemList> {
    return read($, items)
}

/** The item a ticket key, a folder's name or a full identifier stands for. */
export function itemNamed(
    list: ItemList,
    name: string
): ListedItem | undefined {
    return list.items.find(
        (item) =>
            item.key === name || item.id === name || folderOf(item.id) === name
    )
}

/** An item's folder name: the last part of its full identifier. */
export function folderOf(id: string): string {
    return id.slice(id.lastIndexOf("/") + 1)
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

/** The address of the project's Jira site; undefined until it is asked for. */
let site: string | null | undefined
let isReading = false
let isAskedAgain = false

/** Whether a read of the list is under way, so that the one at hand is old. */
export function isReadingItems(): boolean {
    return isReading
}

/**
 * Reads the list again. While a read is under way, another one follows it, since
 * the one under way may have started before the change that asked for this.
 */
export async function refreshItems($: EngineInterface): Promise<void> {
    if (isReading) {
        isAskedAgain = true
        return
    }
    isReading = true
    try {
        do {
            isAskedAgain = false
            await readItems($)
        } while (isAskedAgain)
    } finally {
        isReading = false
    }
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
    if (isReading || readAt !== null || problem !== null) return
    void refreshItems($)
}

async function readItems($: EngineInterface): Promise<void> {
    // The site is asked for once, and only when links will be drawn.
    if (site === undefined && showsLinks()) site = await readSite($)
    const answer = await readList($, site ?? null)
    const readAt = await $.clock.now()
    // A failed read leaves the last list, with its time, beside the problem.
    const list = await update($, items, (last) =>
        answer.isAnswered
            ? { items: answer.value, readAt, problem: null }
            : { ...last, problem: answer.problem }
    )
    await countMentions($, list)
}

/** Reads the list again after a `tcw` command in this session changed it. */
export function followChanges(on: On): void {
    on("tool.call", { tool: /^(?:Bash|PowerShell)$/ }, async ($, e, next) => {
        const result = await next(e)
        const command = "command" in e ? String(e.command) : ""
        if (isActive() && changesItems(command)) void refreshItems($)
        return result
    })
}
