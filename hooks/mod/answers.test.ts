import { describe, expect, test } from "claude-code/testing"

import {
    inKeptOrder,
    joinAnswers,
    questionsToShow,
    textOf,
    unsentOf,
    withAnswer,
    withSent,
} from "./answers"
import {
    LARGEST_LIST,
    LARGEST_WITH_ANSWERS,
    NO_QUESTIONS,
    addQuestions,
    closeQuestions,
    joinQuestions,
    sizeOf,
    typedLength,
} from "./questions"
import type { Asked } from "./questions"
import type { Question, QuestionList } from "./types"

/** The list with these questions in a new group. */
function asked(list: QuestionList, questions: Asked["questions"]) {
    const added = addQuestions(list, { questions }, {})
    if (added.problem !== null) throw new Error(added.problem)
    return added.list
}

/** Questions 1.1, 1.2 and so on, called "Q1?", "Q2?" and so on. */
const listOf = (count: number) =>
    asked(
        NO_QUESTIONS,
        Array.from({ length: count }, (_, n) => ({ text: `Q${n + 1}?` }))
    )

/** 160 questions that together take as much as Claude may add. */
function fullList(): QuestionList {
    const list = asked(
        NO_QUESTIONS,
        Array.from({ length: 160 }, () => ({
            text: "z".repeat(80),
            background: "y".repeat(400),
        }))
    )
    const [first, ...rest] = list.questions
    const background = (length: number) => ({
        ...list,
        questions: [{ ...first!, background: "y".repeat(length) }, ...rest],
    })
    return background(LARGEST_LIST - sizeOf(background(0)))
}

const answered = (
    list: QuestionList,
    number: string,
    text: string,
    now: number
) => withAnswer(list, number, text, now).list

const closed = (list: QuestionList, numbers: string[], as = "answered") =>
    closeQuestions(
        list,
        numbers.map((number) => ({ number, as }))
    ).list

/** The numbers 1.`first` to 1.`last`. */
const range = (first: number, last: number) =>
    Array.from({ length: last - first + 1 }, (_, n) => `1.${first + n}`)

const one = (list: QuestionList, number: string): Question => {
    const found = list.questions.find((other) => other.number === number)
    if (found === undefined) throw new Error(`no question ${number}`)
    return found
}

const answerOf = (list: QuestionList, number: string) =>
    one(list, number).answer

/** Each question that has an answer or a mark, with it. */
const answersIn = (list: QuestionList) =>
    Object.fromEntries(
        list.questions.flatMap(({ number, answer }) =>
            answer === undefined ? [] : [[number, answer]]
        )
    )

describe("the questions are shown", () => {
    /** 1.10 and 1.2 open, 1.1 and 1.3 assumed, 1.4 and 1.5 closed, 1.4 with an answer. */
    const mixed = () => {
        let list = listOf(10)
        list = answered(list, "1.4", "Yes", 1)
        list = closed(list, ["1.4", "1.5", ...range(6, 9)])
        return closeQuestions(
            list,
            ["1.3", "1.1"].map((number) => ({
                number,
                as: "assumed",
                assumption: "Yes",
            }))
        ).list
    }
    const numbers = (questions: Question[]) =>
        questions.map(({ number }) => number)

    test("open, assumed, and closed with an answer that was not sent", () => {
        expect(numbers(questionsToShow(mixed()))).toEqual([
            "1.2",
            "1.10",
            "1.1",
            "1.3",
            "1.4",
        ])
    })

    test("in the order kept, closed ones too, and new ones after them", () => {
        const list = asked(closed(listOf(3), ["1.1"]), [{ text: "New?" }])
        expect(numbers(inKeptOrder(list, ["1.2", "1.1", "9.9"]))).toEqual([
            "1.2",
            "1.1",
            "1.3",
            "2.1",
        ])
    })

    test("and those not sent go in the prompt in that order, each on a line", () => {
        let list = answered(mixed(), "1.1", "  No, call it Prices \n", 2)
        list = answered(list, "1.10", "One\n\ntwo", 3)
        list = withSent(answered(list, "1.2", "Yes", 4), "1.2. Yes", 5)
        const unsent = unsentOf(list)
        expect(numbers(unsent)).toEqual(["1.10", "1.1", "1.4"])
        expect(textOf(unsent)).toBe(
            "1.10. One\n\ntwo\n1.1. No, call it Prices\n1.4. Yes"
        )
    })
})

