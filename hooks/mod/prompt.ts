import type { EngineInterface } from "claude-code"

import { hasLines } from "./answers"

/**
 * What became of a text: it is in the prompt box, Claude Code did not take it, or nothing
 * says whether it did.
 */
export type Put = "in" | "refused" | "unknown"

/**
 * Puts a text in the prompt box, where the person reads it and sends it or not. This is the
 * only code that reads or fills the box, and `scripts/test_mod.py` checks that. So the call
 * must stand in this function itself.
 *
 * What the person wrote there stays. `before` is the text that was put there last: where
 * its lines still stand whole, the new ones take their place, and otherwise they follow on
 * a new line. The box then ends with a line break.
 */
export async function putInPrompt(
    $: EngineInterface,
    text: string,
    before: string
): Promise<Put> {
    let box: string
    try {
        box = (await $.prompt.read()).text
    } catch {
        // Without knowing what is there, nothing is put there.
        return "refused"
    }
    const isThere = before !== "" && hasLines(box, before)
    const start = box === "" || box.endsWith("\n") ? "" : "\n"
    try {
        const { isFilled, refusal } = await $.prompt.fill(
            isThere
                ? {
                      text: withBreak(withLines(box, before, text)),
                      mode: "replace",
                  }
                : { text: start + withBreak(text), mode: "append" }
        )
        if (isFilled) return "in"
        return refusal === "unanswered" ? "unknown" : "refused"
    } catch {
        return "unknown"
    }
}

/**
 * A text that ends with a line break. The prompt has the keyboard as soon as it is filled, so
 * a second or a held 1 is typed there. It then stands on a line of its own, where it would
 * else change the last answer.
 */
function withBreak(text: string): string {
    return text.endsWith("\n") ? text : `${text}\n`
}

/** A text with other lines in place of these, which stand in it whole. */
function withLines(text: string, lines: string, others: string): string {
    // A function, since a text given as it is may have signs that `replace` understands.
    return `\n${text}\n`
        .replace(`\n${lines}\n`, () => `\n${others}\n`)
        .slice(1, -1)
}
