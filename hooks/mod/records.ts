import { atom, read, update } from "claude-code"
import type { EngineInterface } from "claude-code"

import { aListChanged } from "./changed"
import { readCapabilities, readCapability, readTerm, readTerms } from "./tcw"
import type { Answer } from "./tcw"
import { inTurns } from "./turns"
import type {
    ListedCapability,
    ListedTerm,
    RecordCopies,
    RecordList,
    RecordPlace,
} from "./types"

const COPIES_KEPT = 20

const terms = atom(
    { plugin: "tcw", key: "terms" } as const,
    {
        rows: [],
        project: null,
        readAt: null,
        problem: null,
    } as RecordList<ListedTerm>,
    { shape: "terms-1" }
)

const capabilities = atom(
    { plugin: "tcw", key: "capabilities" } as const,
    {
        rows: [],
        project: null,
        readAt: null,
        problem: null,
    } as RecordList<ListedCapability>,
    { shape: "capabilities-1" }
)

/** The terms and capabilities that were opened last, as they were read. */
const copies = atom(
    { plugin: "tcw", key: "records" } as const,
    { terms: [], capabilities: [] } as RecordCopies,
    { shape: "records-1" }
)

/** The project's terms, as `tcw` last listed them. Nobody has asked before a first use. */
export async function knownTerms(
    $: EngineInterface
): Promise<RecordList<ListedTerm>> {
    return read($, terms)
}

export async function knownCapabilities(
    $: EngineInterface
): Promise<RecordList<ListedCapability>> {
    return read($, capabilities)
}

export async function knownCopies($: EngineInterface): Promise<RecordCopies> {
    return read($, copies)
}

const termReads = inTurns<void>()
const capabilityReads = inTurns<void>()

export function refreshTerms($: EngineInterface): Promise<void> {
    return termReads.ask(async () => {
        const answer = await readTerms($)
        const readAt = await $.clock.now()
        await update($, terms, (last) => listAfter(last, answer, readAt))
        aListChanged()
    })
}

export function refreshCapabilities($: EngineInterface): Promise<void> {
    return capabilityReads.ask(async () => {
        const answer = await readCapabilities($)
        const readAt = await $.clock.now()
        await update($, capabilities, (last) => listAfter(last, answer, readAt))
        aListChanged()
    })
}

/** Reads the terms when this conversation has none: a page needs their names. */
export async function readTermsIfNone($: EngineInterface): Promise<void> {
    const { readAt, problem } = await knownTerms($)
    if (termReads.coming() !== null || readAt !== null || problem !== null)
        return
    await refreshTerms($)
}

/** The list after a read. One that failed leaves the last list, with its time. */
function listAfter<T>(
    last: RecordList<T>,
    answer: Answer<Omit<RecordList<T>, "readAt">>,
    readAt: number
): RecordList<T> {
    return answer.isAnswered
        ? { ...answer.value, readAt }
        : { ...last, problem: answer.problem }
}

/** Reads one term or capability, keeps it, and answers why that failed, if it did. */
export async function refreshRecord(
    $: EngineInterface,
    { kind, ref }: RecordPlace
): Promise<string | null> {
    if (kind === "term") {
        const answer = await readTerm($, ref)
        if (!answer.isAnswered) return answer.problem
        const copy = { ...answer.value, readAt: await $.clock.now() }
        await update($, copies, (last) => ({
            ...last,
            terms: withCopy(last.terms, copy),
        }))
        return null
    }
    const answer = await readCapability($, ref)
    if (!answer.isAnswered) return answer.problem
    const copy = { ...answer.value, readAt: await $.clock.now() }
    await update($, copies, (last) => ({
        ...last,
        capabilities: withCopy(last.capabilities, copy),
    }))
    return null
}

function withCopy<T extends { id: string }>(kept: T[], copy: T): T[] {
    return [...kept.filter(({ id }) => id !== copy.id), copy].slice(
        -COPIES_KEPT
    )
}
