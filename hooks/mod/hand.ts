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
import { judge, movesIn, saidBy } from "./moves"
import type { Outcome } from "./moves"
import { readItem, readProject } from "./tcw"
import type { Hand, ItemCopy, ItemList } from "./types"

/** How long after a move a list can still give the stage from before it. */
const LATE_FOR = 60_000
const NOT_KNOWN: Hand["known"] = { key: null, stage: null, isBlocked: false }
const EMPTY: Hand = {
    id: null,
    known: NOT_KNOWN,
    printed: null,
    refused: null,
}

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
    /** Whether the last move did not happen. */
    isNotMoved: boolean
}

export async function itemInHand($: EngineInterface): Promise<Hand> {
    return read($, hand)
}

/** The item in hand, or null when there is none or it is finished. */
export function handShown(hand: Hand, list: ItemList): Shown | null {
    if (hand.id === null) return null
    const known = knownOf(hand, list)
    return known.stage !== null && isFinished({ stage: known.stage })
        ? null
        : { id: hand.id, ...known, isNotMoved: hand.refused !== null }
}

/**
 * What the list says of the item in hand, or what was known where it does not hold it. A
 * stage that a move printed counts for more than a list that is late.
 */
function knownOf({ id, known, printed }: Hand, list: ItemList): Hand["known"] {
    const listed = list.items.find((item) => item.id === id)
    const { key, stage, isBlocked } =
        listed === undefined
            ? known
            : { ...listed, isBlocked: holdsUp(list, listed.blockedBy) }
    const isPrinted =
        printed !== null &&
        (listed === undefined || isLate(printed, listed.stage, list))
    return { key, stage: isPrinted ? printed.stage : stage, isBlocked }
}

/** Whether a list still gives a stage from before the one that a move printed. */
function isLate(
    { before, until }: NonNullable<Hand["printed"]>,
    stage: string,
    { readAt }: ItemList
): boolean {
    return (
        before.includes(stage) && (until ?? Infinity) >= (readAt ?? -Infinity)
    )
}

/** What is told of each change, once a part of the mod has asked for that. */
let tell: (hand: Hand) => void = () => {}

export function whenHandChanges(told: (hand: Hand) => void): void {
    tell = told
}

/** Changes the item in hand. A change that gives back the same one is none. */
async function changeHand(
    $: EngineInterface,
    change: (last: Hand) => Hand
): Promise<void> {
    let before: Hand | null = null
    const next = await update(
        $,
        hand,
        (last) => {
            before = last
            return change(last)
        },
        { lasts: "transcript" }
    )
    if (next !== before) tell(next)
}

/** The ID of the item in hand, or null when there is none or it is finished. */
export function idInHand({ id, known }: Hand): string | null {
    const isOver = known.stage !== null && isFinished({ stage: known.stage })
    return isOver ? null : id
}

/** Keeps what a new list says of the item in hand. */
export async function followHand(
    $: EngineInterface,
    list: ItemList
): Promise<void> {
    await changeHand($, (last) => followed(last, list))
}

/**
 * Keeps what was just read of an item: of the one in hand, or of one that may block it.
 * `list` holds it already.
 */
export async function noteRead(
    $: EngineInterface,
    { id, key, stage, blockedBy }: ItemCopy,
    list: ItemList
): Promise<void> {
    await changeHand($, (last) => {
        if (last.id !== id) return followed(last, list)
        const known = { key, stage, isBlocked: holdsUp(list, blockedBy) }
        return last.printed === null && isSame(known, last.known)
            ? last
            : {
                  ...last,
                  known,
                  printed: null,
                  refused: isMoved(last.known, known) ? null : last.refused,
              }
    })
}

/** The stage an item is at, with those that a list may still give it. */
function withStage(
    { printed }: Hand,
    stage: string,
    earlier: (string | null)[]
): { stage: string; before: string[] } {
    const all = [...(printed?.before ?? []), printed?.stage ?? null, ...earlier]
    const before = all.filter((one) => one !== null && one !== stage)
    return { stage, before: [...new Set(before as string[])] }
}

function followed(last: Hand, list: ItemList): Hand {
    if (last.id === null) return last
    const listed = list.items.find((item) => item.id === last.id)
    const known = knownOf(last, list)
    const isOvertaken =
        last.printed !== null &&
        listed !== undefined &&
        !isLate(last.printed, listed.stage, list)
    if (!isOvertaken && isSame(known, last.known)) return last
    const refused = isMoved(last.known, known) ? null : last.refused
    return {
        ...last,
        known,
        printed: isOvertaken ? null : last.printed,
        refused,
    }
}

/** Whether an item came to another stage, so that its last move is not the one refused. */
function isMoved(before: Hand["known"], now: Hand["known"]): boolean {
    return before.stage !== null && now.stage !== before.stage
}

