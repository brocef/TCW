import { describe, expect, test } from "claude-code/testing"

import type { Added, Asked } from "./questions"
import {
    LARGEST_LIST,
    LARGEST_WITH_ANSWERS,
    NO_QUESTIONS,
    addQuestions,
    closeQuestions,
    fitted,
    joinQuestions,
    liveQuestions,
    questionsNamed,
    sizeOf,
    untoldQuestions,
    waitingOrUnsent,
    withTold,
} from "./questions"
import type { Answer, QuestionList } from "./types"

const texts = (...all: string[]) => all.map((text) => ({ text }))

/** Adds questions that must be accepted. */
function added(
    list: QuestionList,
    asked: Asked,
    floor: Record<string, number> = {}
): Added {
    const result = addQuestions(list, asked, floor)
    if (result.problem !== null) throw new Error(result.problem)
    return result
}

const numbers = (list: QuestionList) =>
    liveQuestions(list).map(({ number }) => number)

/** The list with these answers, by the numbers of their questions. */
const withAnswers = (
    list: QuestionList,
    answers: Record<string, Answer>
): QuestionList => ({
    ...list,
    questions: list.questions.map((one) => {
        const answer = answers[one.number]
        return answer === undefined ? one : { ...one, answer }
    }),
})

/** Closes them in this order. */
const close = (list: QuestionList, ...numbers: string[]) =>
    closeQuestions(
        list,
        numbers.map((number) => ({ number, as: "answered" }))
    ).list

/** Two questions in group 1, one in 1.3, one in group 2. */
function nested(): QuestionList {
    let { list } = added(NO_QUESTIONS, {
        title: "One",
        questions: texts("A?", "B?"),
    })
    list = added(list, {
        group: "1",
        title: "Inner",
        questions: texts("C?"),
    }).list
    return added(list, { title: "Two", questions: texts("D?") }).list
}

describe("adding questions", () => {
    test("numbers them by their place in nested groups", () => {
        const list = nested()
        expect(numbers(list)).toEqual(["1.1", "1.2", "1.3.1", "2.1"])
        expect(list.titles).toEqual({ 1: "One", 1.3: "Inner", 2: "Two" })
    })

    test("without a group puts them in one called Questions", () => {
        const { list } = added(NO_QUESTIONS, { questions: texts("A?") })
        expect(list.titles).toEqual({ 1: "Questions" })
    })

    test("gives an unused number after one was closed, and changes no other", () => {
        const { list } = closeQuestions(nested(), [
            { number: "1.3.1", as: "answered" },
        ])
        const next = added(list, { group: "1.3", questions: texts("E?") })
        expect(next.numbers).toEqual(["1.3.2"])
        expect(numbers(next.list)).toEqual(["1.1", "1.2", "1.3.2", "2.1"])
    })

    test("in a list older than the highest counts gives no number again", () => {
        const next = added(
            added(NO_QUESTIONS, { title: "One", questions: texts("A?") }).list,
            { group: "1", questions: texts("B?") },
            { "": 3, 1: 4 }
        )
        expect(next.numbers).toEqual(["1.5"])
        expect(
            added(next.list, { title: "New", questions: texts("C?") }).numbers
        ).toEqual(["4.1"])
    })

    test("into a group that is not there is refused, naming those that are", () => {
        const { problem, list } = addQuestions(
            nested(),
            { group: "7", questions: texts("X?") },
            {}
        )
        expect(problem).toBe(
            "There is no group 7. The groups:\n> 1 One\n> 1.3 Inner\n> 2 Two"
        )
        expect(list).toEqual(nested())
        expect(
            addQuestions(
                NO_QUESTIONS,
                { group: "7", questions: texts("X?") },
                {}
            ).problem
        ).toBe("There is no group 7. There are no groups yet.")
    })

    test("without words is refused", () => {
        const before = nested()
        const { problem, list } = addQuestions(
            before,
            { questions: texts("Fine?", " \n ") },
            {}
        )
        expect(problem).toContain("needs its text")
        expect(list).toBe(before)
    })

    test("with an assumption lists them as assumed", () => {
        const { list } = added(NO_QUESTIONS, {
            questions: [{ text: "A?", assumption: "Yes" }, { text: "B?" }],
        })
        expect(list.questions.map(({ state }) => state)).toEqual([
            "assumed",
            "open",
        ])
    })

    test("cuts what is too long, and says so", () => {
        const result = added(NO_QUESTIONS, {
            title: "t".repeat(101),
            askedBy: "n".repeat(101),
            questions: [
                {
                    text: "q".repeat(301),
                    background: "b".repeat(2001),
                    assumption: "a".repeat(501),
                    item: "i".repeat(101),
                },
                {
                    text: "q".repeat(300),
                    background: "b".repeat(2000),
                    assumption: "a".repeat(500),
                    item: "i".repeat(100),
                },
            ],
        })
        const [long, fits] = result.list.questions
        expect(long?.text).toHaveLength(300)
        expect(long?.background).toHaveLength(2000)
        expect(long?.assumption).toHaveLength(500)
        expect(long?.item).toHaveLength(100)
        expect(long?.askedBy).toHaveLength(100)
        expect(result.list.titles["1"]).toHaveLength(100)
        expect(fits?.text).toHaveLength(300)
        expect(result.cut).toEqual([
            "the group's title to 100 characters",
            "asked_by to 100 characters",
            "the text of 1.1 to 300 characters",
            "the background of 1.1 to 2000 characters",
            "the item of 1.1 to 100 characters",
            "the assumption of 1.1 to 500 characters",
        ])
    })

    test("leaves no half of a character where it cuts", () => {
        const { list } = added(NO_QUESTIONS, {
            questions: texts(`${"q".repeat(299)}😀`),
        })
        expect(list.questions[0]?.text).toBe("q".repeat(299))
    })

    test("puts a question on one line, without characters that cannot be drawn", () => {
        const { list } = added(NO_QUESTIONS, {
            questions: [
                { text: " One\r\n two\u001b[31m? ", background: "a\nb\u0007" },
            ],
        })
        expect(list.questions[0]?.text).toBe("One two[31m?")
        expect(list.questions[0]?.background).toBe("a\nb")
    })
})

