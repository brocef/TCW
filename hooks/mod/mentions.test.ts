import { describe, expect, test } from "claude-code/testing"

import { mentionsIn } from "./mentions"
import type { ListedItem } from "./types"

const item = (id: string, key: string | null): ListedItem => ({
    id,
    key,
    title: `Title of ${id}`,
    stage: "spec",
    address: null,
    priority: null,
    tags: [],
    blockedBy: [],
})
const PARENT = "app.work/TCW-27-parent"
const NESTED = `${PARENT}/TCW-270-nested-item`
const ITEMS = [
    item(PARENT, "TCW-27"),
    item(NESTED, "TCW-270"),
    item("app.work/2026-01-05-in-files", null),
]

/** What was found: the words of the text, and "code" where they were in code. */
function found(text: string): string[] {
    return mentionsIn(text, ITEMS).map(({ start, end, isInCode }) =>
        [text.slice(start, end), ...(isInCode ? ["code"] : [])].join(" ")
    )
}

const CASES: [string, string, string[]][] = [
    ["a key", "See TCW-27 now", ["TCW-27"]],
    [
        "a longer key is not the shorter one",
        "TCW-270, TCW-2700 and XTCW-27",
        ["TCW-270"],
    ],
    ["a folder's name", "In 2026-01-05-in-files, yes", ["2026-01-05-in-files"]],
    ["a nested item's full identifier, once", `Open ${NESTED}.`, [NESTED]],
    ["a parent's full identifier", `Open ${PARENT}.`, [PARENT]],
    ["an unknown name", "UTF-8, TCW-9 and SHA-256", []],
    [
        "the end of a sentence, brackets, a possessive",
        "(TCW-27) TCW-27: TCW-27's TCW-27.",
        ["TCW-27", "TCW-27", "TCW-27", "TCW-27"],
    ],
    [
        "emphasis",
        "**TCW-27** *TCW-27* _TCW-27_ ~~TCW-27~~",
        ["TCW-27", "TCW-27", "TCW-27", "TCW-27"],
    ],
    [
        "a part of a longer word",
        "TCW-27-ish pre-TCW-27 TCW-27.md me@TCW-27",
        [],
    ],
    [
        "a table",
        "| Item | x |\n| - | - |\n| TCW-27 | `TCW-270` |",
        ["TCW-27", "TCW-270 code"],
    ],
    [
        "a file path",
        "docs/work/TCW-27-parent and ./TCW-27 and a\\TCW-27 and TCW-27/spec.md",
        [],
    ],
    [
        "a web address",
        "https://x.example/browse/TCW-27 www.example.com/TCW-27",
        [],
    ],
    [
        "a link's words and address",
        "[TCW-27](https://x.example/TCW-27) then TCW-270",
        ["TCW-270"],
    ],
    [
        "a link with brackets inside",
        "[see [TCW-27] (x)](a(b)TCW-27) TCW-270",
        ["TCW-270"],
    ],
    ["a link by reference", "[TCW-27][1] TCW-270\n\n[1]: TCW-27", ["TCW-270"]],
    [
        "an image and an HTML link",
        '![TCW-27](x) <a href="x">TCW-27</a> <https://TCW-27> TCW-270',
        ["TCW-270"],
    ],
    ["brackets that are no link", "[TCW-27] is open", ["TCW-27"]],
    [
        "code in a line",
        "`TCW-27` and ``a ` TCW-27`` and TCW-270",
        ["TCW-27 code", "TCW-27 code", "TCW-270"],
    ],
    ["a backtick with no partner", "a ` b TCW-27", ["TCW-27"]],
    ["an escaped backtick", "\\`TCW-27\\`", ["TCW-27"]],
    [
        "a code block",
        "```\nTCW-27\n\nTCW-270\n```\nTCW-270",
        ["TCW-27 code", "TCW-270 code", "TCW-270"],
    ],
    [
        "a code block still being written",
        "TCW-270\n~~~sh\nrun TCW-27",
        ["TCW-270", "TCW-27 code"],
    ],
    [
        "a code block in a list",
        "- a\n\n  ```\n  TCW-27\n  ```\n- TCW-270",
        ["TCW-27 code", "TCW-270"],
    ],
    [
        "an indented code block",
        "Run:\n\n    TCW-27\n    TCW-27\n\nTCW-270",
        ["TCW-27 code", "TCW-27 code", "TCW-270"],
    ],
    ["a list item's second paragraph", "1. a\n\n    TCW-27", ["TCW-27"]],
    [
        "a link whose address stands on a later line",
        "[TCW-270] and [see TCW-27 here], TCW-27\n\n[tcw-270]: https://x.example\n[see TCW-27 here]: https://x.example",
        ["TCW-27"],
    ],
    ["brackets that are no link", "[TCW-270]", ["TCW-270"]],
    [
        "an HTML code element",
        "<code>TCW-270</code> TCW-27",
        ["TCW-270 code", "TCW-27"],
    ],
    [
        "a web address straight after another character",
        "+https://x.example/TCW-27 -https://x.example?a=TCW-27 ...https://x.example/TCW-27 1https://x.example/TCW-27 TCW-270",
        ["TCW-270"],
    ],
    [
        "a line that only looks like a link's address",
        "[TCW-27]: Fix the order\n\n[TCW-27] and TCW-270",
        ["TCW-27", "TCW-27", "TCW-270"],
    ],
    [
        "a link whose address is in a quote, or without a space",
        "[TCW-27] [TCW-270]\n\n> [TCW-27]: https://x.example\n\n[TCW-270]:https://x.example",
        [],
    ],
    [
        "a link's address within code",
        "[TCW-27]\n\n```\n[TCW-27]: https://x.example\n```",
        ["TCW-27", "TCW-27 code"],
    ],
    [
        "a paragraph over two lines",
        "a `b\nc` TCW-27\nTCW-270",
        ["TCW-27", "TCW-270"],
    ],
]

describe("a mention is found in", () => {
    for (const [name, text, expected] of CASES)
        test(name, () => {
            expect(found(text)).toEqual(expected)
        })
})

test("a mention of any form is of the item itself", () => {
    const text = `TCW-270 TCW-270-nested-item ${NESTED}`
    expect(mentionsIn(text, ITEMS).map((one) => one.item.id)).toEqual([
        NESTED,
        NESTED,
        NESTED,
    ])
})

// The limits leave room for a busy machine: a pattern that slows down with the
// length of the text takes many times longer.
test("a long text is read quickly", () => {
    const text =
        "Words with `code`, [a link](https://x.example) and TCW-27. ([`*_<\n\n".repeat(
            2_000
        )
    const before = Date.now()
    expect(mentionsIn(text, ITEMS).length).toBeGreaterThan(0)
    expect(Date.now() - before).toBeLessThan(3000)
})

test("a long unbroken run is read quickly", () => {
    const before = Date.now()
    expect(mentionsIn(`${"a1".repeat(50_000)} TCW-27`, ITEMS)).toHaveLength(1)
    expect(Date.now() - before).toBeLessThan(500)
})

test("many tags that are not closed are read quickly", () => {
    const before = Date.now()
    for (const tag of ["a", "code", "pre", "kbd"])
        mentionsIn(`<${tag} `.repeat(10_000), ITEMS)
    expect(Date.now() - before).toBeLessThan(3000)
})
