import { describe, expect, test } from "claude-code/testing"

import { ENTRIES_DRAWN, workListing } from "./lists"
import type { Listing } from "./lists"
import type { ItemList, ListedItem } from "./types"

function item(name: string, more: Partial<ListedItem> = {}): ListedItem {
    const key = /^APP-\d+/.exec(name)?.[0] ?? null
    return {
        id: `app.work/${name}`,
        key,
        title: name.replace(/^APP-\d+-/, "").replace(/-/g, " "),
        stage: "spec",
        address: null,
        priority: "medium",
        tags: [],
        blockedBy: [],
        ...more,
    }
}

const listOf = (...items: ListedItem[]): ItemList => ({
    items,
    readAt: 1,
    problem: null,
})

/** The drawn lines, each group under its title and number, as a person reads them. */
function drawn({ groups }: Listing): string[] {
    return groups.flatMap(({ title, count, entries }) => [
        `${title} · ${count}`,
        ...entries.flatMap(({ lines, depth }) =>
            lines.map((line) => `${"  ".repeat(depth)}${line}`)
        ),
    ])
}

describe("the work list", () => {
    test("has the stages in the order of the lifecycle, and one it does not know last", () => {
        const stages = ["review", "invented", "inbox", "qa", "request", "plan"]
        const list = listOf(
            ...stages.map((stage, at) => item(`APP-${at}-x`, { stage }))
        )
        expect(workListing(list, "").groups.map(({ title }) => title)).toEqual([
            "inbox",
            "request",
            "plan",
            "review",
            "qa",
            "invented",
        ])
    })

    test("has the highest priority first, and keeps the order of equal ones", () => {
        const priorities = [
            "low",
            null,
            "medium",
            "lowest",
            "highest",
            "medium",
            "high",
        ]
        const list = listOf(
            ...priorities.map((priority, at) =>
                item(`APP-${at}-x`, { priority })
            )
        )
        expect(
            workListing(list, "").groups[0]?.entries.map(({ id }) => id)
        ).toEqual([4, 6, 2, 5, 0, 3, 1].map((at) => `app.work/APP-${at}-x`))
    })

    test("gives an item's priority, its tags and only the blockers that are not finished", () => {
        const list = listOf(
            item("APP-1-sort-orders", {
                priority: "high",
                tags: ["cli", "work"],
                blockedBy: [
                    "app.work/APP-2-number-orders",
                    "app.work/APP-3-print-orders",
                    "app.work/2026-01-02-in-files",
                    "other.work/2026-01-03-elsewhere",
                ],
            }),
            item("APP-2-number-orders", { stage: "completed" }),
            item("APP-3-print-orders", { stage: "plan" }),
            item("2026-01-02-in-files", { stage: "plan", title: "In files" })
        )
        expect(drawn(workListing(list, "")).slice(0, 3)).toEqual([
            "spec · 1",
            "APP-1  sort orders",
            "high · cli, work · blocked by APP-3, 2026-01-02-in-files, 2026-01-03-elsewhere",
        ])
    })

    test("shows an item without a key by its title, and nothing where nothing is known", () => {
        const list = listOf(
            item("2026-01-02-in-files", { title: "In\n files", priority: null })
        )
        expect(drawn(workListing(list, ""))).toEqual(["spec · 1", "In files"])
    })

    test("opens each item by its full identifier", () => {
        const [entry] =
            workListing(listOf(item("APP-1-x")), "").groups[0]?.entries ?? []
        expect(entry?.place).toEqual({ kind: "item", id: "app.work/APP-1-x" })
    })

    const MIXED = listOf(
        item("APP-1-sort-orders", { stage: "review", tags: ["skills"] }),
        item("APP-2-number-orders", { stage: "completed" }),
        item("APP-3-print-orders", { stage: "discarded", priority: "low" }),
        item("APP-4-review-skills", { stage: "plan" })
    )

    test("leaves finished items out until something is typed, and counts them", () => {
        const listing = workListing(MIXED, "  ")
        expect(listing.groups.map(({ title }) => title)).toEqual([
            "plan",
            "review",
        ])
        expect(listing).toMatchObject({ matching: 2, total: 4, finished: 2 })
    })

    test("does so too when every item is finished", () => {
        const all = MIXED.items.filter(({ stage }) => /ed$/.test(stage))
        expect(workListing(listOf(...all), "")).toEqual({
            groups: [],
            matching: 0,
            total: 2,
            notDrawn: 0,
            finished: 2,
        })
    })

    for (const [find, ids] of [
        ["NUMBER", ["APP-2-number-orders"]],
        ["completed", ["APP-2-number-orders"]],
        ["review skills", ["APP-4-review-skills", "APP-1-sort-orders"]],
        ["low", ["APP-3-print-orders"]],
        ["app.work/app-1", ["APP-1-sort-orders"]],
        ["orders sort", ["APP-1-sort-orders"]],
        ["orders nothing", []],
    ] as [string, string[]][])
        test(`finds by "${find}" what holds every word`, () => {
            const listing = workListing(MIXED, find)
            const found = listing.groups.flatMap(({ entries }) =>
                entries.map(({ id }) => id)
            )
            expect(found).toEqual(ids.map((id) => `app.work/${id}`))
            expect(listing.matching).toBe(ids.length)
            expect(listing.finished).toBe(0)
        })

    test("finds by a word far into a long title", () => {
        const title = `${"many words ".repeat(60)}needle`
        const list = listOf(item("APP-1-x", { title }), item("APP-2-y"))
        expect(workListing(list, "needle").matching).toBe(1)
    })

    test("draws 100 of 400 that match among 1,000, and counts whole groups", () => {
        const items = Array.from({ length: 1000 }, (_, at) =>
            item(`APP-${at}-x`, {
                title: at < 400 ? "match" : "other",
                stage:
                    at % 4 === 0 ? "plan" : at % 4 === 1 ? "completed" : "qa",
            })
        )
        const listing = workListing(listOf(...items), "match")
        expect(listing.matching).toBe(400)
        expect(listing.notDrawn).toBe(300)
        expect(
            listing.groups.map(({ title, count, entries }) => [
                title,
                count,
                entries.length,
            ])
        ).toEqual([["plan", 100, 100]])
        expect(ENTRIES_DRAWN).toBe(100)
    })
})
