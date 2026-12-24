import { describe, expect, test } from "claude-code/testing"

import {
    BACK,
    EXPLAIN,
    LATER,
    MORE,
    NOTHING_ASKED,
    isSameChoice,
    isTooLong,
    itemName,
    labelOf,
    messageOf,
    opened,
    rowsOf,
    withPick,
} from "./choices"
import type {
    AskedChoice,
    AskedItem,
    ChoiceOption,
    Choosing,
    ItemList,
    ListedItem,
} from "./types"

const item = (at: number, note: string | null = null): AskedItem => ({
    given: `orders-${at}`,
    id: `app.work/orders-${at}`,
    note,
})
const option = (
    id: string,
    label: string,
    more: Partial<ChoiceOption> = {}
): ChoiceOption => ({
    id,
    label,
    description: `About ${id}.`,
    instruction: `Do ${id}.`,
    own: false,
    ...more,
})
const KEEP = option("keep", "Leave it as it is", { own: true })
const RECOMMEND = option("recommend", "Do what the audit recommends")
const DISCARD = option("discard", "Discard it")
const DISCUSS = option("discuss", "Talk about it first")

const AUDIT: AskedChoice = {
    choice: "settle-audit",
    question: "What should be done about the audit's advice?",
    items: [item(1), item(2, "Discard: done in orders-1"), item(3)],
    options: [KEEP, RECOMMEND, DISCARD, DISCUSS],
}
/** The view of a choice, with these differences. */
const view = (more: Partial<Choosing> = {}): Choosing => ({
    ...NOTHING_ASKED,
    shown: AUDIT,
    answers: AUDIT.items.map(() => null),
    ...more,
})
const listOf = (...items: Partial<ListedItem>[]): ItemList => ({
    items: items.map((one) => ({
        id: "",
        key: null,
        title: "",
        stage: "spec",
        address: null,
        priority: null,
        tags: [],
        blockedBy: [],
        ...one,
    })),
    readAt: 1,
    problem: null,
})
const NO_ITEMS = listOf()
const KEYS = listOf(
    { id: "app.work/orders-1", key: "APP-1", title: "Orders" },
    { id: "app.work/orders-2", key: "APP-2", title: "Sort orders" }
)
const asked = (items: AskedItem[], options = AUDIT.options): AskedChoice => ({
    ...AUDIT,
    items,
    options,
})

describe("the message", () => {
    test("names each item, the option in words and its ID, and those without", () => {
        const answers = ["keep", "discard", null]
        expect(messageOf(NO_ITEMS, view({ answers }))).toBe(
            [
                "Answers to the TCW choice settle-audit:",
                "- orders-1: Leave it as it is (keep)",
                "- orders-2: Discard it (discard)",
                "No answer: orders-3",
            ].join("\n")
        )
    })
    test("names an item by its ticket key where it has one", () => {
        const answers = [null, "discuss", null]
        expect(messageOf(KEYS, view({ answers }))).toBe(
            [
                "Answers to the TCW choice settle-audit:",
                "- APP-2: Talk about it first (discuss)",
                "No answer: APP-1, orders-3",
            ].join("\n")
        )
        expect(itemName(KEYS, item(1))).toBe("APP-1")
        expect(itemName(KEYS, item(3))).toBe("orders-3")
    })
    test("is empty without any answer, and has no last line when all have one", () => {
        expect(messageOf(KEYS, view())).toBe("")
        expect(messageOf(KEYS, NOTHING_ASKED)).toBe("")
        const answers = ["keep", "keep", "keep"]
        expect(messageOf(KEYS, view({ answers }))).not.toContain("No answer")
    })
    test("says that the audit's advice is to discard the item", () => {
        const lineOf = (note: string | null, picked = RECOMMEND) =>
            messageOf(
                NO_ITEMS,
                view({
                    shown: asked([item(1, note), item(2)], [picked]),
                    answers: [picked.id, null],
                })
            ).split("\n")[1]
        const plain = "- orders-1: Do what the audit recommends (recommend)"
        expect(lineOf("Discard: done")).toBe(
            "- orders-1: Do what the audit recommends: discard it (recommend)"
        )
        expect(lineOf("Tag: Discard: done")).toBe(plain)
        expect(lineOf(null)).toBe(plain)
        expect(lineOf("Discard: done", { ...RECOMMEND, own: true })).toBe(plain)
        expect(lineOf("Discard: done", KEEP)).toBe(
            "- orders-1: Leave it as it is (keep)"
        )
    })
    test("holds no title and no note, and no sign that cannot be drawn", () => {
        const list = listOf({
            id: "app.work/orders-1",
            key: "APP-1",
            title: "MARKED-TITLE",
        })
        const shown = asked(
            [item(1, "Discard: MARKED-NOTE"), item(2, "MARKED-NOTE")],
            [{ ...KEEP, label: "Leave\u0007 it" }]
        )
        const text = messageOf(list, view({ shown, answers: ["keep", null] }))
        expect(text).toContain("- APP-1: Leave it (keep)")
        expect(text).not.toContain("MARKED")
    })
})