describe("writing an answer", () => {
    test("notes when, and keeps the list's own time", () => {
        const list = { ...listOf(2), changed: 7 }
        const next = answered(list, "1.1", "Yes", 9)
        expect(answersIn(next)).toEqual({ "1.1": { at: 9, text: "Yes" } })
        expect(next.changed).toBe(7)
    })

    test("is later than the last time, though the clock was set back", () => {
        const list = answered(listOf(1), "1.1", "Yes", 9)
        expect(answerOf(answered(list, "1.1", "No", 3), "1.1")).toEqual({
            at: 10,
            text: "No",
        })
    })

    test("with nothing but blanks takes it away and leaves the time", () => {
        const list = answered(listOf(1), "1.1", "Yes", 1)
        expect(answersIn(answered(list, "1.1", " \n", 5))).toEqual({
            "1.1": { at: 5 },
        })
    })

    test("after a message keeps what is known of the message", () => {
        let list = answered(listOf(1), "1.1", "Yes", 1)
        list = withSent(list, "1.1. No", 5)
        expect(answerOf(answered(list, "1.1", "Or no", 8), "1.1")).toEqual({
            at: 8,
            text: "Or no",
            sentAt: 5,
            missed: "Yes",
        })
    })

    test("that changes nothing gives back the same list", () => {
        const list = answered(listOf(2), "1.1", "Yes", 1)
        expect(answered(list, "1.1", "Yes", 5)).toBe(list)
        expect(answered(list, "1.2", "", 5)).toBe(list)
        expect(answered(list, "1.2", " \n ", 5)).toBe(list)
        expect(answered(list, "9.9", "Yes", 5)).toBe(list)
    })
})

describe("what a person types is cut", () => {
    test("to 8,000 characters as they are stored, with 80 for its times", () => {
        const plain = withAnswer(listOf(1), "1.1", "x".repeat(9000), 1)
        expect(plain.isCut).toBe(true)
        expect(answerOf(plain.list, "1.1")?.text).toBe("x".repeat(7920))
        // Each line break takes two characters where it is stored.
        const lines = withAnswer(listOf(1), "1.1", "x\n".repeat(3000), 1)
        expect(answerOf(lines.list, "1.1")?.text).toBe("x\n".repeat(2640))
        const fits = withAnswer(listOf(1), "1.1", "x".repeat(7920), 1)
        expect(fits.isCut).toBe(false)
    })

    test("not inside a character that is written in two", () => {
        const { list } = withAnswer(
            listOf(1),
            "1.1",
            `a${"😀".repeat(4500)}`,
            1
        )
        expect(answerOf(list, "1.1")?.text).toBe(`a${"😀".repeat(3959)}`)
    })

    test("again when it is left as long, which is no change", () => {
        const { list } = withAnswer(listOf(1), "1.1", "x".repeat(9000), 1)
        const again = withAnswer(list, "1.1", "x".repeat(9000), 5)
        expect(again.isCut).toBe(true)
        expect(again.list).toBe(list)
    })

    test("by what the others leave, but not by those that were sent", () => {
        const waiting = answered(listOf(130), "1.130", "y".repeat(920), 1)
        const second = withAnswer(waiting, "1.121", "x".repeat(8000), 2)
        expect(answerOf(second.list, "1.121")?.text?.length).toBe(6920)
        const message = range(1, 120).map((number) => `${number}. Yes`)
        const sent = withSent(listOf(130), message.join("\n"), 5)
        expect(typedLength(sent.questions)).toBe(0)
        expect(withAnswer(sent, "1.121", "x".repeat(7000), 6).isCut).toBe(false)
    })

    test("by a text that a message did not have", () => {
        let list = answered(listOf(2), "1.1", "x".repeat(3000), 1)
        list = withSent(list, "1.1. No", 5)
        expect(typedLength(list.questions)).toBe(3080)
        const next = withAnswer(list, "1.1", "y".repeat(8000), 6)
        expect(answerOf(next.list, "1.1")?.text?.length).toBe(4920)
    })

    test("after joining only where it gets longer than it is", () => {
        let mine = answered(listOf(3), "1.1", "a".repeat(3000), 1)
        mine = answered(mine, "1.3", "c".repeat(1800), 2)
        const theirs = answered(listOf(3), "1.2", "b".repeat(4900), 1)
        const joined = joinAnswers(mine, theirs)
        expect(
            joined.questions.map(({ answer }) => answer?.text?.length)
        ).toEqual([3000, 4900, 1800])
        expect(typedLength(joined.questions)).toBeGreaterThan(8000)

        const other = withAnswer(joined, "1.1", `A${"a".repeat(2999)}`, 9)
        expect(other.isCut).toBe(false)
        expect(answerOf(other.list, "1.1")?.text).toBe(`A${"a".repeat(2999)}`)
        const longer = withAnswer(joined, "1.1", `A${"a".repeat(3000)}`, 9)
        expect(longer.isCut).toBe(true)
        expect(answerOf(longer.list, "1.1")?.text).toBe(`A${"a".repeat(2999)}`)
    })
})

