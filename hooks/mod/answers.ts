import {
    atClosing,
    fitted,
    isLive,
    isUnsent,
    LARGEST_WITH_ANSWERS,
    lengthInList,
    roomForAnswer,
    sizeOf,
    waitingOrUnsent,
} from "./questions"
import type { Answer, Question, QuestionList } from "./types"

/**
 * What a person answers in the view, as plain functions on the list. A function that has
 * nothing to change gives back the same list: nothing then has to be written.
 */

/** The questions in the view's order: open, assumed, and closed with an unsent answer. */
export function questionsToShow(list: QuestionList): Question[] {
    const all = waitingOrUnsent(list)
    return [
        ...all.filter(({ state }) => state === "open"),
        ...all.filter(({ state }) => state === "assumed"),
        ...all.filter((one) => !isLive(one)),
    ]
}

/**
 * The questions with these numbers in this order, closed ones too, and then the others that
 * are to be shown. So no question changes its place while a person types.
 */
export function inKeptOrder(list: QuestionList, rows: string[]): Question[] {
    const kept = rows.flatMap((number) =>
        list.questions.filter((one) => one.number === number)
    )
    const others = questionsToShow(list).filter((one) => !kept.includes(one))
    return [...kept, ...others]
}

/** The questions with an answer that was not sent, in the view's order. */
export function unsentOf(list: QuestionList): Question[] {
    return questionsToShow(list).filter(isUnsent)
}

/** The answers as they go in the prompt, each on a line of its own. */
export function textOf(questions: Question[]): string {
    return questions.map(lineOf).join("\n")
}

function lineOf({ number, answer }: Question): string {
    return `${number}. ${(answer?.text ?? "").trim()}`
}

/** Writes, changes or removes one answer, and says whether it was cut. */
export function withAnswer(
    list: QuestionList,
    number: string,
    text: string,
    now: number
): { list: QuestionList; isCut: boolean } {
    const question = list.questions.find((one) => one.number === number)
    if (question === undefined) return { list, isCut: false }
    const wanted = text.trim() === "" ? "" : text
    const kept = cutTo(wanted, roomForAnswer(list, question))
    const isCut = kept !== wanted
    const { text: last = "", ...rest } = question.answer ?? { at: 0 }
    if (kept === last) return { list, isCut }
    const answer = {
        ...rest,
        at: laterThan(question, now),
        ...(kept === "" ? {} : { text: kept }),
    }
    return { list: withAnswers(list, new Map([[number, answer]])), isCut }
}

/** The start of a text that takes at most `most` characters where it is kept. */
function cutTo(text: string, most: number): string {
    if (lengthInList(text) <= most) return text
    let length = 0
    let kept = ""
    // This goes by whole characters, also those that are written in two.
    for (const character of text) {
        length += lengthInList(character)
        if (length > most) break
        kept += character
    }
    return kept
}

/** A line that starts with a question's number and a point answers the question. */
const ANSWERED = /^[ \t]*(\d+(?:\.\d+)+)\.(?![.\d])/gm

/**
 * The list once a message was sent. Each question that waits and is answered by one of its
 * lines says when, also when nothing was written for it here. What was written stays to be
 * seen when the message did not have it. A closed question only has its answer sent, and
 * then leaves the view.
 */
export function withSent(
    list: QuestionList,
    message: string,
    now: number
): QuestionList {
    const numbers = new Set(
        [...message.matchAll(ANSWERED)].map(([, number]) => number)
    )
    const answers = new Map<string, Answer>()
    for (const one of list.questions) {
        if (!numbers.has(one.number)) continue
        const at = laterThan(one, now)
        if (isLive(one)) {
            const isMissed = isUnsent(one) && !hasLines(message, lineOf(one))
            const missed = isMissed ? { missed: one.answer?.text?.trim() } : {}
            answers.set(one.number, { at, sentAt: at, ...missed })
        } else if (isUnsent(one)) answers.set(one.number, { at })
    }
    return withAnswers(list, answers)
}

/** Whether a text has these lines whole. */
export function hasLines(text: string, lines: string): boolean {
    return `\n${text}\n`.includes(`\n${lines}\n`)
}

/**
 * Takes from another copy of the list each answer that is later than the one here, also one
 * that was sent or removed. `except` is the number of the question that is being typed in.
 *
 * A question closed long ago has no text in one of the two, and is then known by its number
 * alone. When the answers of both do not fit, nothing is taken.
 */
export function joinAnswers(
    into: QuestionList,
    from: QuestionList,
    except?: string
): QuestionList {
    const others = new Map(from.questions.map((one) => [one.number, one]))
    let isChanged = false
    const questions = into.questions.map((one) => {
        const other = others.get(one.number)
        if (other?.answer === undefined || one.number === except) return one
        const isSame =
            one.text === undefined ||
            other.text === undefined ||
            one.text === other.text
        if (!isSame || other.answer.at <= (one.answer?.at ?? 0)) return one
        isChanged = true
        const text = one.text ?? (isUnsent(other) ? other.text : undefined)
        return {
            ...one,
            ...(text === undefined ? {} : { text }),
            answer: isLive(one) ? other.answer : atClosing(other.answer),
        }
    })
    if (!isChanged) return into
    const joined = fitted({ ...into, questions })
    return sizeOf(joined) > LARGEST_WITH_ANSWERS ? into : joined
}

/** A time for a changed answer: later than its last one, even if the clock was set back. */
function laterThan({ answer }: Question, now: number): number {
    return Math.max(now, (answer?.at ?? 0) + 1)
}

/** The list with these answers, by the numbers of their questions. */
function withAnswers(
    list: QuestionList,
    answers: Map<string, Answer>
): QuestionList {
    if (answers.size === 0) return list
    return fitted({
        ...list,
        questions: list.questions.map((one) => {
            const answer = answers.get(one.number)
            return answer === undefined ? one : { ...one, answer }
        }),
    })
}
