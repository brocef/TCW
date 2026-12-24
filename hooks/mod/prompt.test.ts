import type { EngineInterface, On } from "claude-code"
import type { Engine } from "claude-code/testing"
import { describe, expect, test } from "claude-code/testing"

import { putInPrompt } from "./prompt"
import { json, machine } from "./testing"

/** The prompt box with a text in it, and the mod's one way to put more there. */
function boxWith(on: On, text = "") {
    const { box } = machine(on, () => json({}))
    box.text = text
    const put = ($: Engine, text: string, before = "") => {
        // The `$` of a test cannot read the box, as that of the mod can.
        const read = async () => ({ text: box.text, cursor: box.text.length })
        const fill = $.prompt.fill
        return putInPrompt(
            { prompt: { read, fill } } as unknown as EngineInterface,
            text,
            before
        )
    }
    return { box, put }
}

const LINES = "1.1. Yes\n1.2. Only finance"

describe("the answers are put in the prompt", () => {
    test("in an empty box, with a line break at the end", async ($, on) => {
        const { box, put } = boxWith(on)
        expect(await put($, LINES)).toBe("in")
        expect(box.text).toBe(`${LINES}\n`)
    })

    test("so that a key pressed once too often changes none of them", async ($, on) => {
        const { box, put } = boxWith(on, "Hello")
        await put($, "1.3. 10")
        // The prompt has the keyboard now, so a second or a held 1 is typed there.
        box.text += "111"
        expect(box.text).toBe("Hello\n1.3. 10\n111")
        await put($, "1.3. 20", "1.3. 10")
        expect(box.text).toBe("Hello\n1.3. 20\n111\n")
        box.text += "1"
        expect(box.text.split("\n")).toContain("1.3. 20")
        expect(box.text.split("\n")).toContain("111")
    })

    for (const text of [
        "Also, thanks.",
        "One.\n\nTwo.",
        "[Pasted text #1 +39 lines]",
        " ",
    ])
        test(`on a new line after ${JSON.stringify(text)}`, async ($, on) => {
            const { box, put } = boxWith(on, text)
            expect(await put($, LINES)).toBe("in")
            expect(box.text).toBe(`${text}\n${LINES}\n`)
        })

    test("on the new line that is there already", async ($, on) => {
        const { box, put } = boxWith(on, "Also, thanks.\n")
        await put($, LINES)
        expect(box.text).toBe(`Also, thanks.\n${LINES}\n`)
    })

    test("in place of those put there before, with the text around them kept", async ($, on) => {
        const { box, put } = boxWith(
            on,
            `[Pasted text #1 +39 lines]\n${LINES}\nThat is all.`
        )
        expect(await put($, "1.1. No", LINES)).toBe("in")
        expect(box.text).toBe(
            "[Pasted text #1 +39 lines]\n1.1. No\nThat is all.\n"
        )
    })

    test("twice without a second copy", async ($, on) => {
        const { box, put } = boxWith(on, "Hello")
        await put($, LINES)
        await put($, LINES, LINES)
        expect(box.text).toBe(`Hello\n${LINES}\n`)
    })

    for (const [name, now] of [
        ["behind one of them", `${LINES} and sales`],
        ["before the first one", `So: ${LINES}`],
        ["in one of them", "1.1. Yes!\n1.2. Only finance"],
        ["between them", "1.1. Yes\n\n1.2. Only finance"],
    ] as const)
        test(`after those put there before when something was typed ${name}`, async ($, on) => {
            const { box, put } = boxWith(on, now)
            await put($, "1.1. No", LINES)
            expect(box.text).toBe(`${now}\n1.1. No\n`)
        })

    test("with their dollar signs", async ($, on) => {
        const { box, put } = boxWith(on, LINES)
        await put($, "1.1. $& and $1, $$", LINES)
        expect(box.text).toBe("1.1. $& and $1, $$\n")
    })
})

describe("the prompt box", () => {
    for (const refusal of ["dialog", "no_composer", "another reason"])
        test(`refuses them (${refusal})`, async ($, on) => {
            const { box, put } = boxWith(on, "Hello")
            box.refusal = refusal
            expect(await put($, LINES)).toBe("refused")
            expect(box.text).toBe("Hello")
        })

    test("does not say whether it took them", async ($, on) => {
        const { box, put } = boxWith(on)
        box.refusal = "unanswered"
        expect(await put($, LINES)).toBe("unknown")
        expect(box.fills).toBe(1)
    })

    test("gives no answer at all", async () => {
        const read = async () => ({ text: "", cursor: 0 })
        const fill = async () => {
            throw new Error("gone")
        }
        const $ = { prompt: { read, fill } } as unknown as EngineInterface
        expect(await putInPrompt($, LINES, "")).toBe("unknown")
    })

    test("cannot be read, and then nothing is put in it", async () => {
        const read = async () => {
            throw new Error("gone")
        }
        let fills = 0
        const fill = async () => {
            fills += 1
            return { isFilled: true }
        }
        const $ = { prompt: { read, fill } } as unknown as EngineInterface
        expect(await putInPrompt($, LINES, "")).toBe("refused")
        expect(fills).toBe(0)
    })
})