describe("closing questions", () => {
    test("as assumed keeps them in the list with the assumption until answered", () => {
        const assumed = closeQuestions(nested(), [
            { number: "1.1", as: "assumed", assumption: "Yes" },
        ])
        expect(assumed.problems).toEqual([])
        expect(liveQuestions(assumed.list)[0]).toMatchObject({
            number: "1.1",
            state: "assumed",
            assumption: "Yes",
        })
        const { list } = closeQuestions(assumed.list, [
            { number: "1.1", as: "answered" },
        ])
        expect(numbers(list)).toEqual(["1.2", "1.3.1", "2.1"])
    })

    test("as assumed without words is refused, and the question stays open", () => {
        const { list, problems } = closeQuestions(nested(), [
            { number: "1.1", as: "assumed", assumption: "  " },
            { number: "1.2", as: "withdrawn" },
        ])
        expect(problems).toEqual(["1.1 is still open: say what you assume."])
        expect(liveQuestions(list).map((q) => [q.number, q.state])).toEqual([
            ["1.1", "open"],
            ["1.3.1", "open"],
            ["2.1", "open"],
        ])
    })

    test("that are not there, closed already or closed in no known way changes nothing", () => {
        const { list: once } = closeQuestions(nested(), [
            { number: "1.1", as: "answered" },
        ])
        const { list, problems } = closeQuestions(once, [
            { number: "9.9", as: "answered" },
            { number: "1", as: "answered" },
            { number: "1.1", as: "assumed", assumption: "No" },
            { number: "1.2", as: "done" },
        ])
        expect(list).toEqual(once)
        expect(problems).toEqual([
            "There is no question 9.9.",
            "There is no question 1.",
            "1.1 was closed before, as answered.",
            '1.2 is still open: close it as "answered", "withdrawn" or "assumed".',
        ])
    })

    test("does nothing to one that was withdrawn", () => {
        const { list } = closeQuestions(nested(), [
            { number: "1.1", as: "withdrawn" },
        ])
        const again = closeQuestions(list, [{ number: "1.1", as: "answered" }])
        expect(again.list).toEqual(list)
        expect(again.problems).toEqual(["1.1 was closed before, as withdrawn."])
    })

    test("takes their background at once, and their text once 20 more recent ones are closed", () => {
        let list = added(NO_QUESTIONS, {
            questions: Array.from({ length: 25 }, (_, n) => ({
                text: `Q${n + 1}?`,
                background: "Why",
                item: "APP-1",
            })),
        }).list
        // Closed from the last to the first: the order of closing counts.
        for (let n = 25; n >= 1; n -= 1)
            list = closeQuestions(list, [
                { number: `1.${n}`, as: "answered" },
            ]).list
        expect(list.questions).toHaveLength(25)
        expect(list.questions.every((q) => q.state === "answered")).toBe(true)
        expect(list.questions.some((q) => q.background !== undefined)).toBe(
            false
        )
        const withText = list.questions.filter((q) => q.text !== undefined)
        expect(withText.map((q) => q.text)).toEqual(
            Array.from({ length: 20 }, (_, n) => `Q${n + 1}?`)
        )
        expect(list.questions.at(-1)).toEqual({
            number: "1.25",
            state: "answered",
        })
    })

    test("in one call, the order given is the order of closing", () => {
        const { list } = added(NO_QUESTIONS, {
            questions: Array.from({ length: 21 }, (_, n) => ({
                text: `Q${n + 1}?`,
            })),
        })
        const closed = closeQuestions(
            list,
            Array.from({ length: 21 }, (_, n) => ({
                number: `1.${n + 1}`,
                as: "withdrawn",
            }))
        ).list
        expect(closed.questions[0]).toEqual({
            number: "1.1",
            state: "withdrawn",
        })
        expect(closed.questions[1]?.text).toBe("Q2?")
    })
})