describe("/tcw-choices opens", () => {
    const answered = view({
        answers: ["keep", null, "discard"],
        at: 3,
        page: 1,
        isExplained: true,
        visits: 7,
        put: "the lines",
        putAt: 5,
        said: "in",
    })
    test("the same choice where the person was", () => {
        expect(opened({ ...answered, at: 1 })).toEqual({
            ...answered,
            at: 1,
            page: null,
            isExplained: false,
            visits: 8,
            said: null,
        })
    })
    test("another choice from its beginning, under keys that were not used", () => {
        const next = asked([item(8), item(9)])
        expect(opened({ ...answered, next })).toEqual({
            ...NOTHING_ASKED,
            shown: next,
            answers: [null, null],
            visits: 8,
        })
        // The first one of the conversation too.
        expect(opened({ ...NOTHING_ASKED, next })).toEqual({
            ...NOTHING_ASKED,
            shown: next,
            answers: [null, null],
            visits: 1,
        })
    })
    test("a choice asked again with its answers, also in another order", () => {
        const next = asked([...AUDIT.items].reverse())
        const now = opened({ ...answered, next })
        expect(now.answers).toEqual(["discard", null, "keep"])
        expect(now).toMatchObject({ shown: next, next: null, at: 1 })
        expect(now).toMatchObject({ put: "the lines", putAt: 5, said: null })
    })
    test("one that all have an answer to at its last page", () => {
        const next = asked([...AUDIT.items].reverse())
        const answers = ["keep", "keep", "keep"]
        expect(opened({ ...answered, answers, at: 0, next }).at).toBe(3)
    })
    test("an item with another note, or whose option is gone, without its answer", () => {
        const [one, , three] = AUDIT.items as [AskedItem, AskedItem, AskedItem]
        const answers = ["keep", "keep", "discard"]
        const now = opened({
            ...answered,
            answers,
            next: asked([one, item(2, "Tag: a bug"), three]),
        })
        expect(now).toMatchObject({ answers: ["keep", null, "discard"], at: 1 })
        const without = opened({
            ...answered,
            answers,
            next: asked(AUDIT.items, [RECOMMEND, DISCARD]),
        })
        expect(without).toMatchObject({
            answers: [null, null, "discard"],
            at: 0,
        })
    })
    test("an item whose option now says something else without its answer", () => {
        const answers = ["keep", "keep", "discard"]
        const after = (more: Partial<ChoiceOption>) => {
            const options = AUDIT.options.map((one) =>
                one.id === "keep" ? { ...one, ...more } : one
            )
            const next = asked(AUDIT.items, options)
            return opened({ ...answered, answers, next })
        }
        for (const more of [
            { label: "Close it as not wanted" },
            { description: "It ends." },
            { instruction: "Discard this item." },
            { own: false },
        ])
            expect(after(more)).toMatchObject({
                answers: [null, null, "discard"],
                at: 0,
            })
        expect(after({}).answers).toEqual(answers)
    })
    test("with an answer changed only when it took one away", () => {
        const reversed = asked([...AUDIT.items].reverse())
        const isChanged = (next: AskedChoice, before = false) =>
            opened({ ...answered, isChanged: before, next }).isChanged
        expect(isChanged(reversed)).toBe(false)
        expect(isChanged(reversed, true)).toBe(true)
        // The second item had no answer, so its new note takes none away.
        const [one, two, three] = AUDIT.items as [
            AskedItem,
            AskedItem,
            AskedItem,
        ]
        const noted = (item: AskedItem) => ({ ...item, note: "Tag: a bug" })
        expect(isChanged(asked([one, noted(two), three]))).toBe(false)
        expect(isChanged(asked([noted(one), two, three]))).toBe(true)
        expect(isChanged(asked(AUDIT.items, [KEEP]))).toBe(true)
    })
    test("nothing else when the newer one cannot be shown", () => {
        const now = { ...answered, next: "unreadable" as const }
        expect(opened(now)).toEqual({
            ...now,
            page: null,
            isExplained: false,
            visits: 8,
            said: null,
        })
    })
    test("as another choice what has another name or other items", () => {
        const other = { ...AUDIT, choice: "pick-items" }
        expect(isSameChoice(AUDIT, other)).toBe(false)
        expect(isSameChoice(AUDIT, asked([item(1), item(2)]))).toBe(false)
        const more = asked([...AUDIT.items, item(4)])
        expect(isSameChoice(AUDIT, more)).toBe(false)
        const renamed = AUDIT.items.map((one) => ({ ...one, given: "x" }))
        expect(isSameChoice(AUDIT, asked(renamed.reverse()))).toBe(true)
    })
})

