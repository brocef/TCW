import type { EngineInterface } from "claude-code"

import { idInHand, itemInHand } from "./hand"
import { keptQuestions } from "./kept"
import { reasonOf } from "./programs"
import { readProject } from "./tcw"
import type { Entry, Hand, QuestionList } from "./types"

/**
 * Each session keeps one entry in the mod's own store, a file in the person's Claude Code
 * folder that all sessions of that folder share. It says what the session works on, for the
 * view of the others. It holds nothing that an item or a question says.
 */
export const PREFIX = "session:"

/** A session writes while another one holds the lock on the store's file. */
const TRIES = 3
const BETWEEN_TRIES = 50

const TEXT = (value: unknown) => typeof value === "string"
const TEXT_OR_NULL = (value: unknown) => value === null || TEXT(value)
const COUNT = (value: unknown) => Number.isInteger(value) && Number(value) >= 0

const FIELDS: Record<keyof Entry, (value: unknown) => boolean> = {
    project: TEXT,
    folder: TEXT,
    item: TEXT_OR_NULL,
    stage: TEXT_OR_NULL,
    isBlocked: (value) => typeof value === "boolean",
    openQuestions: (value) => value === undefined || COUNT(value),
    at: COUNT,
    goneAt: (value) => value === undefined || COUNT(value),
}

/** Whether a value has exactly the fields of an entry. Another version may write others. */
export function isEntry(value: unknown): value is Entry {
    if (typeof value !== "object" || value === null || Array.isArray(value))
        return false
    const fields = value as Record<string, unknown>
    return (
        Object.keys(fields).every((name) => name in FIELDS) &&
        Object.entries(FIELDS).every(([name, fits]) => fits(fields[name]))
    )
}

/** Why the store refused the last reading or writing, if it did. */
const problems: Record<"read" | "write", string | null> = {
    read: null,
    write: null,
}

export function storeProblem(): string | null {
    return problems.write ?? problems.read
}

/** Calls the store, and tries again when it refuses. Answers null when it still does. */
export async function inStore<T>(
    $: EngineInterface,
    kind: "read" | "write",
    call: () => Promise<T>
): Promise<{ value: T } | null> {
    for (let tries = 1; ; tries += 1) {
        try {
            const value = await call()
            problems[kind] = null
            return { value }
        } catch (error) {
            problems[kind] = reasonOf(error)
            if (tries === TRIES) return null
        }
        await $.clock.sleep(BETWEEN_TRIES)
    }
}

let last: Promise<unknown> = Promise.resolve()

/** Writes and removals are done one after another, so that an older one never comes last. */
function inTurn(work: () => Promise<void>): Promise<void> {
    // Nobody waits for a write, and there is nothing to do about one that fails.
    const done = last.then(work).catch(() => undefined)
    last = done
    return done
}

/** The sessions that ended in this Claude Code, which goes on under another ID. */
const ended = new Set<string>()

/** What the last entry written held, apart from its time. */
let written = ""

/** What has just changed. A value read during an event can be the one from before it. */
type Changed = { hand?: Hand; questions?: QuestionList }

/**
 * Writes this session's entry. When only something changed, one that would hold the same as
 * the last is left out. Nothing the person waits for may wait for this.
 */
export async function writeEntry(
    $: EngineInterface,
    hasQuestions: boolean,
    changed: Changed | null
): Promise<void> {
    // Outside the turn: a removal at the exit has little time, and `tcw` may take long.
    const project = await readProject($)
    if (!project.isAnswered || project.value.id === null) return
    const { id: owner } = project.value
    await inTurn(async () => {
        const id = await $.session.id()
        if (ended.has(id)) return
        const hand = changed?.hand ?? (await itemInHand($))
        const list = changed?.questions ?? (await keptQuestions($))
        const item = idInHand(hand)
        const { stage, isBlocked } = hand.known
        const entry = {
            project: owner,
            folder: await $.session.root(),
            ...(item === null
                ? { item, stage: null, isBlocked: false }
                : { item, stage, isBlocked }),
            ...(hasQuestions && {
                openQuestions: list.questions.filter(
                    ({ state }) => state === "open"
                ).length,
            }),
        }
        const holds = JSON.stringify([id, entry])
        if (changed !== null && holds === written) return
        const at = await $.clock.now()
        // `/clear` may have come meanwhile.
        if (ended.has(id)) return
        const done = await inStore($, "write", () =>
            $.store.set(PREFIX + id, { ...entry, at } satisfies Entry)
        )
        written = done === null ? "" : holds
    })
}

/** Writes this session's entry once more. There is none before the mod has started. */
let renew: () => void = () => {}

export function whenEntryIsDue(write: () => void): void {
    renew = write
}

export function renewEntry(): void {
    renew()
}

/** The person wrote in this session, so it is not over, though it ended here before. */
export async function noteMessage($: EngineInterface): Promise<void> {
    try {
        ended.delete(await $.session.id())
    } catch {
        // The message goes on all the same.
    }
}

/** Removes a session's entry. From now on none is written for it. */
export async function removeEntry(
    $: EngineInterface,
    id: string
): Promise<void> {
    ended.add(id)
    await inTurn(async () => {
        await inStore($, "write", () => $.store.delete(PREFIX + id))
    })
}

/** Removes the entry that this session wrote before the setting was turned off. */
export async function removeOwnEntry($: EngineInterface): Promise<void> {
    const id = await $.session.id()
    const kept = await inStore($, "read", () => $.store.get(PREFIX + id))
    if (kept?.value !== undefined) await removeEntry($, id)
}