describe("the answer to a question that is closed", () => {
    /** 30 questions, called "Q1?", "Q2?" and so on. */
    const thirty = () =>
        added(NO_QUESTIONS, {
            questions: Array.from({ length: 30 }, (_, n) => ({
                text: `Q${n + 1}?`,
            })),
        }).list
    const later = (first: number, last: number) =>
        Array.from({ length: last - first + 1 }, (_, n) => `1.${first + n}`)

    test("keeps its text and time only when it was not sent", () => {
        const list = withAnswers(thirty(), {
            "1.1": { at: 3, text: "Yes", sentAt: 2, missed: "No" },
            "1.2": { at: 4, sentAt: 4, missed: "No" },
            "1.3": { at: 5 },
            "1.4": { at: 6, text: "  " },
        })
        const { questions } = close(list, "1.1", "1.2", "1.3", "1.4", "1.5")
        expect(questions.slice(0, 5).map(({ answer }) => answer)).toEqual([
            { at: 3, text: "Yes" },
            { at: 4 },
            { at: 5 },
            { at: 6 },
            undefined,
        ])
    })

    test("stays as it is when the question is closed as assumed", () => {
        const answer = { at: 3, text: "Yes", sentAt: 2, missed: "No" }
        const { list } = closeQuestions(
            withAnswers(thirty(), { "1.1": answer }),
            [{ number: "1.1", as: "assumed", assumption: "No" }]
        )
        expect(list.questions[0]?.answer).toEqual(answer)
    })

    test("keeps the question's text for good when it was not sent, and else its time", () => {
        const list = close(
            withAnswers(thirty(), {
                "1.1": { at: 3, text: "Yes" },
                "1.2": { at: 4, sentAt: 4 },
            }),
            ...later(1, 30)
        )
        expect(list.questions.slice(0, 3)).toEqual([
            {
                number: "1.1",
                state: "answered",
                text: "Q1?",
                closed: 1,
                answer: { at: 3, text: "Yes" },
            },
            { number: "1.2", state: "answered", answer: { at: 4 } },
            { number: "1.3", state: "answered" },
        ])
        expect(waitingOrUnsent(list).map(({ number }) => number)).toEqual([
            "1.1",
        ])
    })

    test("is listed after the questions that wait, by number", () => {
        const { questions, ...rest } = thirty()
        const list = close(
            withAnswers(
                { ...rest, questions: questions.reverse() },
                {
                    "1.10": { at: 3, text: "Yes" },
                    "1.2": { at: 4, text: "Yes" },
                    "1.4": { at: 4 },
                }
            ),
            "1.10",
            "1.4",
            "1.2",
            ...later(11, 30)
        )
        expect(waitingOrUnsent(list).map(({ number }) => number)).toEqual([
            "1.1",
            "1.3",
            ...later(5, 9),
            "1.2",
            "1.10",
        ])
    })
})

