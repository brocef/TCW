import { atom, read, update } from "claude-code"
import type { EngineInterface } from "claude-code"

import { NO_QUESTIONS, higherOf } from "./questions"
import type { QuestionList } from "./types"

type Counts = Record<string, number>

const list = atom({ plugin: "tcw", key: "questions" } as const, NO_QUESTIONS, {
    shape: "questions-1",
})

/** The session's questions, as the conversation on screen has them. */
export async function keptQuestions($: EngineInterface): Promise<QuestionList> {
    return read($, list)
}

/** What is told of each new list, once a part of the mod has asked for that. */
let tell: (list: QuestionList) => void = () => {}

export function whenQuestionsChange(told: (list: QuestionList) => void): void {
    tell = told
}

/**
 * Changes the list and notes when. A change that gives back the same list is none. Of
 * two agents that change it at once, one has its change made twice, the second time on
 * the other's list.
 */
export async function changeQuestions(
    $: EngineInterface,
    change: (last: QuestionList) => QuestionList
): Promise<QuestionList> {
    const now = await $.clock.now()
    // Written with `lasts: "transcript"`, the list is kept with the conversation, so it
    // survives resuming and compaction. Claude Code wants that spelled at each write.
    const changed = await update(
        $,
        list,
        (last) => {
            const next = change(last)
            // Later than the change before it, even if the clock was set back.
            const changed = Math.max(now, (last.changed ?? 0) + 1)
            return next === last ? last : { ...next, changed }
        },
        { lasts: "transcript" }
    )
    tell(changed)
    return changed
}

/** Puts a list that was kept elsewhere in place of this one, as it was. */
export async function replaceQuestions(
    $: EngineInterface,
    whole: QuestionList
): Promise<void> {
    tell(await update($, list, () => whole, { lasts: "transcript" }))
}

/**
 * The highest numbers given in each conversation, by its session's ID. They are also in
 * the mod's store, which outlives Claude Code: going back in a conversation brings back
 * an older list, and a number seen before must not be given again.
 */
const highest = new Map<string, Counts>()
let saving: Promise<void> = Promise.resolve()

export async function highestCounts(
    $: EngineInterface,
    id: string
): Promise<Counts> {
    let stored: unknown
    try {
        stored = await $.store.get(`counts:${id}`)
    } catch {
        // Then the numbers last until Claude Code exits.
    }
    return higherOf(highest.get(id) ?? {}, countsIn(stored))
}

export async function keepCounts(
    $: EngineInterface,
    id: string,
    counts: Counts
): Promise<void> {
    // Another agent may have asked meanwhile, and been given higher ones.
    highest.set(id, higherOf(highest.get(id) ?? {}, counts))
    // One after another, so that a lower count never comes last.
    saving = saving.then(async () => {
        try {
            await $.store.set(`counts:${id}`, highest.get(id) ?? counts)
        } catch {
            // As above.
        }
    })
    await saving
}

function countsIn(stored: unknown): Counts {
    if (typeof stored !== "object" || stored === null) return {}
    return Object.fromEntries(
        Object.entries(stored).filter(([, count]) => Number.isInteger(count))
    )
}
