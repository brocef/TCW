import { describe, expect, test } from "claude-code/testing"

import {
    ENTRIES_DRAWN,
    capabilityListing,
    linksTo,
    termAt,
    termListing,
    workListing,
} from "./lists"
import type { Listing } from "./lists"
import type {
    ItemList,
    ListedCapability,
    ListedItem,
    ListedTerm,
    RecordList,
} from "./types"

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

    test("has a title with tabs on one line", () => {
        const list = listOf(item("APP-1-x", { title: "Sort\tby\n\tname" }))
        expect(drawn(workListing(list, ""))[1]).toBe("APP-1  Sort by name")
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

function recordsOf<T>(...rows: T[]): RecordList<T> {
    return { rows, project: "desktop", readAt: 1, problem: null }
}

function term(path: string, more: Partial<ListedTerm> = {}): ListedTerm {
    const owner = more.owner ?? "desktop"
    return {
        id: `${owner}.taxonomy/${path}`,
        name: path.slice(path.lastIndexOf("/") + 1),
        kind: "Vocabulary",
        owner,
        parent: null,
        links: [],
        ...more,
    }
}

describe("the list of terms", () => {
    test("has terms under their kinds, each child after its parent wherever tcw lists it", () => {
        const list = recordsOf(
            term("sort", { kind: "Feature" }),
            term("order/line", { parent: "desktop.taxonomy/order" }),
            term("customer"),
            term("order"),
            term("order/line/price", { parent: "desktop.taxonomy/order/line" }),
            term("other", { kind: "Concept" })
        )
        expect(drawn(termListing(list, ""))).toEqual([
            "Vocabulary · 4",
            "customer",
            "order",
            "  line",
            "    price",
            "Features · 1",
            "sort",
            "Concept · 1",
            "other",
        ])
    })

    /** `desktop` has its own `invoice`; the links and the parent name `shared`'s. */
    const FAMILY = recordsOf(
        term("invoice", { name: "Our invoice" }),
        term("billing", {
            name: "Billing",
            kind: "Feature",
            owner: "shared",
            links: [
                "shared.taxonomy/invoice",
                "desktop.taxonomy/invoice",
                "shared.taxonomy/customer/address",
            ],
        }),
        term("invoice/line", {
            name: "Line",
            owner: "shared",
            parent: "shared.taxonomy/invoice",
        })
    )

    test("takes a link or a parent that names an overridden term for the project's own", () => {
        expect(drawn(termListing(FAMILY, ""))).toEqual([
            "Vocabulary · 2",
            "Our invoice",
            "  Line  from shared",
            "Features · 1",
            "Billing  from shared",
            "links to Our invoice, address",
        ])
        expect(termAt(FAMILY, "shared.taxonomy/invoice")?.id).toBe(
            "desktop.taxonomy/invoice"
        )
        expect(
            linksTo(FAMILY, "desktop.taxonomy/invoice").map(({ id }) => id)
        ).toEqual(["shared.taxonomy/billing"])
    })

    test("names no project where it is not known which one is active", () => {
        const text = drawn(termListing({ ...FAMILY, project: null }, "")).join()
        expect(text).not.toContain("from")
    })

    test("indents a term once for each ancestor that a search leaves", () => {
        const list = recordsOf(
            term("a", { name: "Order" }),
            term("a/b", { name: "Line", parent: "desktop.taxonomy/a" }),
            term("a/b/c", {
                name: "Order price",
                parent: "desktop.taxonomy/a/b",
            })
        )
        expect(drawn(termListing(list, "order"))).toEqual([
            "Vocabulary · 2",
            "Order",
            "  Order price",
        ])
        expect(drawn(termListing(list, "price"))).toEqual([
            "Vocabulary · 1",
            "Order price",
        ])
    })

    test("has a term at the margin whose parent is of the other kind or not listed", () => {
        const list = recordsOf(
            term("sort", { kind: "Feature" }),
            term("sort/key", { parent: "desktop.taxonomy/sort" }),
            term("x/y", { parent: "desktop.taxonomy/x" })
        )
        expect(drawn(termListing(list, ""))).toEqual([
            "Vocabulary · 2",
            "key",
            "y",
            "Features · 1",
            "sort",
        ])
    })

    test("has each term once when parents form a circle", () => {
        const list = recordsOf(
            term("a", { parent: "desktop.taxonomy/b" }),
            term("b", { parent: "desktop.taxonomy/a" }),
            term("c", { parent: "desktop.taxonomy/c" })
        )
        const { matching, groups } = termListing(list, "")
        expect(matching).toBe(3)
        expect(
            groups.flatMap(({ entries }) => entries.map(({ id }) => id)).sort()
        ).toEqual(["a", "b", "c"].map((path) => `desktop.taxonomy/${path}`))
    })

    test("is searched in names, links, kinds, projects and identifiers", () => {
        for (const [find, count] of [
            ["invoice", 3],
            ["our invoice", 2],
            ["features", 1],
            ["from shared", 2],
            ["taxonomy/billing", 1],
        ] as const)
            expect(termListing(FAMILY, find).matching, find).toBe(count)
    })
})

describe("the list of capabilities", () => {
    const capability = (
        path: string,
        status: string | null,
        owner = "desktop"
    ): ListedCapability => ({
        id: `${owner}.capabilities/${path}`,
        name: path.slice(path.lastIndexOf("/") + 1),
        owner,
        status,
    })
    const LIST = recordsOf(
        capability("windows/open", "Partial"),
        capability("orders/print", "Supported", "shared"),
        capability("windows/close/all", "Missing", "shared"),
        capability("orders/sort", null)
    )

    test("has them under the first part of their path, the status first", () => {
        expect(drawn(capabilityListing(LIST, ""))).toEqual([
            "windows · 2",
            "Partial    open",
            "Missing    all  from shared",
            "orders · 2",
            "Supported  print  from shared",
            "no status  sort",
        ])
    })

    test("is searched by status, area and identifier", () => {
        for (const [find, count] of [
            ["partial", 1],
            ["windows", 2],
            ["close/all", 1],
            ["no status", 1],
        ] as const)
            expect(capabilityListing(LIST, find).matching, find).toBe(count)
    })

    test("opens each by its full identifier", () => {
        const [group] = capabilityListing(LIST, "print").groups
        expect(group?.entries[0]?.place).toEqual({
            kind: "capability",
            ref: "shared.capabilities/orders/print",
        })
    })
})
