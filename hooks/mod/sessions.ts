import type { EngineInterface } from "claude-code"

import { whyNoAnswer } from "./programs"
import { clean } from "./texts"

const TIME_LIMIT_SECONDS = 5
const LONGEST_PROBLEM = 300

/** An open session, in Claude Code's own words. Null where it gives none. */
export type Session = {
    id: string
    status: string | null
    waitingFor: string | null
    /** Only a background session has one. */
    state: string | null
}

/** The open sessions, or why they are not known, in one sentence. */
export type Listing =
    { isKnown: true; sessions: Session[] } | { isKnown: false; problem: string }

/** The view's last call, and those of the question list that are not over. */
let last: Promise<unknown> = Promise.resolve()
const others = new Set<Promise<unknown>>()

/**
 * The sessions that are open on this computer, by Claude Code's own list. The list must
 * hold the session that asks, whose ID is `own`: one that does not is of another settings
 * folder, or of a Claude Code that keeps it otherwise. One conversation open in two
 * terminals is in it twice.
 *
 * It runs the `claude` that is found first on PATH, which may be another version than
 * the one running: a mod cannot learn where its own program is. It never runs beside
 * another call, and starts after it was asked for, so that a caller who has just read
 * something else gets a list that is later.
 */
export async function listSessions(
    $: EngineInterface,
    own: string
): Promise<Listing> {
    const mine = Promise.all([last, ...others]).then(() => ask($, own))
    last = mine
    return mine
}

/**
 * The IDs of the open sessions, or null when they are not known. It waits for a call of
 * `listSessions`, and not for another of its own: what the last session left is then on
 * screen as soon as it can be.
 */
export async function openSessions(
    $: EngineInterface,
    own: string
): Promise<Set<string> | null> {
    const mine = last.then(() => ask($, own))
    others.add(mine)
    const listed = await mine
    others.delete(mine)
    return listed.isKnown ? new Set(listed.sessions.map(({ id }) => id)) : null
}

async function ask($: EngineInterface, own: string): Promise<Listing> {
    let done
    try {
        done = await $.process.run(["claude", "agents", "--json"], {
            timeoutMs: TIME_LIMIT_SECONDS * 1000,
        })
    } catch (error) {
        const why = whyNoAnswer(error)
        if (why.kind === "missing")
            return unknown("The claude command was not found on the PATH.")
        if (why.kind === "slow")
            return unknown(
                `claude did not answer within ${TIME_LIMIT_SECONDS} seconds.`
            )
        return unknown(`claude could not be started: ${why.reason}`)
    }
    const { exitCode, stdout, stderr } = done
    const all = parsed(stdout)
    if (exitCode !== 0) {
        const said = stderr.trim() || (all === undefined ? stdout.trim() : "")
        return unknown(said || `claude failed, with exit code ${exitCode}.`)
    }
    if (!Array.isArray(all))
        return unknown(
            "claude printed something other than a list of sessions."
        )
    const sessions = all.map(sessionOf)
    // One without an ID may be any session.
    if (!sessions.every((one) => one !== null))
        return unknown("claude listed a session without an ID.")
    return sessions.some(({ id }) => id === own)
        ? { isKnown: true, sessions }
        : unknown("claude's list does not hold this session.")
}

function sessionOf(entry: unknown): Session | null {
    if (typeof entry !== "object" || entry === null) return null
    const { sessionId, status, waitingFor, state } = entry as Record<
        string,
        unknown
    >
    if (typeof sessionId !== "string") return null
    return {
        id: sessionId,
        status: textOrNull(status),
        waitingFor: textOrNull(waitingFor),
        state: textOrNull(state),
    }
}

function parsed(text: string): unknown {
    try {
        return JSON.parse(text)
    } catch {
        return undefined
    }
}

function unknown(problem: string): Listing {
    return {
        isKnown: false,
        problem: clean(problem).slice(0, LONGEST_PROBLEM),
    }
}

function textOrNull(value: unknown): string | null {
    return typeof value === "string" ? value : null
}
