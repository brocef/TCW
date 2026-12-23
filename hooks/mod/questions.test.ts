import { describe, expect, test } from "claude-code/testing"

import type { Added, Asked } from "./questions"
import {
    LARGEST_LIST,
    NO_QUESTIONS,
    addQuestions,
    closeQuestions,
    joinQuestions,
    liveQuestions,
    questionsNamed,
    sizeOf,
    untoldQuestions,
    withTold,
} from "./questions"
import type { QuestionList } from "./types"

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
})