describe("a message", () => {
    const written = () => answered(listOf(12), "1.2", "Only finance", 1)

    for (const message of [
        "What do you mean by 1.2?",
        "version 1.2",
        "1.2 yes",
        "1.2.1. Yes",
        "1.2.. Yes",
        "11.2. Yes",
        "2. Yes",
    ])
        test(`answers nothing with ${JSON.stringify(message)}`, () => {
            const list = written()
            expect(withSent(list, message, 5)).toBe(list)
        })

    test("answers 1.2.1 and not 1.2 with a line that starts with 1.2.1", () => {
        const list = addQuestions(
            listOf(1),
            { group: "1", title: "Inner", questions: [{ text: "Deep?" }] },
            {}
        ).list
        expect(answersIn(withSent(list, "1.2.1. Yes", 5))).toEqual({
            "1.2.1": { at: 5, sentAt: 5 },
        })
    })

    test("answers each question that starts one of its lines, also one with an empty field", () => {
        const sent = withSent(
            written(),
            "Here it is:\n1.2. Only finance\n  1.3. Yes, 1.4. no\n1.12.",
            5
        )
        expect(answersIn(sent)).toEqual({
            "1.2": { at: 5, sentAt: 5 },
            "1.3": { at: 5, sentAt: 5 },
            "1.12": { at: 5, sentAt: 5 },
        })
    })

    test("with a changed line leaves what was written to be seen", () => {
        for (const message of [
            "1.2. Only finance and sales",
            "1.2. Only the\nfinance",
            "see 1.2. Only finance\n1.2. Yes",
        ])
            expect(answerOf(withSent(written(), message, 5), "1.2")).toEqual({
                at: 5,
                sentAt: 5,
                missed: "Only finance",
            })
    })

    test("with all lines of an answer has it whole", () => {
        const list = answered(listOf(2), "1.1", " One\n\ntwo ", 1)
        expect(
            answersIn(withSent(list, "Hello.\n1.1. One\n\ntwo\n1.2. No", 5))
        ).toEqual({
            "1.1": { at: 5, sentAt: 5 },
            "1.2": { at: 5, sentAt: 5 },
        })
    })

    test("that answers again forgets the text the first one did not have", () => {
        const first = withSent(written(), "1.2. No", 5)
        expect(answerOf(withSent(first, "1.2. Yes", 6), "1.2")).toEqual({
            at: 6,
            sentAt: 6,
        })
    })

    test("leaves an answer whose line it does not have", () => {
        const list = answered(written(), "1.3", "Yes", 2)
        expect(answersIn(withSent(list, "1.3. Yes", 5))).toEqual({
            "1.2": { at: 1, text: "Only finance" },
            "1.3": { at: 5, sentAt: 5 },
        })
    })

    test("sends the answer of a closed question, also with its line changed, and leaves other closed ones", () => {
        const list = closed(written(), ["1.2", "1.3"], "withdrawn")
        for (const line of ["1.2. Only finance", "1.2. No"])
            expect(answersIn(withSent(list, `${line}\n1.3. Yes`, 5))).toEqual({
                "1.2": { at: 5 },
            })
        expect(withSent(list, "1.3. Yes", 5)).toBe(list)
    })

    test("that names all questions of a full list leaves one that can be read, and what waits", () => {
        const list = answered(fullList(), "1.1", "k".repeat(7900), 1)
        const message = range(2, 160).map((number) => `${number}. Yes`)
        const sent = withSent(list, message.join("\n"), 5)
        expect(sizeOf(sent)).toBeLessThanOrEqual(LARGEST_WITH_ANSWERS)
        expect(answerOf(sent, "1.1")?.text).toBe("k".repeat(7900))
        // Only as many marks go as have to.
        expect(sizeOf(sent)).toBeGreaterThan(LARGEST_WITH_ANSWERS - 100)
    })
})

