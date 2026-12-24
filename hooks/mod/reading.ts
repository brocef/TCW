import { atom, read, update } from "claude-code"
import type { EngineInterface } from "claude-code"

import { noteRead } from "./hand"
import { correctItem, itemNamed, knownItems, refreshItems } from "./items"
import {
    readTermsIfNone,
    refreshCapabilities,
    refreshRecord,
    refreshTerms,
} from "./records"
import { readDocuments, readItem } from "./tcw"
import type { ItemCopy, ListPlace, Pane, Place, RecordPlace } from "./types"

/** The pane's own name. */
export const PANE = "tcw"
const COPIES_KEPT = 20

const pane = atom(
    { plugin: "tcw", key: "pane" } as const,
    {
        trail: [],
        isOpen: false,
        part: 0,
        isReading: false,
        problem: null,
        copies: [],
        document: null,
    } as Pane,
    { shape: "pane-2" }
)

/** What the pane shows, and what has been read for it. */
export async function shownInPane($: EngineInterface): Promise<Pane> {
    return read($, pane)
}

/** The place on screen. */
export function placeOf(shown: Pane): Place | undefined {
    return shown.trail.at(-1)
}

/** The work item a place belongs to. A list, a term and the picker belong to none. */
export function idOf(place: Place | undefined): string | undefined {
    return place !== undefined && "id" in place
        ? (place.id ?? undefined)
        : undefined
}

/** What a place shows, in one word: an item, a list, a term, or a view of its own. */
function subjectOf(place: Place | undefined): string | undefined {
    if (place?.kind === "list") return listSubject(place.of)
    if (place !== undefined && "ref" in place) return place.ref
    return idOf(place) ?? place?.kind
}

function listSubject(of: ListPlace["of"]): string {
    return `list of ${of}`
}

/** Notes that the pane was opened or closed, which has the strip drawn again. */
export async function noteOpen(
    $: EngineInterface,
    isOpen: boolean
): Promise<void> {
    await update($, pane, (last) => ({ ...last, isOpen }))
}

export function copyOf(shown: Pane, id: string): ItemCopy | undefined {
    return shown.copies.find((copy) => copy.id === id)
}

/** Shows a place, with nothing before it to go back to. */
export async function startAt($: EngineInterface, place: Place): Promise<void> {
    await update($, pane, (last) => showing(last, [place]))
}

/** Shows a place, from which `goBack` returns to the one on screen now. */
export async function goTo($: EngineInterface, place: Place): Promise<void> {
    await update($, pane, (last) => showing(last, [...last.trail, place]))
    await readPlace($)
}

/** Narrows the list on screen to what holds these words. */
export async function findInList(
    $: EngineInterface,
    find: string
): Promise<void> {
    await update($, pane, (last) => withList(last, { find }))
}

/** Gives the field on screen its own text again, once Claude Code has emptied it. */
export async function keepFind($: EngineInterface): Promise<void> {
    await update($, pane, (last) => withList(last, {}, true))
}

/** Shows an entry of the list on screen, and keeps which one for the way back. */
export async function openFromList(
    $: EngineInterface,
    opened: string,
    place: Place
): Promise<void> {
    await update($, pane, (last) => {
        const kept = withList(last, { opened }, true)
        return showing(kept, [...kept.trail, place])
    })
}

/**
 * The pane with something changed in the list on screen, if a list is there. With
 * `isGiven` its field is given what was typed.
 */
function withList(
    last: Pane,
    change: Partial<ListPlace>,
    isGiven = false
): Pane {
    const place = placeOf(last)
    if (place?.kind === "list" && isGiven)
        change.field = { text: place.find, number: place.field.number + 1 }
    return place?.kind === "list"
        ? {
              ...last,
              trail: [...last.trail.slice(0, -1), { ...place, ...change }],
          }
        : last
}

/** Goes back to the place before, as it was last read. */
export async function goBack($: EngineInterface): Promise<void> {
    await update($, pane, (last) =>
        last.trail.length > 1 ? showing(last, last.trail.slice(0, -1)) : last
    )
}

export async function showPart(
    $: EngineInterface,
    part: number
): Promise<void> {
    await update($, pane, (last) => ({ ...last, part }))
}

