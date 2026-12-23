import { atom, read, update } from "claude-code"
import type { EngineInterface } from "claude-code"

import type { StageCommand } from "./commands"
import {
    comingItems,
    holdsUp,
    isFinished,
    itemNamed,
    refreshItems,
} from "./items"
import { readProject } from "./tcw"
import type { Hand, ItemList } from "./types"

const NOT_KNOWN: Hand["known"] = { key: null, stage: null, isBlocked: false }
const EMPTY: Hand = { id: null, known: NOT_KNOWN }

/**
 * The item in hand: the one that the last stage command of the main conversation named. It
 * is kept with the conversation, so it is back after resuming and gone after `/clear`.
 */
const hand = atom({ plugin: "tcw", key: "hand" } as const, EMPTY, {
    shape: "hand-1",
})

/** The item in hand as a person is shown it. */
export type Shown = {
    id: string
    key: string | null
    /** Null for another project's item that was not read yet. */
    stage: string | null
    isBlocked: boolean
}

export async function itemInHand($: EngineInterface): Promise<Hand> {
    return read($, hand)
}

/** The item in hand, or null when there is none or it is finished. */
export function handShown({ id, known }: Hand, list: ItemList): Shown | null {
    if (id === null) return null
    const shown = { id, ...knownOf(id, list, known) }
    return shown.stage !== null && isFinished({ stage: shown.stage })
        ? null
        : shown
}

/** What the list says of an item, or what was known where it does not hold it. */
function knownOf(
    id: string,
    list: ItemList,
    known: Hand["known"]
): Hand["known"] {
    const listed = list.items.find((item) => item.id === id)
    if (listed === undefined) return known
    const { key, stage, blockedBy } = listed
    return { key, stage, isBlocked: holdsUp(list, blockedBy) }
}

/** Keeps what a new list says of the item in hand. */
export async function followHand(
    $: EngineInterface,
    list: ItemList
): Promise<void> {
    await update(
        $,
        hand,
        (last) => {
            if (last.id === null) return last
            const known = knownOf(last.id, list, last.known)
            return isSame(known, last.known) ? last : { ...last, known }
        },
        { lasts: "transcript" }
    )
}

function isSame(one: Hand["known"], other: Hand["known"]): boolean {
    return (
        one.key === other.key &&
        one.stage === other.stage &&
        one.isBlocked === other.isBlocked
    )
}

/** How many commands named an item so far. */
let commandsNoted = 0

/**
 * Takes the item of the last command in hand. `before` is the list from before the command
 * ran, and `after` the one it caused to be read, if it did. Nothing waits for this.
 */
export async function noteCommands(
    $: EngineInterface,
    commands: StageCommand[],
    before: ItemList,
    after: Promise<ItemList> | null
): Promise<void> {
    const last = commands.filter(({ isDryRun }) => !isDryRun).at(-1)
    if (last === undefined) return
    const mine = (commandsNoted += 1)
    const conversation = await $.session.id()
    // A lookup can take seconds, and a later command or `/clear` may come meanwhile.
    const isLate = async () =>
        mine !== commandsNoted || (await $.session.id()) !== conversation

    let list = before
    let id = itemNamed(list, last.name)?.id
    if (id === undefined) {
        list = await (after ?? listToCome($, before))
        id = itemNamed(list, last.name)?.id
    }
    if (id === undefined && (await isOfAnotherProject($, last.name)))
        id = last.name
    if (id === undefined || (await isLate())) return
    await take($, id, list)
}

/** The list that a read under way gives, or a first one. The one at hand if neither is due. */
async function listToCome(
    $: EngineInterface,
    list: ItemList
): Promise<ItemList> {
    const isRead = list.readAt !== null || list.problem !== null
    return comingItems() ?? (isRead ? list : refreshItems($))
}

/** Whether a name is the full identifier of an item that this project does not own. */
async function isOfAnotherProject(
    $: EngineInterface,
    name: string
): Promise<boolean> {
    const owner = /^([^\s/$`]+)\.work\/[^\s$`]+$/.exec(name)?.[1]
    if (owner === undefined) return false
    const project = await readProject($)
    return project.isAnswered && project.value.id !== owner
}

async function take(
    $: EngineInterface,
    id: string,
    list: ItemList
): Promise<void> {
    await update(
        $,
        hand,
        (last) => {
            const kept = last.id === id ? last : { ...EMPTY, id }
            const known = knownOf(id, list, kept.known)
            return kept === last && isSame(known, last.known)
                ? last
                : { ...kept, known }
        },
        { lasts: "transcript" }
    )
}