function isSame(one: Hand["known"], other: Hand["known"]): boolean {
    return (
        one.key === other.key &&
        one.stage === other.stage &&
        one.isBlocked === other.isBlocked
    )
}

/** What was asked of `tcw`, and what the mod knew and learned beside it. */
export type Heard = {
    commands: StageCommand[]
    /** The list of items and the item in hand from before the command ran. */
    list: ItemList
    hand: Hand
    /** The list that the command caused to be read, if it did. */
    after: Promise<ItemList> | null
    /** What the agent got back; null when the result comes later. */
    text: string | null
}

/** How many commands named an item so far, and how many moved one. */
let commandsHeard = 0
let movesHeard = 0

/**
 * Takes the item of the last command in hand, and notes whether its move happened. Nothing
 * waits for this.
 */
export async function noteCommands(
    $: EngineInterface,
    heard: Heard
): Promise<void> {
    const last = heard.commands.filter(({ isDryRun }) => !isDryRun).at(-1)
    if (last === undefined) return
    const command = (commandsHeard += 1)
    const move = movesIn(heard.commands).at(-1)
    const moveNumber = move === undefined ? 0 : (movesHeard += 1)
    const conversation = await $.session.id()
    // A lookup can take seconds, and `/clear` may come meanwhile.
    const isHere = async () => (await $.session.id()) === conversation

    let list = heard.list
    let id = itemNamed(list, last.name)?.id
    if (id === undefined) {
        list = await (heard.after ?? listToCome($, list))
        id = itemNamed(list, last.name)?.id
    }
    if (id === undefined && (await isOfAnotherProject($, last.name)))
        id = last.name
    if (id === undefined) return
    if (command === commandsHeard && (await isHere())) await take($, id, list)

    if (move === undefined || heard.text === null) return
    const after = await heard.after
    // Of two items in one command, only what was said of the one in hand is shown.
    if ((itemNamed(after ?? list, move.name)?.id ?? move.name) !== id) return
    const at = await $.clock.now()
    const { before, outcome } = judged(id, heard, after)
    const isRead = outcome?.isMoved === null
    const known = isRead ? await readOutcome($, id, before) : outcome
    // What was read is of no use once another move came meanwhile.
    if (known === null || (isRead && moveNumber !== movesHeard)) return
    const change = moveOf(id, heard, after, { before, outcome: known, at })
    if (await isHere())
        await changeHand($, (now) => (now.id === id ? change(now) : now))
}

/** The item's stage before its last move, and what can be told of that move. */
function judged(
    id: string,
    { commands, list, hand, text }: Heard,
    after: ItemList | null
): { before: string | null; outcome: Outcome | null } {
    const earlier = { ...(hand.id === id ? hand : EMPTY), id }
    const before = stageOf(earlier, list)
    const isRead = after !== null && after.problem === null
    const outcome = judge(commands, text ?? "", {
        before,
        after: isRead ? stageOf(earlier, after) : null,
    })
    return { before, outcome }
}

/** What the item itself says of its last move; null when it cannot be read. */
async function readOutcome(
    $: EngineInterface,
    id: string,
    before: string | null
): Promise<Outcome | null> {
    const answer = await readItem($, id)
    if (!answer.isAnswered) return null
    const { stage } = answer.value
    return stage === before ? { isMoved: false } : { isMoved: true, stage }
}

/** What the last move does to the item in hand. */
function moveOf(
    id: string,
    { commands, list, text }: Heard,
    after: ItemList | null,
    {
        before,
        outcome,
        at,
    }: { before: string | null; outcome: Outcome; at: number }
): (now: Hand) => Hand {
    if (!outcome.isMoved)
        return (now) => ({ ...now, refused: { at, said: saidBy(text ?? "") } })
    const { stage } = outcome
    if (stage === null) return (now) => ({ ...now, refused: null })
    return (now) => {
        const stages = [before, listedStage(id, list)]
        // Another folder's move may never come into this folder's list.
        const isElsewhere = movesIn(commands).at(-1)?.isElsewhere === true
        const until = isElsewhere ? null : at + LATE_FOR
        const printed = { ...withStage(now, stage, stages), until }
        return followed({ ...now, refused: null, printed }, after ?? list)
    }
}

function listedStage(id: string, list: ItemList): string | null {
    return list.items.find((item) => item.id === id)?.stage ?? null
}

/** An item's stage by the list, or as its last move printed it; null when not listed. */
function stageOf(hand: Hand, list: ItemList): string | null {
    return listedStage(hand.id ?? "", list) === null
        ? null
        : knownOf(hand, list).stage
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
    await changeHand($, (last) =>
        followed(last.id === id ? last : { ...EMPTY, id }, list)
    )
}
