import { marked } from "./guidance"
import { byNumber, numbersIn } from "./numbers"
import { clean } from "./texts"
import type { Answer, Question, QuestionList } from "./types"

export const NO_QUESTIONS: QuestionList = {
    counts: {},
    titles: {},
    questions: [],
}

/** The longest list that agents may write. Claude Code allows 100,000 characters. */
export const LARGEST_LIST = 90_000
/**
 * The longest one with its answers. Closing questions, which is never refused, can take a
 * list a little past `LARGEST_LIST`.
 */
export const LARGEST_WITH_ANSWERS = 99_500
/** How much a person may type for all questions together, as it is stored. */
const MOST_TYPED = 8_000
/** What an answer counts beside its texts: more than its times and names ever take. */
const REST_OF_ANSWER = 80
/** How many closed questions keep their text. */
const CLOSED_WITH_TEXT = 20

const LONGEST = {
    text: 300,
    background: 2000,
    assumption: 500,
    title: 100,
    item: 100,
    askedBy: 100,
}

type Counts = Record<string, number>

/** What an agent asks for. The values are as it gave them, so of any length. */
export type Asked = {
    /** The number of a group that is there already. */
    group?: string
    /** The title of a new group. */
    title?: string
    askedBy?: string
    questions: {
        text: string
        background?: string
        item?: string
        assumption?: string
    }[]
}

export type Added = {
    list: QuestionList
    /** The numbers of the new questions. */
    numbers: string[]
    /** What was cut because it was too long, in words. */
    cut: string[]
    /** Why nothing was added, when nothing was. */
    problem: string | null
}

export type Closing = { number: string; as: string; assumption?: string }

export type Closed = { list: QuestionList; problems: string[]; cut: string[] }

/**
 * Adds questions to one group. `floor` holds the highest numbers known to have been
 * given, since going back in a conversation brings back an older list.
 */
export function addQuestions(
    list: QuestionList,
    asked: Asked,
    floor: Counts
): Added {
    const refused = (problem: string): Added => ({
        list,
        numbers: [],
        cut: [],
        problem,
    })
    const cut: string[] = []
    const kept = cutter(cut)
    const counts = higherOf(list.counts, floor)
    const titles = { ...list.titles }
    const numberIn = (group: string) => {
        counts[group] = (counts[group] ?? 0) + 1
        return group === "" ? `${counts[group]}` : `${group}.${counts[group]}`
    }

    let group = asked.group ?? ""
    if (group !== "" && !Object.hasOwn(titles, group)) {
        const all = Object.keys(titles)
            .sort(byNumber)
            .map((number) => `${number} ${titles[number]}`)
        const groups =
            all.length > 0
                ? ["The groups:", ...marked(all)].join("\n")
                : "There are no groups yet."
        return refused(`There is no group ${group}. ${groups}`)
    }
    const title = kept(oneLine(asked.title), "title", "the group's title")
    if (group === "" || title !== "") {
        group = numberIn(group)
        titles[group] = title || "Questions"
    }
    const askedBy = kept(oneLine(asked.askedBy), "askedBy", "asked_by")

    const added: Question[] = []
    for (const one of asked.questions) {
        const number = numberIn(group)
        const text = kept(oneLine(one.text), "text", `the text of ${number}`)
        if (text === "")
            return refused("Nothing was listed: each question needs its text.")
        const background = kept(
            clean(one.background ?? "").trim(),
            "background",
            `the background of ${number}`
        )
        const item = kept(oneLine(one.item), "item", `the item of ${number}`)
        const assumption = kept(
            oneLine(one.assumption),
            "assumption",
            `the assumption of ${number}`
        )
        added.push({
            number,
            state: assumption === "" ? "open" : "assumed",
            text,
            ...(background === "" ? {} : { background }),
            ...(item === "" ? {} : { item }),
            ...(assumption === "" ? {} : { assumption }),
            ...(askedBy === "" ? {} : { askedBy }),
        })
    }
    const longer = fitted({
        ...list,
        counts,
        titles,
        questions: [...list.questions, ...added],
    })
    if (isTooLong(longer))
        return refused(
            "Nothing was listed: the list is full. Close what is settled, or ask in your reply."
        )
    return {
        list: longer,
        numbers: added.map(({ number }) => number),
        cut,
        problem: null,
    }
}

export type Joined = {
    list: QuestionList
    /** The numbers that the questions that wait have in this list. */
    numbers: string[]
    /** Those of the closed ones, which came for an answer that was not sent. */
    closed: string[]
    /** Why none was put in, when none was. */
    problem: string | null
}

/**
 * Puts the questions that still wait in another session's list into this one, and closed
 * ones with an answer that was not sent. They keep their numbers where this conversation
 * never gave one. Otherwise each old number goes after that of one new group, so 1.2
 * becomes 4.1.2. `floor` is as in `addQuestions`.
 */
