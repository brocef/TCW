/**
 * How much text one part holds. Claude Code draws 100,000 characters at once; the
 * rest is for what the pane draws around the text.
 */
export const PART_LENGTH = 90_000

const FENCE = /^ {0,3}(`{3,}|~{3,})(.*)$/

/** A line that opens a code block, and what closes it again. */
type Fence = { opening: string; mark: string }

/** The code block that is open after a line, given the one open before it. */
function fenceAfter(open: Fence | null, line: string): Fence | null {
    const found = FENCE.exec(line)
    if (found === null) return open
    const [, mark = "", rest = ""] = found
    if (open === null) {
        // A backtick after the mark makes it code within a line.
        return mark.startsWith("`") && rest.includes("`")
            ? null
            : { opening: line, mark }
    }
    const isClosing =
        rest.trim() === "" &&
        mark[0] === open.mark[0] &&
        mark.length >= open.mark.length
    return isClosing ? null : open
}

/** The text with a code block it leaves open closed, so nothing after it is code. */
export function withClosedCode(text: string): string {
    let open: Fence | null = null
    for (const line of text.split("\n")) open = fenceAfter(open, line)
    return open === null ? text : `${text}\n${open.mark}`
}

/**
 * Cuts a text into parts of at most `length` characters, each cut after a blank
 * line outside any code block. Put back together, the parts are the text.
 *
 * Where a stretch without such a line is longer than a part, it is cut between two
 * lines, or within one that is itself too long. A code block cut that way is closed
 * at the end of one part and opened again in the next.
 */
export function partsOf(text: string, length = PART_LENGTH): string[] {
    const parts: string[] = []
    let part = ""
    let open: Fence | null = null
    // The length of `part` up to its last blank line outside a code block.
    let blankAt = 0

    const cut = (at: number, fence: Fence | null) => {
        parts.push(
            fence === null
                ? part.slice(0, at)
                : `${part.slice(0, at)}${fence.mark}\n`
        )
        part = (fence === null ? "" : `${fence.opening}\n`) + part.slice(at)
        blankAt = 0
    }

    for (const whole of text.split(/(?<=\n)/)) {
        for (const line of piecesOf(whole, Math.ceil(length / 2))) {
            if (part.length + line.length > length)
                cut(blankAt || part.length, blankAt ? null : open)
            // What is left after a cut at a blank line may still be too long.
            if (part.length + line.length > length) cut(part.length, open)
            part += line
            open = fenceAfter(open, line.replace(/\r?\n$/, ""))
            if (open === null && line.trim() === "") blankAt = part.length
        }
    }
    parts.push(part)
    return parts
}

function piecesOf(line: string, length: number): string[] {
    if (line.length <= length) return [line]
    const pieces: string[] = []
    for (let at = 0; at < line.length; at += length)
        pieces.push(line.slice(at, at + length))
    return pieces
}
