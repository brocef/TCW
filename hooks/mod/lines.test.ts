import { describe, expect, test } from "claude-code/testing"

import { withJoinedLines } from "./lines"
import { partsOf } from "./parts"

describe("lines that Markdown reads as one are joined", () => {
    const joined: [string, string, string][] = [
        ["of a paragraph", "one\ntwo\nthree\n\nfour", "one two three\n\nfour"],
        ["of a list item", "- one\n  two\n- three", "- one two\n- three"],
        ["with no space at their start", "- one\ntwo", "- one two"],
        ["of a numbered item", "10. one\n    two", "10. one two"],
        [
            "of an item in an item",
            "- one\n  two\n    - three\n      four",
            "- one two\n    - three four",
        ],
        [
            "of an item's second paragraph",
            "1. one\n\n   two\n   three",
            "1. one\n\n   two three",
        ],
        [
            "of a second paragraph in an item in an item",
            "- a\n  - b\n\n    one\n    two",
            "- a\n  - b\n\n    one two",
        ],
        [
            "after code in an item in an item",
            "- a\n  - b\n\n    ```\n    c\n    ```\n    one\n    two",
            "- a\n  - b\n\n    ```\n    c\n    ```\n    one two",
        ],
        ["after a heading", "# One\ntwo\nthree", "# One\ntwo three"],
        ["with one space at their end", "one \ntwo", "one two"],
        ["with code across them", "run `tcw\nwork`", "run `tcw work`"],
        ["with a placeholder at their start", "run\n<id> now", "run <id> now"],
        ["with a `#` that makes no heading", "see\n#12", "see #12"],
        [
            "after a list item that follows a quote",
            "> a\n- one\n  two",
            "> a\n- one two",
        ],
    ]
    for (const [name, text, expected] of joined) {
        test(name, () => expect(withJoinedLines(text)).toBe(expected))
    }
})

describe("a text stays as it is", () => {
    const kept: [string, string][] = [
        ["in fenced code", "```sh\none\ntwo\n```"],
        ["in code between longer fences", "````\n```\none\ntwo\n````"],
        ["in code between tildes", "~~~\none\n```\ntwo\n~~~"],
        ["in code right after words", "one\n```\ntwo\nthree\n```"],
        ["in fenced code in an item", "- one\n\n  ```\n  two\n  three\n  ```"],
        ["in code that starts an item", "- ```\n  one\n  two\n  ```"],
        ["in code that is never closed", "```\none\n\ntwo\nthree"],
        ["in indented code", "one\n\n    two\n    three\n\n    four\n    five"],
        ["in indented code in an item", "- one\n\n      two\n      three"],
        ["in an item that starts with code", "-     one\n      two"],
        ["after code that leaves its item", "- ```\none\n```\ntwo\nthree"],
        ["in a table", "| a | b |\n| - | - |\n| c | d |\n| e | f |"],
        ["in a table without outer bars", "a | b\n--|--\nc | d\ne | f"],
        ["in a table right after words", "one\na | b\n--|--\nc | d"],
        ["in headings", "# One\n## Two\n### Three"],
        ["in a heading with a line under it", "One\nTwo\n===\n\nThree\n---"],
        ["at a rule", "one\n***\ntwo\n* * *\nthree"],
        ["in a quote", "> one\n> two\nthree"],
        ["in a quote in an item", "- > one\n  > two"],
        [
            "in HTML",
            "<details>\n<summary>One</summary>\ntwo\nthree\n</details>",
        ],
        ["at HTML right after words", "one\n<div>\ntwo\n</div>"],
        ["in an HTML comment", "<!-- one\n\ntwo\nthree\n-->"],
        ["in preformatted HTML", "<pre>\none\n\ntwo\nthree\n</pre>"],
        ["at link addresses", "[a]: https://a.example\n[b]: https://b.example"],
        ["at footnotes", "[^1]: one\n    two"],
        ["at two spaces, a real line break", "one  \ntwo"],
        ["at a backslash, a real line break", "one\\\ntwo"],
        ["at an HTML line break", "one<br>\ntwo"],
        ["at each new item", "- one\n* two\n+ three\n1. four\n2) five"],
        ["at an item right after words", "one\n- two\n- [ ] three"],
        ["at an empty item", "-\n- one"],
        ["at blank lines", "one\n\n\ntwo\n\n"],
    ]
    for (const [name, text] of kept) {
        test(name, () => expect(withJoinedLines(text)).toBe(text))
    }
})

test("words after code, a quote or a table are joined again", () => {
    for (const first of ["```\na\n```", "> a", "| a |\n| - |", "    a"]) {
        const text = `${first}\n\none\ntwo`
        expect(withJoinedLines(text)).toBe(`${first}\n\none two`)
    }
})

test("a long text joined and cut into parts keeps every word", () => {
    const text =
        "One line\nand its end.\n\n```\na\n\nb\n```\n\n- c\n  d\n\n".repeat(300)
    const parts = partsOf(withJoinedLines(text), 1000)
    expect(parts.length).toBeGreaterThan(5)
    expect(parts.join("").split(/\s+/)).toEqual(text.split(/\s+/))
    for (const part of parts) {
        expect(part.length).toBeLessThanOrEqual(1000)
        expect(part.split("```").length % 2).toBe(1)
    }
})