describe("a list as long as may be kept", () => {
    const full = () => {
        let list: QuestionList = NO_QUESTIONS
        for (;;) {
            const next = addQuestions(
                list,
                {
                    ...(list === NO_QUESTIONS ? {} : { group: "1" }),
                    questions: [
                        { text: "q".repeat(300), background: "b".repeat(2000) },
                    ],
                },
                {}
            )
            if (next.problem !== null) return { list, next }
            list = next.list
        }
    }

    test("takes no new question, and says to ask in the reply", () => {
        const { list, next } = full()
        expect(sizeOf(list)).toBeLessThanOrEqual(LARGEST_LIST)
        expect(sizeOf(list)).toBeGreaterThan(LARGEST_LIST - 3000)
        expect(next.list).toBe(list)
        expect(next.problem).toContain("ask in your reply")
    })

    test("takes assumptions only up to the same length, and every other closing", () => {
        const { list } = full()
        const all = list.questions.map(({ number }) => number)
        const assumed = closeQuestions(
            list,
            all.map((number) => ({
                number,
                as: "assumed",
                assumption: "a".repeat(500),
            }))
        )
        expect(sizeOf(assumed.list)).toBeLessThanOrEqual(LARGEST_LIST)
        expect(assumed.problems.length).toBeGreaterThan(20)
        expect(assumed.problems[0]).toContain("is still open: the list is full")
        const answered = closeQuestions(
            assumed.list,
            all.map((number) => ({ number, as: "answered" }))
        )
        expect(answered.problems).toEqual([])
        expect(liveQuestions(answered.list)).toEqual([])
    })

    test("does the same with 7,900 characters of answers", () => {
        const { list, next } = full()
        const answers = { "1.1": { at: 1, text: "k".repeat(7900) } }
        const answered = withAnswers(list, answers)
        expect(sizeOf(answered)).toBeGreaterThan(LARGEST_LIST)
        expect(answered.questions.length).toBeGreaterThan(2)

        const again = (to: QuestionList, text: string) =>
            addQuestions(to, { group: "1", questions: [{ text }] }, {})
        expect(again(answered, "q".repeat(300)).problem).toBe(
            again(list, "q".repeat(300)).problem
        )
        const [last] = list.questions.slice(-1)
        const shorter = (one: QuestionList) => ({
            ...one,
            questions: one.questions.filter(
                ({ number }) => number !== last?.number
            ),
        })
        expect(again(shorter(answered), "More?").problem).toBe(null)

        const closing = [{ number: "1.2", as: "assumed", assumption: "Yes" }]
        expect(closeQuestions(shorter(answered), closing).problems).toEqual([])

        const joined = joinQuestions(NO_QUESTIONS, shorter(answered), "s1", {})
        expect(joined.problem).toBe(null)
        expect(sizeOf(joined.list)).toBeGreaterThan(LARGEST_LIST)
        expect(next.problem).not.toBe(null)
    })

    test("gives up marks, the oldest first, and then the texts that a message did not have", () => {
        const { list } = full()
        const ofLength = (answers: Record<string, Answer>, spare: number) => {
            const filled = withAnswers(list, answers)
            const [first, ...rest] = filled.questions
            const missing = LARGEST_WITH_ANSWERS + spare - sizeOf(filled)
            return {
                ...filled,
                questions: [
                    { ...first!, text: `${first?.text}${"q".repeat(missing)}` },
                    ...rest,
                ],
            }
        }
        const answers: Record<string, Answer> = {
            "1.2": { at: 1, text: "Yes" },
            "1.3": { at: 2, sentAt: 2, missed: "No" },
            "1.4": { at: 5 },
            "1.5": { at: 3, sentAt: 3 },
            "1.6": { at: 4, sentAt: 4, missed: "Never" },
        }
        const left = (spare: number) =>
            fitted(ofLength(answers, spare)).questions.flatMap(
                ({ number, answer }) => (answer === undefined ? [] : [number])
            )
        const all = ["1.2", "1.3", "1.4", "1.5", "1.6"]
        expect(left(0)).toEqual(all)
        expect(left(1)).toEqual(["1.2", "1.3", "1.4", "1.6"])
        // 1.5 takes 30 characters, with its name and the comma before it, and one more
        // that Claude Code counts.
        const mark = `,"answer":${JSON.stringify(answers["1.5"])}`.length + 1
        expect(left(mark)).toEqual(["1.2", "1.3", "1.4", "1.6"])
        expect(left(mark + 1)).toEqual(["1.2", "1.3", "1.6"])
        expect(left(mark + 20)).toEqual(["1.2", "1.6"])
        expect(left(500)).toEqual(["1.2"])
        const fits = ofLength(answers, 0)
        expect(fitted(fits)).toBe(fits)
    })
})

