import { describe, expect, test } from "claude-code/testing"

import { byNumber, numbersIn } from "./numbers"

describe("the question numbers a text names", () => {
    const named: [string, string[]][] = [
        ["10.1. Yes 10.2. What would that cost?", ["10.1", "10.2"]],
        ["3.1. Yes to all", ["3.1"]],
        ["Python 3.12 is fine", ["3.12"]],
        ["(3.1) yes, *3.4*: no", ["3.1", "3.4"]],
        ["- 1.2.3 yes\n- 1.2.4: no", ["1.2.3", "1.2.4"]],
        ["10.1.Yes 10.2=no", ["10.1", "10.2"]],
        ["1.1 yes, and again 1.1", ["1.1"]],
        ["yes to 3.1.", ["3.1"]],
        ["3.1 - yes, 3.2–no", ["3.1", "3.2"]],
        ["“3.1” and #3.2", ["3.1", "3.2"]],
    ]
    for (const [text, numbers] of named)
        test(JSON.stringify(text), () => {
            expect(numbersIn(text)).toEqual(numbers)
        })
})

describe("no question number is found in", () => {
    const none = [
        "1. Yes",
        "v4.5",
        "path/3.1/x",
        "3.1%",
        "3.1-3.4",
        "3.1–3.4",
        "3.1-beta",
        "$3.50",
        "x3.1",
        "3.1x",
        "",
    ]
    for (const text of none)
        test(JSON.stringify(text), () => {
            expect(numbersIn(text)).toEqual([])
        })

    test('"4.5.0", which does not name 4.5', () => {
        expect(numbersIn("4.5.0")).not.toContain("4.5")
    })
})

test("a very long run of digits and points is read at once", () => {
    const started = Date.now()
    expect(numbersIn("1.".repeat(50_000) + "1%")).toEqual([])
    expect(Date.now() - started).toBeLessThan(3000)
})

test("numbers are put in order part by part", () => {
    expect(["10.1", "2.10", "2.9", "2.1.5", "2.1"].sort(byNumber)).toEqual([
        "2.1",
        "2.1.5",
        "2.9",
        "2.10",
        "10.1",
    ])
})
