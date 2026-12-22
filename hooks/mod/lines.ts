/**
 * Claude Code's Markdown starts a new line wherever the text has one. A text that
 * was wrapped by hand then breaks twice: at the pane's edge, and where its author
 * wrapped it. Markdown itself reads the lines of a paragraph as one.
 */

/** What the lines before this one leave open. */
type Block =
    /** Nothing: the next line starts something new. */
    | { kind: "none" }
    /** The words of a paragraph or a list item, which the next line may go on. */
    | { kind: "words" }
    /** A quote, a table, HTML or the like, left alone up to a blank line. */
    | { kind: "other" }
    /** Code between fences, `indent` being where the text around it starts. */
    | { kind: "fence"; mark: string; indent: number }
    /** HTML that only this ends, whatever blank lines it has. */
    | { kind: "html"; end: RegExp }

const NONE: Block = { kind: "none" }
const OTHER: Block = { kind: "other" }

const FENCE = /^(`{3,})[^`]*$|^(~{3,})/
const LIST_MARK = /^(?:[-*+]|\d{1,9}[.)])(?=\s|$)/
const HEADING = /^#{1,6}(?:\s|$)/
const RULE = /^(?:(?:-\s*){3,}|(?:\*\s*){3,}|(?:_\s*){3,})$/
const UNDERLINE = /^(?:=+|-+)\s*$/
/** The line under a table's heads: dashes, with a `|` or a `:` among them. */
const TABLE_RULE = /^\s*(?=.*[|:])\|?\s*:?-+:?\s*(?:\|\s*:?-+:?\s*)*\|?\s*$/
/** A quote, a row of a table, HTML, or the address of a link or a footnote. */
const NOT_WORDS = /^(?:>|\||<|\[[^\]]+\]:)/
/** The same where words are right before it: `<id>` then only goes on from them. */
const NOT_MORE_WORDS =
    /^(?:>|\||\[[^\]]+\]:|<[!?]|<\/?(?:address|article|aside|base|basefont|blockquote|body|caption|center|col|colgroup|dd|details|dialog|dir|div|dl|dt|fieldset|figcaption|figure|footer|form|frame|frameset|h[1-6]|head|header|hr|html|iframe|legend|li|link|main|menu|menuitem|meta|nav|noframes|ol|optgroup|option|p|param|pre|script|search|section|style|summary|table|tbody|td|textarea|tfoot|th|thead|title|tr|track|ul)(?:\s|\/?>|$))/i
/** Two spaces, a backslash or a `<br>` at the end are a real line break. */
const LINE_BREAK = /(?: {2}|\\|<br\s*\/?>\s*)$/i

/** HTML that goes on over blank lines, and what ends it. */
const LONG_HTML: [RegExp, RegExp][] = [
    [
        /^<(?:pre|script|style|textarea)\b/i,
        /<\/(?:pre|script|style|textarea)>/i,
    ],
    [/^<!--/, /-->/],
    [/^<\?/, /\?>/],
    [/^<!\[CDATA\[/, /\]\]>/],
]

/**
 * The text with the lines of each paragraph and list item joined by a space. All
 * else stays as it is, and so does whatever might be something else.
 */