describe("the questions a text names", () => {
    const list = () =>
        closeQuestions(nested(), [{ number: "1.1", as: "answered" }]).list
    const named = (text: string) =>
        questionsNamed(list(), text).map(({ number }) => number)

    test("are found by number, closed ones included, in the order named", () => {
        expect(named("2.1 yes, 1.1 no, 2.1 again")).toEqual(["2.1", "1.1"])
    })

    test("are those still open or assumed for the number of a group", () => {
        const more = added(nested(), {
            group: "1.3",
            questions: [{ text: "E?", assumption: "Yes" }, { text: "F?" }],
        }).list
        const inner = added(more, {
            group: "1.3",
            title: "Deeper",
            questions: texts("G?"),
        }).list
        const closed = closeQuestions(inner, [
            { number: "1.3.1", as: "answered" },
        ]).list
        expect(
            questionsNamed(closed, "1.3. Yes to all").map((q) => q.number)
        ).toEqual(["1.3.2", "1.3.3", "1.3.4.1"])
    })

    test("are not those of group 1.10, or question 1.12, for the number 1.1", () => {
        let { list } = added(NO_QUESTIONS, {
            title: "One",
            questions: [],
        })
        for (let n = 1; n <= 10; n += 1)
            list = added(list, {
                group: "1",
                title: `T${n}`,
                questions: texts("A?"),
            }).list
        list = added(list, { group: "1", questions: texts("B?", "C?") }).list
        expect(numbers(list)).toContain("1.10.1")
        expect(numbers(list)).toContain("1.12")
        expect(
            questionsNamed(list, "1.1. Yes to all").map((q) => q.number)
        ).toEqual(["1.1.1"])
    })

    test("are none for a number that stands for nothing", () => {
        expect(named("1. Yes, 4.4 and 1.30.1")).toEqual([])
    })
})

describe("a list as long as can be read back, for its answers", () => {
    /** Three questions. The answer to 1.1, which was not sent, takes all that is left. */
    const filled = (answers: Record<string, Answer>) => {
        const { list } = added(NO_QUESTIONS, {
            questions: texts("A?", "B?", "C?"),
        })
        const withText = (text: string) =>
            withAnswers(list, { ...answers, "1.1": { at: 1, text } })
        const room = LARGEST_WITH_ANSWERS - sizeOf(withText(""))
        return withText("k".repeat(room))
    }
    const more = { group: "1", questions: texts("More?") }
    const assumed = [{ number: "1.3", as: "assumed", assumption: "Yes" }]

    test("gives up what a message did not have for each change", () => {
        const missed = "m".repeat(500)
        const list = filled({ "1.2": { at: 2, sentAt: 2, missed } })
        const adding = addQuestions(list, more, {})
        const assuming = closeQuestions(list, assumed)
        const joining = joinQuestions(list, nested(), "s1", {})
        expect(adding.problem).toBe(null)
        expect(assuming.problems).toEqual([])
        expect(joining.problem).toBe(null)
        for (const changed of [
            adding.list,
            assuming.list,
            joining.list,
            close(list, "1.3"),
        ]) {
            expect(changed).not.toBe(list)
            expect(sizeOf(changed)).toBeLessThanOrEqual(LARGEST_WITH_ANSWERS)
            const [first, second] = changed.questions
            expect(first).toEqual(list.questions[0])
            expect(second?.answer).toBe(undefined)
        }
    })

    test("takes nothing more from agents when it has no mark to give up", () => {
        const list = filled({})
        expect(addQuestions(list, more, {}).problem).toContain("is full")
        expect(closeQuestions(list, assumed).problems[0]).toContain("is full")
        expect(joinQuestions(list, nested(), "s1", {}).problem).toContain(
            "too long"
        )
        expect(close(list, "1.3").questions[2]?.state).toBe("answered")
    })
})

