import { expect, test } from "claude-code/testing"

import { cutTo, rowsOfWords } from "./texts"

test("a text is cut by the columns it takes, also with rare Chinese characters", () => {
    expect(cutTo("abcdef", 6)).toBe("abcdef")
    expect(cutTo("abcdefg", 6)).toBe("abcde…")
    // U+20000 and U+30000, the first of the two planes that hold them.
    for (const letter of ["数", "\u{20000}", "\u{30000}"]) {
        expect(cutTo(letter.repeat(3), 6)).toBe(letter.repeat(3))
        expect(cutTo(letter.repeat(4), 6)).toBe(`${letter.repeat(2)}…`)
    }
})

test("the rows of a text are counted by its words", () => {
    const rows: [string, number][] = [
        ["", 1],
        ["one two", 1],
        ["one two t", 1],
        ["one two th", 2],
        ["one\n\ntwo", 3],
        // Two words of six do not fit in one row.
        ["sixsix sixsix sixsix", 3],
        // A word longer than a row, and what follows it.
        ["ninenineninen", 2],
        ["ninenineninen four", 2],
        ["ninenineninen fourfour", 3],
        ["数数数数", 1],
        ["数数数数数", 2],
    ]
    for (const [text, count] of rows)
        expect([text, rowsOfWords(text, 9)]).toEqual([text, count])
})
