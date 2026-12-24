import { expect, test } from "claude-code/testing"

import { cutTo } from "./texts"

test("a text is cut by the columns it takes, also with rare Chinese characters", () => {
    expect(cutTo("abcdef", 6)).toBe("abcdef")
    expect(cutTo("abcdefg", 6)).toBe("abcde…")
    // U+20000 and U+30000, the first of the two planes that hold them.
    for (const letter of ["数", "\u{20000}", "\u{30000}"]) {
        expect(cutTo(letter.repeat(3), 6)).toBe(letter.repeat(3))
        expect(cutTo(letter.repeat(4), 6)).toBe(`${letter.repeat(2)}…`)
    }
})