describe("questions of another conversation", () => {
    /** 1.1 answered, 1.2 open with a background, 2.1 assumed, 2.2.1 open, 3.1 withdrawn. */
    const earlier = () => {
        let list = NO_QUESTIONS
        const ask = (asked: Asked) => {
            list = addQuestions(list, asked, {}).list
        }
        ask({
            title: "One",
            questions: [{ text: "A?" }, { text: "B?", background: "Why B" }],
        })
        ask({
            title: "Two",
            askedBy: "checker",
            questions: [{ text: "C?", assumption: "Yes" }],
        })
        ask({ group: "2", title: "Inner", questions: [{ text: "D?" }] })
        ask({ title: "Three", questions: [{ text: "E?" }] })
        return closeQuestions(list, [
            { number: "1.1", as: "answered" },
            { number: "3.1", as: "withdrawn" },
        ]).list
    }

    test("keep their numbers and groups where none was given yet", () => {
        const { list, numbers, problem } = joinQuestions(
            NO_QUESTIONS,
            earlier(),
            "s1",
            {}
        )
        expect(problem).toBe(null)
        expect(numbers).toEqual(["1.2", "2.1", "2.2.1"])
        expect(list.questions).toEqual(liveQuestions(earlier()))
        expect(list.titles).toEqual({ "1": "One", "2": "Two", "2.2": "Inner" })
        expect(list.untold).toEqual(numbers)
        expect(list.brought).toEqual(["s1"])
        // The next group and the next question are new ones.
        const next = (asked: Asked) => addQuestions(list, asked, {}).numbers
        expect(next({ questions: [{ text: "x" }] })).toEqual(["4.1"])
        expect(next({ group: "1", questions: [{ text: "x" }] })).toEqual([
            "1.3",
        ])
    })

    test("go after a new group's number where there are some", () => {
        const here = addQuestions(
            NO_QUESTIONS,
            { title: "Mine", questions: [{ text: "Z?" }] },
            {}
        ).list
        const { list, numbers } = joinQuestions(here, earlier(), "s1", {})
        expect(numbers).toEqual(["2.1.2", "2.2.1", "2.2.2.1"])
        expect(list.questions).toEqual([
            ...here.questions,
            { number: "2.1.2", state: "open", text: "B?", background: "Why B" },
            {
                number: "2.2.1",
                state: "assumed",
                text: "C?",
                assumption: "Yes",
                askedBy: "checker",
            },
            { number: "2.2.2.1", state: "open", text: "D?" },
        ])
        expect(list.titles).toEqual({
            "1": "Mine",
            "2": "From an earlier session",
            "2.1": "One",
            "2.2": "Two",
            "2.2.2": "Inner",
        })
        expect(
            addQuestions(list, { group: "2", questions: [{ text: "x" }] }, {})
                .numbers
        ).toEqual(["2.4"])
        expect(
            addQuestions(list, { group: "2.1", questions: [{ text: "x" }] }, {})
                .numbers
        ).toEqual(["2.1.3"])
    })

    test("get new numbers where some were given and then gone back over", () => {
        const { list, numbers } = joinQuestions(NO_QUESTIONS, earlier(), "s1", {
            "": 1,
            "1": 2,
        })
        expect(numbers).toEqual(["2.1.2", "2.2.1", "2.2.2.1"])
        expect(list.counts[""]).toBe(2)
    })

    test("join those that were brought back before", () => {
        const once = joinQuestions(NO_QUESTIONS, earlier(), "s1", {}).list
        const { list, numbers } = joinQuestions(once, earlier(), "s2", {})
        expect(list.brought).toEqual(["s1", "s2"])
        expect(list.untold).toEqual([...(once.untold ?? []), ...numbers])
        expect(new Set(list.untold).size).toBe(6)
    })

    test("stay out where they would make the list too long", () => {
        const long = (count: number) =>
            addQuestions(
                NO_QUESTIONS,
                {
                    questions: Array.from({ length: count }, () => ({
                        text: "x",
                        background: "y".repeat(2000),
                    })),
                },
                {}
            ).list
        const here = long(25)
        const { list, numbers, problem } = joinQuestions(
            here,
            long(25),
            "s1",
            {}
        )
        expect(problem).toContain("too long")
        expect(numbers).toEqual([])
        expect(list).toBe(here)
    })

    test("are marked as told, and stay marked while others are asked and closed", () => {
        const joined = joinQuestions(NO_QUESTIONS, earlier(), "s1", {}).list
        const asked = addQuestions(joined, { questions: [{ text: "x" }] }, {})
        const closed = closeQuestions(asked.list, [
            { number: "1.2", as: "answered" },
        ]).list
        expect(closed.brought).toEqual(["s1"])
        expect(untoldQuestions(closed).map(({ number }) => number)).toEqual([
            "2.1",
            "2.2.1",
        ])
        const half = withTold(closed, ["2.1"])
        expect(untoldQuestions(half).map(({ number }) => number)).toEqual([
            "2.2.1",
        ])
        const told = withTold(half, ["2.2.1", "1.2"])
        expect(told.untold).toBe(undefined)
        expect(told.brought).toEqual(["s1"])
        expect(withTold(told, ["2.1"])).toBe(told)
    })

    test("come with an answer that was not sent, closed ones too, and with nothing of one that was", () => {
        const from = close(
            withAnswers(earlier(), {
                "1.2": { at: 3, text: "Yes", sentAt: 2, missed: "No" },
                "2.1": { at: 4, sentAt: 4, missed: "No" },
                "2.2.1": { at: 5, text: "Later" },
                "3.1": { at: 6 },
            }),
            "2.2.1"
        )
        const joined = joinQuestions(NO_QUESTIONS, from, "s1", {})
        expect(joined.numbers).toEqual(["1.2", "2.1"])
        expect(joined.closed).toEqual(["2.2.1"])
        expect(joined.list.untold).toEqual(["1.2", "2.1"])
        expect(joined.list.questions).toEqual([
            {
                number: "1.2",
                state: "open",
                text: "B?",
                background: "Why B",
                answer: { at: 3, text: "Yes" },
            },
            {
                number: "2.1",
                state: "assumed",
                text: "C?",
                assumption: "Yes",
                askedBy: "checker",
            },
            {
                number: "2.2.1",
                state: "answered",
                text: "D?",
                answer: { at: 5, text: "Later" },
            },
        ])
        expect(joined.list.titles).toEqual({
            "1": "One",
            "2": "Two",
            "2.2": "Inner",
        })
    })

    test("stay out where the answers here and theirs are too long together", () => {
        const from = close(
            withAnswers(nested(), { "1.1": { at: 1, text: "k".repeat(5000) } }),
            "1.1"
        )
        const here = (answer: Answer) =>
            withAnswers(nested(), { "1.2": answer })
        const full = here({ at: 1, text: "m".repeat(4000) })
        const refused = joinQuestions(full, from, "s1", {})
        expect(refused).toEqual({
            list: full,
            numbers: [],
            closed: [],
            problem:
                "Nothing was brought back: your answers that are not sent would be too long together. Send or remove some first.",
        })
        expect(refused.list).toBe(full)

        // 8,000 is what both may take, each with 80 for its times.
        const fits = here({ at: 1, text: "m".repeat(2840) })
        expect(joinQuestions(fits, from, "s1", {}).problem).toBe(null)
        const over = here({ at: 1, text: "m".repeat(2841) })
        expect(joinQuestions(over, from, "s1", {}).problem).not.toBe(null)

        const removed = joinQuestions(here({ at: 2 }), from, "s1", {})
        expect(removed.problem).toBe(null)
        expect(removed.closed).toEqual(["3.1.1"])
        expect(removed.numbers).toEqual(["3.1.2", "3.1.3.1", "3.2.1"])
        // Two terminals can have joined more than 8,000 here. Without an answer that comes
        // along that is no reason to refuse.
        const long = here({ at: 1, text: "m".repeat(10_000) })
        const none = joinQuestions(long, nested(), "s1", {})
        expect(none.problem).toBe(null)
    })

    test("that were closed last there take no text from those closed here", () => {
        const sixty = added(NO_QUESTIONS, {
            questions: Array.from({ length: 60 }, () => ({ text: "There?" })),
        }).list
        const from = close(
            withAnswers(sixty, { "1.60": { at: 1, text: "Yes" } }),
            ...sixty.questions.map(({ number }) => number)
        )
        const here = close(nested(), "1.1")
        const joined = joinQuestions(here, from, "s1", {})
        expect(joined.closed).toEqual(["3.1.60"])
        const after = close(joined.list, "1.2")
        expect(after.questions[0]?.text).toBe("A?")
    })
})
