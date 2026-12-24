import { atom, read, update } from "claude-code"
import type { EngineInterface } from "claude-code"

import { withAnswer } from "./answers"
import { NO_QUESTIONS, higherOf, isUnsent } from "./questions"
import type { QuestionList, Typed } from "./types"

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

/**
 * Changes only answers. That is no change of the list, so its time stays as it is, and
 * nobody is told.
 */
export async function changeAnswers(
    $: EngineInterface,
    change: (last: QuestionList) => QuestionList
): Promise<void> {
    await update($, list, change, { lasts: "transcript" })
}

/**
 * The text that a person is typing. It is apart from the list, which the view draws: Claude
 * Code 2.1.299 loses letters when it draws a long list at each of them.
 */
const typing = atom({ plugin: "tcw", key: "typing" } as const, null, {
    shape: "typing-1",
})

const cut = atom({ plugin: "tcw", key: "cut" } as const, null, {
    shape: "cut-1",
})

/** The number of the question that is being typed in, if one is. */
export async function numberTyped(
    $: EngineInterface
): Promise<string | undefined> {
    return (await read($, typing))?.number
}

/** The number of the question whose answer was cut last. */
export async function numberCut($: EngineInterface): Promise<string | null> {
    return read($, cut)
}

/** Ends what is said of a cut answer, once a message was sent and none is left of it. */
export async function forgetCut($: EngineInterface): Promise<void> {
    const number = await read($, cut)
    if (number === null) return
    const { questions } = await read($, list)
    if (!questions.some((one) => one.number === number && isUnsent(one)))
        await update($, cut, () => null)
}

/** What was put in the list for the question that was typed in last. */
let own = { number: "", texts: new Set<string>() }

/** Whether an answer in the list is one that the person has just typed in its field. */
export function isJustTyped(number: string, text: string): boolean {
    return own.number === number && own.texts.has(text)
}

/** The questions whose fields may still show a text that was cut when it was kept. */
const cutFields = new Set<string>()

/**
 * The questions, but for this one, whose fields must be drawn anew to show what was kept of
 * their text. Each is named once for each time that its text was cut.
 */
export function takeCutFields(except: string | null): string[] {
    const taken = [...cutFields].filter((number) => number !== except)
    for (const number of taken) cutFields.delete(number)
    return taken
}

export function hasCutFields(): boolean {
    return cutFields.size > 0
}

let keeping: Promise<void> = Promise.resolve()

/**
 * Does the work on what is being typed one after another. A key pressed later must come
 * later, and who asks for the text to be kept while that is being done must not go on
 * before the list has it.
 */
async function oneByOne(work: () => Promise<void>): Promise<void> {
    keeping = keeping.then(work).catch(() => undefined)
    await keeping
}

/** Puts what is being typed in the list, but not in the file. */
export async function keepTyped($: EngineInterface): Promise<void> {
    await oneByOne(() => putTypedInList($))
}

/** Notes what is being typed, once what was typed for another question is in the list. */
export async function noteTyped(
    $: EngineInterface,
    typed: Typed
): Promise<void> {
    await oneByOne(async () => {
        const last = await numberTyped($)
        if (last !== undefined && last !== typed.number) await putTypedInList($)
        await update($, typing, () => typed)
    })
}

async function putTypedInList($: EngineInterface): Promise<void> {
    if ((await read($, typing)) === null) return
    const now = await $.clock.now()
    // Taken while it is emptied, since a key may have come while the clock was asked.
    const taken: { typed: Typed | null } = { typed: null }
    await update($, typing, (last) => {
        taken.typed = last
        return null
    })
    const { typed } = taken
    if (typed === null) return
    if (own.number !== typed.number)
        own = { number: typed.number, texts: new Set() }
    own.texts.add(typed.text)
    let isCut = false
    await changeAnswers($, (last) => {
        const next = withAnswer(last, typed.number, typed.text, now)
        isCut = next.isCut
        return next.list
    })
    if (isCut) cutFields.add(typed.number)
    else cutFields.delete(typed.number)
    await update($, cut, (last) =>
        isCut ? typed.number : last === typed.number ? null : last
    )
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