/** The pane once it shows the end of this trail. */
export function showing(last: Pane, trail: Place[]): Pane {
    const subject = subjectOf(trail.at(-1))
    const isSame = subject === subjectOf(placeOf(last))
    return {
        ...last,
        trail,
        part: 0,
        isReading: isSame ? last.isReading : listReads.has(subject ?? ""),
        problem: isSame ? last.problem : null,
        document: null,
    }
}

/** How many reads were asked for: each read's own number. */
let reads = 0
/** The last read asked for by each name of an item, and each term or capability. */
const lastReads = new Map<string, number>()
/** The lists that are being read for the pane, each with its last read's number. */
const listReads = new Map<string, number>()

/** Reads what is on screen: the list, or the item, or the document when one is open. */
export async function readPlace($: EngineInterface): Promise<void> {
    const place = placeOf(await read($, pane))
    if (place?.kind === "list") return readListOf($, place.of)
    if (place !== undefined && "ref" in place) return readRecordOf($, place)
    if (place?.kind === "document") return readFile($, place.path)
    const id = idOf(place)
    if (id === undefined) return
    await readItemOf($, id)
}

/** Reads a list again, and has the pane say so meanwhile. */
async function readListOf(
    $: EngineInterface,
    of: ListPlace["of"]
): Promise<void> {
    const subject = listSubject(of)
    const thisRead = (reads += 1)
    listReads.set(subject, thisRead)
    const say = (isReading: boolean) =>
        update($, pane, (last) =>
            subjectOf(placeOf(last)) === subject ? { ...last, isReading } : last
        )
    await say(true)
    if (of === "work") await refreshItems($)
    else if (of === "taxonomy") await refreshTerms($)
    else await refreshCapabilities($)
    if (listReads.get(subject) !== thisRead) return
    listReads.delete(subject)
    await say(false)
}

/** Reads a term or a capability, and the names of terms when they were never read. */
async function readRecordOf(
    $: EngineInterface,
    place: RecordPlace
): Promise<void> {
    const { ref } = place
    const thisRead = (reads += 1)
    lastReads.set(ref, thisRead)
    const say = (change: Pick<Pane, "isReading" | "problem">) =>
        update($, pane, (last) =>
            subjectOf(placeOf(last)) === ref ? { ...last, ...change } : last
        )
    const { problem } = await shownInPane($)
    await say({ isReading: true, problem })
    const [answer] = await Promise.all([
        refreshRecord($, place),
        readTermsIfNone($),
    ])
    if (lastReads.get(ref) !== thisRead) return
    await say({ isReading: false, problem: answer })
}

/** Whether the pane is there. What it shows is kept when it is closed. */
async function isPaneOpen($: EngineInterface): Promise<boolean> {
    return (await $.ui.panes()).some(({ id }) => id === PANE)
}

/** Reads the view's item again when the view is on screen: a command changed an item. */
export async function readViewAgain($: EngineInterface): Promise<void> {
    const place = placeOf(await read($, pane))
    if (place?.kind === "progress" && (await isPaneOpen($))) await readPlace($)
}

/**
 * Has the view show this item from now on, also while a document that was opened from it is
 * on screen. An item that comes in hand is read at once.
 */
export async function turnViewTo(
    $: EngineInterface,
    id: string | null
): Promise<void> {
    let isTurned = false
    await update($, pane, (last) => {
        isTurned = last.trail.some(
            (place) => place.kind === "progress" && place.id !== id
        )
        if (!isTurned) return last
        const trail = last.trail.map((place) =>
            place.kind === "progress" ? { ...place, id } : place
        )
        return placeOf(last)?.kind === "progress"
            ? { ...showing(last, trail), isReading: false }
            : { ...last, trail }
    })
    if (isTurned && id !== null && (await isPaneOpen($)))
        await readItemOf($, id)
}

/** What `r` does: reads the item again, and the document when one is open, or the list on
 * screen. In the picker, it reads the list of items again. */
export async function readAgain($: EngineInterface): Promise<void> {
    const place = placeOf(await read($, pane))
    if (place?.kind === "list" || (place !== undefined && "ref" in place))
        return readPlace($)
    const id = idOf(place)
    // In the view, its blockers' stages come from the list too.
    const list =
        id === undefined || place?.kind === "progress" ? refreshItems($) : null
    if (id !== undefined) await readItemOf($, id)
    if (place?.kind === "document") await readFile($, place.path)
    await list
}