test("a list of many questions keeps room for what Claude Code counts for each part of it", () => {
    // It counts one more than there are characters for each question and each answer.
    const counted = (list: QuestionList) =>
        JSON.stringify(list).length +
        list.questions.length +
        list.questions.filter(({ answer }) => answer !== undefined).length
    const list = asked(
        NO_QUESTIONS,
        Array.from({ length: 900 }, (_, n) => ({ text: `Is it day ${n}?` }))
    )
    const all = list.questions.map(({ number }) => `${number}. Yes`)
    const sent = withSent(list, all.join("\n"), 1_798_000_000_000)
    expect(counted(sent)).toBeLessThanOrEqual(LARGEST_WITH_ANSWERS)
    expect(counted(sent)).toBeGreaterThan(LARGEST_WITH_ANSWERS - 100)
})

describe("the answers of two lists are joined", () => {
    test("by time, alike in both directions", () => {
        const both = answered(listOf(5), "1.1", "Old", 1)
        let mine = answered(both, "1.1", "New", 4)
        mine = answered(mine, "1.2", "Mine", 2)
        mine = answered(answered(mine, "1.4", "Gone", 2), "1.4", "", 7)
        let theirs = answered(both, "1.1", "Older", 3)
        theirs = answered(theirs, "1.3", "Theirs", 2)
        theirs = answered(theirs, "1.4", "Kept", 6)
        const joined = {
            "1.1": { at: 4, text: "New" },
            "1.2": { at: 2, text: "Mine" },
            "1.3": { at: 2, text: "Theirs" },
            "1.4": { at: 7 },
        }
        expect(answersIn(joinAnswers(mine, theirs))).toEqual(joined)
        expect(answersIn(joinAnswers(theirs, mine))).toEqual(joined)
    })

    test("and nothing else of the other list comes along", () => {
        const mine = { ...listOf(2), changed: 3 }
        const theirs = closed(
            answered(asked(listOf(2), [{ text: "More?" }]), "1.1", "Yes", 1),
            ["1.2"]
        )
        const joined = joinAnswers(mine, theirs)
        expect(joined).toEqual(answered(mine, "1.1", "Yes", 1))
    })

    test("without a change into the same list", () => {
        const list = answered(listOf(3), "1.1", "Yes", 5)
        expect(joinAnswers(list, listOf(3))).toBe(list)
        expect(joinAnswers(list, answered(listOf(3), "1.1", "No", 4))).toBe(
            list
        )
        // At the same time the list's own answer counts.
        expect(joinAnswers(list, answered(listOf(3), "1.1", "No", 5))).toBe(
            list
        )
    })

    test("but not for another question with the same number", () => {
        const list = asked(NO_QUESTIONS, [{ text: "Another?" }])
        expect(joinAnswers(list, answered(listOf(1), "1.1", "Yes", 5))).toBe(
            list
        )
    })

    test("but not for the question that is being typed in", () => {
        const list = answered(listOf(2), "1.1", "Mine", 1)
        let theirs = answered(listOf(2), "1.1", "Theirs", 5)
        theirs = answered(theirs, "1.2", "Yes", 5)
        expect(answersIn(joinAnswers(list, theirs, "1.1"))).toEqual({
            "1.1": { at: 1, text: "Mine" },
            "1.2": { at: 5, text: "Yes" },
        })
    })

    test("and one that was sent and closed long ago in one of them is not unsent", () => {
        const both = answered(listOf(30), "1.1", "Yes", 1)
        const sent = closed(withSent(both, "1.1. Yes", 5), range(1, 21))
        expect(one(sent, "1.1")).toEqual({
            number: "1.1",
            state: "answered",
            answer: { at: 5 },
        })
        const other = answered(both, "1.30", "No", 9)
        for (const joined of [
            joinAnswers(sent, other),
            joinAnswers(other, sent),
        ])
            expect(answersIn(joined)).toEqual({
                "1.1": { at: 5 },
                "1.30": { at: 9, text: "No" },
            })
    })

    test("and an answer brings the text that the other list dropped, until it is sent", () => {
        const both = listOf(30)
        const old = answered(both, "1.1", "Yes", 3)
        const joined = joinAnswers(closed(both, range(1, 21)), old)
        expect(one(joined, "1.1")).toEqual({
            number: "1.1",
            state: "answered",
            text: "Q1?",
            answer: { at: 3, text: "Yes" },
        })
        const later = closed(withSent(joined, "1.1. Yes", 8), ["1.22"])
        expect(one(later, "1.1")).toEqual({
            number: "1.1",
            state: "answered",
            answer: { at: 8 },
        })
    })

    test("and a mark brings no text", () => {
        const both = listOf(30)
        const sent = withSent(both, "1.1. Yes", 3)
        const joined = joinAnswers(closed(both, range(1, 21)), sent)
        expect(one(joined, "1.1")).toEqual({
            number: "1.1",
            state: "answered",
            answer: { at: 3 },
        })
    })

    test("and a question closed in one of them keeps nothing of a message", () => {
        const list = answered(listOf(2), "1.1", "Yes", 1)
        const missed = withSent(list, "1.1. No", 5)
        expect(
            answersIn(joinAnswers(closed(listOf(2), ["1.1"]), missed))
        ).toEqual({ "1.1": { at: 5 } })
    })

    test("and marks make room for one that was not sent", () => {
        const message = range(2, 160).map((number) => `${number}. Yes`)
        const mine = withSent(fullList(), message.join("\n"), 5)
        const theirs = answered(fullList(), "1.1", "a".repeat(7900), 1)
        const joined = joinAnswers(mine, theirs)
        expect(answerOf(joined, "1.1")?.text).toBe("a".repeat(7900))
        expect(sizeOf(joined)).toBeLessThanOrEqual(LARGEST_WITH_ANSWERS)
    })

    test("not at all where the list would get too long to be read", () => {
        const mine = answered(fullList(), "1.1", "a".repeat(7900), 1)
        const theirs = answered(fullList(), "1.2", "b".repeat(7900), 1)
        expect(joinAnswers(mine, theirs)).toBe(mine)
        expect(joinAnswers(theirs, mine)).toBe(theirs)
    })
})

