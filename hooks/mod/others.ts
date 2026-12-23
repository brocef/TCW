import type { EngineInterface } from "claude-code"

import { PREFIX, inStore, isEntry } from "./entries"
import { listSessions } from "./sessions"
import type { Session } from "./sessions"
import type { Entry, OtherRow } from "./types"

/** How long an entry stays after a view first found its session gone. */
const KEPT_FOR = 86_400_000

/** The rows of the other sessions, and why their state is not known, if it is not. */
export type Others = { rows: OtherRow[]; problem: string | null }

/**
 * The rows, one for each entry, in the order in which they need the person. Without
 * `sessions`, Claude Code's list, nothing says how a session is.
 */
export function rowsOf(
    entries: Map<string, Entry>,
    sessions: Session[] | null
): OtherRow[] {
    return [...entries]
        .map(([id, entry]) => ({ id, entry, ...stateOf(id, sessions) }))
        .sort(
            (one, other) =>
                rankOf(one) - rankOf(other) || other.entry.at - one.entry.at
        )
}

type State = Pick<OtherRow, "state" | "waitingFor">

/** How a session is. One that is open in two terminals is in the list twice. */
function stateOf(id: string, sessions: Session[] | null): State {
    const none = { state: null, waitingFor: null }
    if (sessions === null) return none
    const listed = sessions.filter((session) => session.id === id)
    if (listed.length === 0) return { state: "gone", waitingFor: null }
    const waiting = listed.find(
        ({ status, state }) => status === "waiting" || state === "blocked"
    )
    if (waiting !== undefined)
        return { state: "waiting", waitingFor: waiting.waitingFor }
    for (const state of ["busy", "idle"] as const)
        if (listed.some(({ status }) => status === state))
            return { ...none, state }
    return none
}

function rankOf({ state, entry }: OtherRow): number {
    if (state === "waiting") return 0
    if (state === "idle") return (entry.openQuestions ?? 0) > 0 ? 1 : 2
    return state === "busy" ? 3 : state === null ? 4 : 5
}

/**
 * Reads the other sessions of all projects. The entries come first and the list after them,
 * so that a session that starts in between is not taken for one that ended. `own` is this
 * session's ID. Null when the store does not answer.
 */
export async function readOthers(
    $: EngineInterface,
    own: string
): Promise<Others | null> {
    const entries = await readEntries($, own)
    if (entries === null) return null
    const listing = await listSessions($, own)
    if (!listing.isKnown)
        return { rows: rowsOf(entries, null), problem: listing.problem }
    const rows: OtherRow[] = []
    for (const row of rowsOf(entries, listing.sessions)) {
        const now = await settled($, row)
        if (now !== null) rows.push(now)
    }
    return { rows, problem: null }
}

async function readEntries(
    $: EngineInterface,
    own: string
): Promise<Map<string, Entry> | null> {
    const keys = await inStore($, "read", () => $.store.keys())
    if (keys === null) return null
    const entries = new Map<string, Entry>()
    for (const key of keys.value) {
        const id = key.slice(PREFIX.length)
        if (!key.startsWith(PREFIX) || id === own) continue
        const kept = await inStore($, "read", () => $.store.get(key))
        if (kept === null) return null
        if (isEntry(kept.value)) entries.set(id, kept.value)
    }
    return entries
}

/**
 * Keeps the time at which a session was first found gone, deletes an entry a day after that,
 * and takes the time away from one that is back. Answers the row to show, if any. The entry
 * is read once more before that: its session may have closed, or gone on, since.
 */
async function settled(
    $: EngineInterface,
    row: OtherRow
): Promise<OtherRow | null> {
    const { id, entry, state } = row
    const isGone = state === "gone"
    if (!isGone && entry.goneAt === undefined) return row
    const key = PREFIX + id
    const kept = await inStore($, "read", () => $.store.get(key))
    const now = kept?.value
    if (!isEntry(now)) return null
    if (now.at !== entry.at)
        return isGone
            ? { ...row, entry: now, state: null }
            : { ...row, entry: now }
    if (!isGone) {
        const { goneAt: _, ...back } = now
        await inStore($, "write", () => $.store.set(key, back))
        return row
    }
    const time = await $.clock.now()
    if (now.goneAt === undefined)
        await inStore($, "write", () =>
            $.store.set(key, { ...now, goneAt: time })
        )
    else if (time - now.goneAt >= KEPT_FOR) {
        await inStore($, "write", () => $.store.delete(key))
        return null
    }
    return row
}