/** The read each item's copy came from, by the item's full identifier. */
const answeredReads = new Map<string, number>()

/** Says that nothing is being read. A read does not outlive a reload of the mod. */
export async function forgetReads($: EngineInterface): Promise<void> {
    await update($, pane, (last) => ({ ...last, isReading: false }))
}

async function readItemOf($: EngineInterface, name: string): Promise<void> {
    const thisRead = (reads += 1)
    lastReads.set(name, thisRead)
    // An answer that comes after a later read was asked for says nothing new. Before
    // the list is there, one item can be asked for by two names.
    const isOverdue = (id: string) =>
        lastReads.get(name) !== thisRead ||
        (answeredReads.get(id) ?? 0) > thisRead
    await update($, pane, (last) => ({ ...last, isReading: true }))
    const answer = await readItem($, name)
    const readAt = await $.clock.now()
    if (answer.isAnswered) {
        if (isOverdue(answer.value.id)) return
        answeredReads.set(answer.value.id, thisRead)
        const copy = { ...answer.value, readAt }
        await update($, pane, (last) => settled(last, name, copy, null))
        await noteRead($, copy, await correctItem($, copy))
        return
    }
    // The documents do not need Jira, so they may still be there to read.
    const documents = await readDocuments($, name)
    const listed = itemNamed(await knownItems($), name)
    if (isOverdue(listed?.id ?? name)) return
    await update($, pane, (last) => {
        if (!documents.isAnswered)
            return settled(last, name, undefined, answer.problem)
        const copy = copyOf(last, name) ?? {
            ...NOT_READ,
            ...(listed ?? { id: name, title: name }),
        }
        return settled(
            last,
            name,
            { ...copy, documents: documents.value },
            answer.problem
        )
    })
}

const NOT_READ: ItemCopy = {
    id: "",
    key: null,
    title: "",
    stage: "",
    priority: null,
    tags: [],
    parent: null,
    children: [],
    blockedBy: [],
    request: null,
    comments: [],
    documents: [],
    readAt: null,
}

/** The pane once an item asked for by `name` has been read, or could not be. */
function settled(
    last: Pane,
    name: string,
    copy: ItemCopy | undefined,
    problem: string | null
): Pane {
    const isOnScreen = idOf(placeOf(last)) === name
    return {
        ...last,
        // From here on the item goes by its full identifier.
        trail: last.trail.map((place) =>
            copy !== undefined && idOf(place) === name
                ? { ...place, id: copy.id }
                : place
        ),
        copies:
            copy === undefined
                ? last.copies
                : [
                      ...last.copies.filter((one) => one.id !== copy.id),
                      copy,
                  ].slice(-COPIES_KEPT),
        ...(isOnScreen ? { isReading: false, problem } : {}),
    }
}

async function readFile($: EngineInterface, path: string): Promise<void> {
    let text = ""
    let problem: string | null = null
    try {
        text = await $.fs.read(path)
    } catch (error) {
        problem = `This document could not be read: ${error instanceof Error ? error.message : String(error)}`
    }
    await update($, pane, (last) => {
        const place = placeOf(last)
        // The person may have gone elsewhere meanwhile.
        if (place?.kind !== "document" || place.path !== path) return last
        return {
            ...last,
            document: { path, text, problem },
        }
    })
}

/**
 * Puts the keyboard on an element of the pane, by its key, and answers whether it is there.
 * Claude Code does so only while the pane has the keyboard. It waits for an element that the
 * next drawing brings.
 */
export async function moveKeyboard(
    $: EngineInterface,
    key: string
): Promise<boolean> {
    try {
        const moved = await $.ui.focus({ requestId: PANE, key })
        return moved.deny === undefined
    } catch {
        // Where a mod cannot move the keyboard, the person does.
        return false
    }
}

/** A new place is read from its top. Where a surface cannot scroll, it just stays. */
export async function scrollToTop($: EngineInterface): Promise<void> {
    try {
        await $.ui.scroll({ in: PANE, to: "start" })
    } catch {
        // The place has changed already, which is what the person asked for.
    }
}
