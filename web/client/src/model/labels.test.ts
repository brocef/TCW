import { describe, expect, test } from "vitest"
import cases from "../../../../tests/fixtures/label-filter-cases.json"
import {
    labelChanges,
    labelPairs,
    labelProblem,
    parseChoice,
    rowMatches,
    type TChoice,
} from "./labels"
import type { TaxonomyItem } from "./types"

/** The cases the web viewer's facet can express: `K=V` only. The Python
 * matcher's test reads the same file (TCW-179 spec D9.4), so a change to the
 * rule in one language and not the other fails a test. */
const SIMPLE = cases.match.filter((c) =>
    c.filter.every((text) => text.includes("=") && !text.includes("!="))
)

function item(
    labels: Record<string, string>,
    entries: Array<Record<string, string>>
): TaxonomyItem {
    return {
        "full-id": "t.taxonomy/x",
        owner: "t",
        labels,
        ...(entries.length
            ? {
                  "labels-by-project": entries.map((entry, index) => ({
                      project: `p${index}`,
                      "full-id": `p${index}.taxonomy/x`,
                      labels: entry,
                  })),
              }
            : {}),
    }
}

function choices(filter: string[]): TChoice[] {
    return filter.map((text) => {
        const at = text.indexOf("=")
        return { key: text.slice(0, at), value: text.slice(at + 1) }
    })
}

describe("label matching, from the shared case file", () => {
    test("the file has cases the facet can express", () => {
        expect(SIMPLE.length).toBeGreaterThanOrEqual(5)
    })

    test.each(SIMPLE)("$filter on $labels keeps: $keep", (c) => {
        expect(
            rowMatches(
                item(
                    c.labels as Record<string, string>,
                    c.entries as Array<Record<string, string>>
                ),
                choices(c.filter)
            )
        ).toBe(c.keep)
    })

    test("no choice keeps everything", () => {
        expect(rowMatches(item({}, []), [])).toBe(true)
    })
})

describe("label pairs and facet text", () => {
    test("every key = value on the items and their projects, sorted", () => {
        expect(
            labelPairs([
                item({ tier: "core", audience: "public" }, []),
                item({ audience: "public" }, [
                    { audience: "public" },
                    { audience: "internal" },
                ]),
                { "full-id": "t.taxonomy/y", owner: "t" },
            ])
        ).toEqual(["audience = internal", "audience = public", "tier = core"])
    })

    test("a facet option reads back as its choice", () => {
        expect(parseChoice("audience = public")).toEqual({
            key: "audience",
            value: "public",
        })
        expect(parseChoice("a = x = y")).toEqual({ key: "a", value: "x = y" })
    })
})

describe("label problems", () => {
    test("a good label has none", () => {
        expect(labelProblem("audience", "public")).toBeNull()
        expect(labelProblem("a1-b2", "x y")).toBeNull()
    })

    test.each([
        ["Bad_Key", "x", "lowercase"],
        ["", "x", "key"],
        ["a", "", "empty"],
        ["a", "x\ny", "line"],
    ])("%s = %s: %s", (key, value, words) => {
        expect(labelProblem(key, value)).toContain(words)
    })
})

describe("label changes", () => {
    test("a key set, changed or removed; a removed one as null", () => {
        expect(labelChanges({ a: "x", b: "y" }, { a: "z", c: "w" })).toEqual({
            a: "z",
            c: "w",
            b: null,
        })
    })

    test("a key named like an object's own property is still removed", () => {
        expect(labelChanges({ constructor: "x", a: "b" }, { a: "b" })).toEqual({
            constructor: null,
        })
        expect(labelChanges({}, { constructor: "x" })).toEqual({
            constructor: "x",
        })
    })
})
