import { describe, expect, test } from "claude-code/testing"

import { PART_LENGTH, partsOf, withClosedCode } from "./parts"

/** Prose, with a code block holding blank lines and a shorter fence after some. */
function longDocument(length: number, codeEvery = 5): string {
    let text = "# Long\n\n"
    for (let n = 1; text.length < length - 60; n += 1) {
        text += `Paragraph ${n}. ${"Some words. ".repeat(30)}\n\n`
        if (n % codeEvery === 0)
            text += `\`\`\`\`md\nblock ${n}\n\n\`\`\`\n\nstill code\n\`\`\`\`\n\n`
    }
    return `${text}The last line.`
}

describe("cutting a long document", () => {
    test("a document of 171,000 characters comes back whole, no code block cut", () => {
        const text = longDocument(171_000)
        expect(text.length).toBeGreaterThan(170_000)
        const parts = partsOf(text)
        expect(parts.length).toBeGreaterThan(1)
        expect(parts.join("")).toBe(text)
        for (const part of parts) {
            expect(part.length).toBeLessThanOrEqual(PART_LENGTH)
            expect(withClosedCode(part)).toBe(part)
        }
        for (const part of parts.slice(0, -1)) expect(part).toEndWith("\n\n")
    })

    test("every cut is right, wherever the limit falls", () => {
        const text = longDocument(6_000, 1)
        for (let length = 500; length < 1_500; length += 7) {
            const parts = partsOf(text, length)
            expect(parts.join("")).toBe(text)
            for (const part of parts) {
                expect(part.length).toBeLessThanOrEqual(length)
                expect(withClosedCode(part)).toBe(part)
            }
        }
    })

    test("a short document is one part, and an empty one too", () => {
        expect(partsOf("One.\n\nTwo.\n")).toEqual(["One.\n\nTwo.\n"])
        expect(partsOf("")).toEqual([""])
    })

    test("a code block longer than a part is closed and opened again", () => {
        const code = Array.from({ length: 40 }, (_, n) => `line ${n}`).join(
            "\n"
        )
        const parts = partsOf(
            `Before.\n\n\`\`\`py\n${code}\n\`\`\`\n\nAfter.`,
            120
        )
        for (const part of parts) {
            expect(part.length).toBeLessThanOrEqual(130)
            expect(withClosedCode(part)).toBe(part)
        }
        const lines = parts.join("").split("\n")
        expect(lines.filter((line) => line.startsWith("line "))).toEqual(
            code.split("\n")
        )
    })

    test("a single line longer than a part is cut, and nothing is lost", () => {
        const text = "x".repeat(1_000)
        const parts = partsOf(text, 300)
        expect(parts.join("")).toBe(text)
        for (const part of parts) expect(part.length).toBeLessThanOrEqual(300)
    })
})

test("a code block left open is closed", () => {
    expect(withClosedCode("a\n```js\nb")).toBe("a\n```js\nb\n```")
    expect(withClosedCode("~~~\n```")).toBe("~~~\n```\n~~~")
    expect(withClosedCode("```a``` is code in a line")).toBe(
        "```a``` is code in a line"
    )
})