export function joinQuestions(
    list: QuestionList,
    from: QuestionList,
    session: string,
    floor: Counts
): Joined {
    const refused = (problem: string): Joined => ({
        list,
        numbers: [],
        closed: [],
        problem: `Nothing was brought back: ${problem}`,
    })
    const counts = higherOf(list.counts, floor)
    const titles = { ...list.titles }
    let before = ""
    if (Object.values(counts).some((count) => count > 0)) {
        counts[""] = (counts[""] ?? 0) + 1
        titles[counts[""]] = "From an earlier session"
        before = `${counts[""]}.`
    }
    const joining = waitingOrUnsent(from).map((question) => {
        // Its place in the other list's order of closing would make those closed here old.
        const { answer, closed: _, ...rest } = question
        return {
            ...rest,
            number: before + question.number,
            // This conversation did not get a message that was sent in the other one.
            ...(answer !== undefined && isUnsent(question)
                ? { answer: atClosing(answer) }
                : {}),
        }
    })
    const typed = typedLength(joining)
    // Without an answer here there would be nothing to send or remove.
    if (
        typed > 0 &&
        list.questions.some(isUnsent) &&
        typed + typedLength(list.questions) > MOST_TYPED
    )
        return refused(
            "your answers that are not sent would be too long together. Send or remove some first."
        )
    for (const [group, count] of Object.entries(from.counts))
        counts[(before + group).replace(/\.$/, "")] = count
    for (const [group, title] of Object.entries(from.titles))
        if (
            joining.some(({ number }) =>
                number.startsWith(`${before}${group}.`)
            )
        )
            titles[before + group] = title
    const numbers = joining.filter(isLive).map(({ number }) => number)
    const closed = joining
        .filter((question) => !isLive(question))
        .map(({ number }) => number)
    const joined = fitted({
        ...list,
        counts,
        titles,
        questions: [...list.questions, ...joining],
        brought: [...(list.brought ?? []), session],
        untold: [...(list.untold ?? []), ...numbers],
    })
    if (isTooLong(joined)) return refused("the list would be too long.")
    return { list: joined, numbers, closed, problem: null }
}

/** The questions that wait and that the agent, who cannot see where they come from, must be told. */
export function untoldQuestions(list: QuestionList): Question[] {
    return liveQuestions(list).filter(({ number }) =>
        list.untold?.includes(number)
    )
}

/** The list once the agent has been told of the questions with these numbers. */
export function withTold(list: QuestionList, told: string[]): QuestionList {
    if (list.untold === undefined) return list
    const { untold, ...rest } = list
    const left = untold.filter((number) => !told.includes(number))
    return left.length === 0 ? rest : { ...rest, untold: left }
}

/** Closes questions one by one. One that cannot be closed stays as it is. */
export function closeQuestions(
    list: QuestionList,
    closings: Closing[]
): Closed {
    const problems: string[] = []
    const cut: string[] = []
    const kept = cutter(cut)
    let last = list
    for (const { number, as, assumption } of closings) {
        const question = last.questions.find((one) => one.number === number)
        if (question === undefined) {
            problems.push(`There is no question ${number}.`)
        } else if (!isLive(question)) {
            problems.push(`${number} was closed before, as ${question.state}.`)
        } else if (as === "assumed") {
            const words =
                kept(
                    oneLine(assumption),
                    "assumption",
                    `the assumption of ${number}`
                ) || question.assumption
            if (words === undefined) {
                problems.push(`${number} is still open: say what you assume.`)
                continue
            }
            const next = fitted(
                withQuestion(last, {
                    ...question,
                    state: "assumed",
                    assumption: words,
                })
            )
            if (isTooLong(next)) {
                problems.push(
                    `${number} is still ${question.state}: the list is full. Say what you assume in your reply.`
                )
            } else last = next
        } else if (as === "answered" || as === "withdrawn") {
            const { background: _, answer, ...rest } = question
            const place =
                Math.max(0, ...last.questions.map((one) => one.closed ?? 0)) + 1
            const closed: Question = {
                ...rest,
                state: as,
                closed: place,
                ...(answer === undefined ? {} : { answer: atClosing(answer) }),
            }
            last = fitted(withoutOldTexts(withQuestion(last, closed)))
        } else {
            problems.push(
                `${number} is still ${question.state}: close it as "answered", "withdrawn" or "assumed".`
            )
        }
    }
    return { list: last, problems, cut }
}

/** The questions that wait for the person, by number. */
export function liveQuestions(list: QuestionList): Question[] {
    return list.questions
        .filter(isLive)
        .sort((one, other) => byNumber(one.number, other.number))
}

export function isLive({ state }: Question): boolean {
    return state === "open" || state === "assumed"
}

/** Whether the person wrote an answer to it that no message had yet. */
export function isUnsent({ answer }: Question): boolean {
    return (answer?.text ?? "").trim() !== ""
}

/**
 * The questions that the person still has to do with: those that wait, and then the closed
 * ones with an answer that was not sent, each by number.
 */
export function waitingOrUnsent(list: QuestionList): Question[] {
    const closed = list.questions
        .filter((one) => !isLive(one) && isUnsent(one))
        .sort((one, other) => byNumber(one.number, other.number))
    return [...liveQuestions(list), ...closed]
}

/** What stays of an answer when its question is closed. */
export function atClosing({ at, text }: Answer): Answer {
    return text === undefined || text.trim() === "" ? { at } : { at, text }
}