export function withJoinedLines(text: string): string {
    const lines = text.split("\n")
    const joined: string[] = []
    let block: Block = { kind: "none" }
    // The lines of words not in `joined` yet: a line under them makes them a heading.
    let run: string[] = []
    // Where the words of each open list item start, the outermost item first.
    let items: number[] = []

    // Keeps a line as it is, and answers what is open after it.
    const add = (line: string, after: Block): Block => {
        joined.push(...joinedRun(run), line)
        run = []
        return after
    }

    for (const [at, line] of lines.entries()) {
        const words = line.trimStart()
        const indent = columnsOf(line.slice(0, line.length - words.length))

        if (block.kind === "fence") {
            // Code that leaves its list item is read in more than one way.
            if (words !== "" && indent < block.indent)
                return [...joined, ...lines.slice(at)].join("\n")
            block = add(line, isEnd(words, indent, block) ? NONE : block)
            continue
        }
        if (block.kind === "html") {
            block = add(line, block.end.test(line) ? OTHER : block)
            continue
        }
        if (words === "") {
            block = add(line, NONE)
            continue
        }

        const isTable = TABLE_RULE.test(lines[at + 1] ?? "")
        const isAfterWords = block.kind === "words"
        if (isAfterWords && !isTable && !startsBlock(words)) {
            run.push(line)
            continue
        }
        if (isAfterWords && UNDERLINE.test(words)) {
            joined.push(...run)
            run = []
            block = add(line, NONE)
            continue
        }

        items = items.filter((start) => start <= indent)
        const container = items.at(-1) ?? 0
        // So far in, it is code, unless words are right before it.
        if (!isAfterWords && indent - container >= 4) {
            block = add(line, block)
            continue
        }
        if (HEADING.test(words) || RULE.test(words)) {
            block = add(line, NONE)
            continue
        }

        const { content, starts, isCode } = contentOf(words, indent)
        items.push(...starts)
        const fence = FENCE.exec(content)
        const mark = fence?.[1] ?? fence?.[2]
        const end = LONG_HTML.find(([start]) => start.test(content))?.[1]
        if (mark !== undefined) {
            block = add(line, {
                kind: "fence",
                mark,
                indent: items.at(-1) ?? 0,
            })
        } else if (end !== undefined && !end.test(content)) {
            block = add(line, { kind: "html", end })
        } else if (content === "" || HEADING.test(content)) {
            block = add(line, NONE)
        } else if (
            isCode ||
            isTable ||
            NOT_WORDS.test(content) ||
            // Only a list item surely ends a quote, a table or HTML.
            (block.kind === "other" && starts.length === 0)
        ) {
            block = add(line, OTHER)
        } else {
            joined.push(...joinedRun(run))
            run = [line]
            block = { kind: "words" }
        }
    }
    return [...joined, ...joinedRun(run)].join("\n")
}

/** Whether a line starts something of its own though words are right before it. */
function startsBlock(words: string): boolean {
    return [LIST_MARK, FENCE, HEADING, RULE, UNDERLINE, NOT_MORE_WORDS].some(
        (one) => one.test(words)
    )
}

function isEnd(
    words: string,
    indent: number,
    fence: { mark: string; indent: number }
): boolean {
    const mark = /^(?:`+|~+)(?=\s*$)/.exec(words)?.[0] ?? ""
    return mark.startsWith(fence.mark) && indent - fence.indent < 4
}

/** What a line holds after its list marks, and where the words of each item start. */
function contentOf(words: string, indent: number) {
    const starts: number[] = []
    let content = words
    let at = indent
    for (;;) {
        const mark = LIST_MARK.exec(content)?.[0]
        if (mark === undefined) return { content, starts, isCode: false }
        const after = content.slice(mark.length)
        content = after.trimStart()
        const space = columnsOf(
            after.slice(0, after.length - content.length),
            at + mark.length
        )
        // After five spaces or more the item starts with code.
        const isCode = content !== "" && space > 4
        at += mark.length + (content === "" || isCode ? 1 : space)
        starts.push(at)
        if (isCode) return { content, starts, isCode }
    }
}

/** How many columns white space takes that starts in column `from`. */
function columnsOf(space: string, from = 0): number {
    let at = from
    for (const one of space) at += one === "\t" ? 4 - (at % 4) : 1
    return at - from
}

function joinedRun(run: string[]): string[] {
    const joined: string[] = []
    for (const line of run) {
        const last = joined.at(-1)
        if (last === undefined || LINE_BREAK.test(last)) joined.push(line)
        else joined.push(`${joined.pop()?.trimEnd()} ${line.trimStart()}`)
    }
    return joined
}