describe("a row", () => {
    const last = view({ at: 1, page: 2, answers: ["keep", "keep", null] })
    const picked = (value: string) => withPick(last, value, 3)
    test("answers and goes on", () => {
        expect(picked("discard")).toEqual({
            ...last,
            answers: ["keep", "discard", null],
            at: 2,
            page: null,
            visits: 1,
            isChanged: true,
        })
    })
    test("takes the answer away and goes on", () => {
        expect(picked(LATER)).toMatchObject({
            answers: ["keep", null, null],
            at: 2,
            page: null,
        })
    })
    test("changes no answer when it is the one that was given", () => {
        expect(picked("keep").isChanged).toBe(false)
        const changed = { ...last, isChanged: true }
        expect(withPick(changed, "keep", 3).isChanged).toBe(true)
        for (const value of [BACK, MORE, EXPLAIN])
            expect(picked(value).isChanged).toBe(false)
    })
    test("goes back, shows more, or explains, and keeps the answers", () => {
        const { answers } = last
        expect(picked(BACK)).toMatchObject({ answers, at: 0, page: null })
        expect(picked(MORE)).toMatchObject({ answers, at: 1, page: 3 })
        expect(picked(EXPLAIN)).toMatchObject({
            answers,
            at: 1,
            isExplained: true,
        })
    })
})

describe("the rows of an item", () => {
    const valuesOf = (choosing: Choosing, room: number) =>
        rowsOf(choosing, room).rows.map(({ value }) => value)
    const ALL = ["keep", "recommend", "discard", "discuss", LATER, EXPLAIN]

    test("are the options, with the project's own marked, and what else can be done", () => {
        const { rows } = rowsOf(view({ at: 1 }), 20)
        expect(rows.map(({ label }) => label)).toEqual([
            "Leave it as it is (this project's)",
            "Do what the audit recommends",
            "Discard it",
            "Talk about it first",
            "No answer now",
            "What these options mean",
            "Go back",
        ])
        expect(valuesOf(view(), 20)).toEqual(ALL)
    })
    test("are all there when they fit below the line, and else end in More", () => {
        const second = view({ at: 1 })
        expect(valuesOf(second, 11)).toEqual([...ALL, BACK])
        expect(valuesOf(second, 8)).toEqual([...ALL, BACK])
        expect(valuesOf(second, 7)).toEqual([...ALL.slice(0, 5), MORE])
        expect(valuesOf(second, 6)).toEqual([...ALL.slice(0, 4), MORE])
        expect(valuesOf({ ...second, page: 1 }, 6)).toEqual([
            ...ALL.slice(4),
            BACK,
            MORE,
        ])
        // The first item has one row less.
        expect(valuesOf(view(), 7)).toEqual(ALL)
    })
    const many = asked(
        AUDIT.items,
        Array.from({ length: 10 }, (_, at) => option(`o${at}`, `Option ${at}`))
    )
    test("are each met once on the way through More, and the first ones again", () => {
        let now = view({ shown: many, at: 1 })
        const met: string[] = []
        const first = valuesOf(now, 6)
        for (let count = 0; count < 4; count += 1) {
            const { rows, next } = rowsOf(now, 6)
            expect(rows.length).toBeLessThanOrEqual(5)
            met.push(...rows.map(({ value }) => value).slice(0, -1))
            now = withPick(now, MORE, next)
        }
        const options = many.options.map(({ id }) => id)
        expect(met).toEqual([...options, LATER, EXPLAIN, BACK])
        expect(valuesOf(now, 6)).toEqual(first)
    })
    test("start at the page with the answer that was given", () => {
        const answers = [null, "o9", null]
        const now = view({ shown: many, at: 1, answers })
        expect(valuesOf(now, 6)).toEqual(["o8", "o9", LATER, EXPLAIN, MORE])
        expect(valuesOf({ ...now, page: 0 }, 6)[0]).toBe("o0")
    })
    test("are there also when the pane was made higher on a later page", () => {
        const now = view({ shown: many, at: 1, page: 3 })
        expect(valuesOf(now, 6)).toEqual([BACK, MORE])
        expect(valuesOf(now, 10)[0]).toBe("o8")
    })
    test("are none on the final page", () => {
        expect(rowsOf(view({ at: 3 }), 20).rows).toEqual([])
    })
})