test("10,000 characters of answers come back whole into an empty list", () => {
    const joined = joinAnswers(
        answered(listOf(2), "1.1", "k".repeat(5000), 1),
        answered(listOf(2), "1.2", "m".repeat(5000), 2)
    )
    const back = joinQuestions(NO_QUESTIONS, joined, "s0", {})
    expect(back.problem).toBe(null)
    expect(
        back.list.questions.map(({ answer }) => answer?.text?.length)
    ).toEqual([5000, 5000])
})

test("random changes in two lists always leave them readable, and join alike", () => {
    let seed = 7
    const below = (limit: number) => {
        seed = (seed * 1_103_515_245 + 12_345) % 2_147_483_648
        return seed % limit
    }
    const change = (list: QuestionList, other: QuestionList, at: number) => {
        const { number } = list.questions[below(list.questions.length)]!
        switch (below(5)) {
            case 0:
                return withSent(
                    list,
                    list.questions
                        .slice(0, below(list.questions.length))
                        .map((question) => `${question.number}. Yes`)
                        .join("\n"),
                    at
                )
            case 1:
                return closed(list, [number])
            case 2:
                return joinAnswers(list, other)
            default:
                return answered(list, number, 'x"'.repeat(below(1500)), at)
        }
    }
    const texts = (list: QuestionList) =>
        list.questions.map(({ number, answer }) => [
            number,
            answer?.at,
            answer?.text,
        ])
    for (let round = 0; round < 24; round += 1) {
        const isFull = round % 3 === 0
        const start = isFull ? fullList() : listOf(40)
        let [mine, theirs] = [start, start]
        for (let at = 1; at < 60; at += 1)
            if (below(2) === 0) mine = change(mine, theirs, at)
            else theirs = change(theirs, mine, at)
        for (const list of [mine, theirs])
            expect(sizeOf(list)).toBeLessThanOrEqual(LARGEST_WITH_ANSWERS)
        if (!isFull)
            expect(texts(joinAnswers(mine, theirs))).toEqual(
                texts(joinAnswers(theirs, mine))
            )
    }
})