/**
 * The questions a text names by number, closed ones included. The number of a group
 * stands for the questions in it that still wait for the person.
 */
export function questionsNamed(list: QuestionList, text: string): Question[] {
    const found = numbersIn(text).flatMap((number) => {
        const question = list.questions.find((one) => one.number === number)
        if (question !== undefined) return [question]
        if (!Object.hasOwn(list.titles, number)) return []
        return liveQuestions(list).filter((one) =>
            one.number.startsWith(`${number}.`)
        )
    })
    return [...new Set(found)]
}

/** The higher of two counts, for each group. */
export function higherOf(one: Counts, other: Counts): Counts {
    const highest = { ...one }
    for (const [group, count] of Object.entries(other))
        highest[group] = Math.max(highest[group] ?? 0, count)
    return highest
}

/**
 * How much the list takes of the 100,000 characters that Claude Code keeps. Claude Code
 * 2.1.358 counts one more for each object in it.
 */
export function sizeOf(list: QuestionList): number {
    const answers = list.questions.filter(({ answer }) => answer !== undefined)
    return JSON.stringify(list).length + list.questions.length + answers.length
}

/** How many characters a text takes in the list as it is kept. */
export function lengthInList(text: string): number {
    return JSON.stringify(text).length - 2
}

/** What the answers to these questions count of the 8,000 characters a person may type. */
export function typedLength(questions: Question[]): number {
    let length = 0
    for (const { answer } of questions) {
        const texts = `${answer?.text ?? ""}${answer?.missed ?? ""}`
        if (texts !== "") length += lengthInList(texts) + REST_OF_ANSWER
    }
    return length
}

/**
 * How long the answer to one of the questions may get. It is never less than the length it
 * has: the answers of two terminals can be longer together than a person may type.
 */
export function roomForAnswer(list: QuestionList, question: Question): number {
    const others = list.questions.filter((one) => one !== question)
    const room = Math.max(
        MOST_TYPED - typedLength(others),
        typedLength([question])
    )
    return room - REST_OF_ANSWER - lengthInList(question.answer?.missed ?? "")
}

/**
 * Whether a list is longer than may be kept. The answers do not count towards what agents
 * may write.
 */
function isTooLong(list: QuestionList): boolean {
    const questions = list.questions.map(({ answer: _, ...rest }) => rest)
    return (
        sizeOf({ ...list, questions }) > LARGEST_LIST ||
        sizeOf(list) > LARGEST_WITH_ANSWERS
    )
}

/**
 * The list without as many marks of sent and removed answers, the oldest first, as it is
 * too long to be read back. After them go the texts that a message did not have, and never
 * an answer that was not sent.
 */
export function fitted(list: QuestionList): QuestionList {
    let over = sizeOf(list) - LARGEST_WITH_ANSWERS
    if (over <= 0) return list
    const settled = list.questions.flatMap((one) =>
        one.answer === undefined || isUnsent(one)
            ? []
            : [{ number: one.number, answer: one.answer }]
    )
    settled.sort(
        ({ answer: one }, { answer: other }) =>
            Number(one.missed !== undefined) -
                Number(other.missed !== undefined) || one.at - other.at
    )
    const given = new Set<string>()
    for (const { number, answer } of settled) {
        if (over <= 0) break
        given.add(number)
        // One more, as in `sizeOf`.
        over -= `,"answer":${JSON.stringify(answer)}`.length + 1
    }
    return {
        ...list,
        questions: list.questions.map((one) => {
            if (!given.has(one.number)) return one
            const { answer: _, ...rest } = one
            return rest
        }),
    }
}

function withQuestion(list: QuestionList, changed: Question): QuestionList {
    return {
        ...list,
        questions: list.questions.map((one) =>
            one.number === changed.number ? changed : one
        ),
    }
}

/**
 * Leaves only number, state and the mark of an answer of all but the questions closed last.
 * One without a place in the order of closing counts as closed longest ago. An answer that
 * was not sent keeps its question whole.
 */
function withoutOldTexts(list: QuestionList): QuestionList {
    const latest = Math.max(0, ...list.questions.map((one) => one.closed ?? 0))
    return {
        ...list,
        questions: list.questions.map((one) => {
            const { number, state, closed = 0, answer } = one
            const isOld = closed <= latest - CLOSED_WITH_TEXT
            if (isLive(one) || isUnsent(one) || !isOld) return one
            return {
                number,
                state,
                ...(answer === undefined ? {} : { answer: { at: answer.at } }),
            }
        }),
    }
}

function oneLine(text: string | undefined): string {
    return clean(text ?? "")
        .replace(/\s+/g, " ")
        .trim()
}

/** Cuts a text to the length its kind may have, and notes in `cut` that it did. */
function cutter(cut: string[]) {
    return (text: string, kind: keyof typeof LONGEST, what: string) => {
        if (text.length <= LONGEST[kind]) return text
        cut.push(`${what} to ${LONGEST[kind]} characters`)
        // The first half of a character written in two is not one by itself.
        return text.slice(0, LONGEST[kind]).replace(/[\uD800-\uDBFF]$/, "")
    }
}