describe("the line above the rows", () => {
    test("says the place, the item and what it is about", () => {
        const second = view({ at: 1 })
        expect(labelOf(KEYS, second, 80, false)).toBe(
            "2 of 3, APP-2, Discard: done in orders-1"
        )
        expect(labelOf(KEYS, view(), 80, false)).toBe("1 of 3, APP-1, Orders")
        expect(labelOf(NO_ITEMS, view(), 80, false)).toBe("1 of 3, orders-1")
        expect(labelOf(KEYS, second, 80, true)).toBe("2 of 3, APP-2")
        const list = listOf({ id: "app.work/orders-1", title: "One\n two" })
        expect(labelOf(list, view(), 80, false)).toBe(
            "1 of 3, orders-1, One two"
        )
    })
    test("leaves room for the answer that Claude Code writes behind it", () => {
        const shown = asked([item(1, "n".repeat(200)), item(2)])
        const line = labelOf(KEYS, view({ shown }), 80, false)
        expect(line.length).toBe(68)
        expect(line).toMatch(/^1 of 2, APP-1, n+…$/)
    })
    test("tells items with long names apart", () => {
        const long = (end: string, note: string | null) => {
            const name = `2026-12-24-show-the-prices-of-every-order-in-euros-${end}`
            return { given: name, id: `app.work/${name}`, note }
        }
        const items = [
            long("one", "Discard: first note"),
            long("two", "Tag: second note"),
            long("three", null),
        ]
        const list = listOf({ id: items[2]?.id, title: "Third title" })
        const lines = [0, 1, 2].map((at) =>
            labelOf(list, view({ shown: asked(items), at }), 80, false)
        )
        const name = "show-the-prices-of-ever…"
        expect(lines).toEqual([
            `1 of 3, ${name}, Discard: first note`,
            `2 of 3, ${name}, Tag: second note`,
            `3 of 3, ${name}, Third title`,
        ])
    })
    test("cuts a long name further in a narrow pane, so that the note is seen", () => {
        const name = "2026-12-24-item-number-1-of-the-shop"
        const items = [
            { given: name, id: `app.work/${name}`, note: "Discard: done" },
            item(2),
        ]
        const now = view({ shown: asked(items) })
        const lineOf = (columns: number, isAboutAbove = false, list = KEYS) =>
            labelOf(list, now, columns, isAboutAbove)
        expect(lineOf(80)).toBe(
            "1 of 2, item-number-1-of-the-sh…, Discard: done"
        )
        expect(lineOf(45)).toBe("1 of 2, item-number-…, Discard: …")
        // With the note above the line there is room for the name, and a key stays whole.
        expect(lineOf(45, true)).toBe("1 of 2, item-number-1-of-the-sh…")
        const keyed = listOf({ id: items[0]?.id, key: "WAREHOUSE-12345" })
        expect(lineOf(45, false, keyed)).toBe(
            "1 of 2, WAREHOUSE-12345, Discard…"
        )
    })
})

describe("a choice is too long to keep", () => {
    const items = (count: number, note: string | null = null) =>
        Array.from({ length: count }, (_, at) => item(at, note))
    /** A choice whose text has this many characters, one more for each item and option. */
    const ofLength = (length: number, count = 2) => {
        const bare = asked(items(count), [KEEP])
        const taken = JSON.stringify(bare).length + count + 1
        const instruction = KEEP.instruction + "x".repeat(length - taken)
        return asked(bare.items, [{ ...KEEP, instruction }])
    }
    test("with more than 200 items", () => {
        expect(isTooLong(asked(items(200)))).toBe(false)
        expect(isTooLong(asked(items(201)))).toBe(true)
    })
    test("with more than 25,000 characters", () => {
        expect(isTooLong(ofLength(25_000))).toBe(false)
        expect(isTooLong(ofLength(25_001))).toBe(true)
    })
    test("so that all that is kept is less than Claude Code can keep", () => {
        const shown = ofLength(25_000, 200)
        const ids = shown.items.map(() => "keep")
        const now = view({ shown, next: shown, answers: ids })
        const all = { ...now, put: messageOf(NO_ITEMS, now) }
        const parts = 2 * (200 + 1) + 10
        expect(JSON.stringify(all).length + parts).toBeLessThan(99_000)
    })
})
