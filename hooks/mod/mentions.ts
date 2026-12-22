import { atom, read, update } from "claude-code"
import type { EngineInterface } from "claude-code"

import type { ItemList, ListedItem } from "./types"

/** An item named in a text, and where its name stands there. */
export type Mention = {
    item: ListedItem
    start: number
    end: number
    isInCode: boolean
}

/** A stretch of a Markdown text: words to read, code, or neither. */
type Stretch = { kind: "words" | "code" | "other"; start: number; end: number }

const FENCE = /^ {0,3}(?:> ?)*(`{3,}|~{3,})/
/** `[words]: address`, with at most a title in quotation marks after it. */
const LINK_ADDRESS_LINE =
    /^ {0,3}(?:> ?)*\[([^[\]\n]+)\]:[ \t]*(?:<[^<>\n]*>|\S+)(?:[ \t]+(?:"[^"\n]*"|'[^'\n]*'|\([^()\n]*\)))?\s*$/

/**
 * What stands in the way of a mention within a line of text, in the order tried:
 * an escaped character, code, a link or an image, an HTML link, code or tag or an
 * address in angle brackets, a web address. Whatever is between them is words.
 */
const NOT_WORDS = new RegExp(
    [
        String.raw`\\[^\w\s]`,
        String.raw`(?<code>(?<!\`)(?<ticks>\`+)(?!\`)[\s\S]*?(?<!\`)\k<ticks>(?!\`))`,
        String.raw`!?\[(?:[^\[\]\\]|\\.|\[[^\[\]]*\])*\](?:\((?:[^()\\]|\\.|\([^()]*\))*\)|\[[^\]]*\])`,
        String.raw`<a\b[\s\S]*?<\/a>`,
        // One by one, since a pattern for any of them is slow when none is closed.
        String.raw`(?<html><code\b[\s\S]*?<\/code>|<pre\b[\s\S]*?<\/pre>|<kbd\b[\s\S]*?<\/kbd>)`,
        String.raw`<[^\s>][^>]*>`,
        String.raw`(?:[a-z][a-z0-9+.-]{0,30}:\/\/|www\.)[^\s<>]*`,
    ].join("|"),
    "gi"
)

/**
 * A run of characters that can be part of a name or of a path. A name counts only
 * when it is the whole run, so `TCW-27` is not found in `TCW-270`, a nested item is
 * not taken for its parent, and a path to an item is not a mention of it.
 */
const RUN = /(?:[\p{L}\p{N}_.~/@-]|\\(?=[\p{L}\p{N}_.~]))+/gu

/** Every known item a Markdown text names, in the order of the text. */
export function mentionsIn(
    text: string,
    items: readonly ListedItem[]
): Mention[] {
    const byName = namesOf(items)
    const found: Mention[] = []
    const { stretches, labels } = stretchesOf(text)
    const links = linksByLabel(text, labels)
    for (const { kind, start, end } of stretches) {
        if (kind === "other") continue
        for (const run of text.slice(start, end).matchAll(RUN)) {
            // Marks of emphasis and the end of a sentence are not of the name.
            const led = /^[_~]*/.exec(run[0])?.[0].length ?? 0
            const bare = run[0].slice(led).replace(/[_~.]+$/, "")
            const [at, name] = byName.has(run[0]) ? [0, run[0]] : [led, bare]
            const item = byName.get(name)
            if (item === undefined) continue
            const from = start + run.index + at
            if (links.some((link) => link.start < from && from < link.end))
                continue
            found.push({
                item,
                start: from,
                end: from + name.length,
                isInCode: kind === "code",
            })
        }
    }
    return found
}

/** Links written as `[words]` alone, whose address stands on a line of its own. */
function linksByLabel(
    text: string,
    labels: ReadonlySet<string>
): { start: number; end: number }[] {
    if (labels.size === 0) return []
    return [...text.matchAll(/\[([^[\]\n]+)\]/g)]
        .filter(([, label = ""]) => labels.has(label.toLowerCase()))
        .map(({ 0: link, index }) => ({
            start: index,
            end: index + link.length,
        }))
}

/** Every name of every item: its key, its folder's name and its full identifier. */
function namesOf(items: readonly ListedItem[]): Map<string, ListedItem> {
    const names = new Map<string, ListedItem>()
    for (const item of items) {
        names.set(item.id.slice(item.id.lastIndexOf("/") + 1), item)
        names.set(item.id, item)
        if (item.key !== null) names.set(item.key, item)
    }
    return names
}

/** The stretches of a text, and the words of the links it gives an address for. */
function stretchesOf(text: string): {
    stretches: Stretch[]
    labels: Set<string>
} {
    const found: Stretch[] = []
    const labels = new Set<string>()
    let fence: string | null = null
    let paragraph: number | null = null
    let isAfterBlank = true
    let isInList = false
    let at = 0

    const endParagraph = (end: number) => {
        if (paragraph !== null) found.push(...stretchesIn(text, paragraph, end))
        paragraph = null
    }
    for (const line of text.split(/(?<=\n)/)) {
        const end = at + line.length
        const mark = FENCE.exec(line)?.[1]
        const isBlank = line.trim() === ""
        if (fence !== null) {
            found.push({ kind: "code", start: at, end })
            const isClosing =
                mark?.startsWith(fence) && /^[\s>]*[`~]+\s*$/.test(line)
            if (isClosing) fence = null
        } else if (mark !== undefined) {
            endParagraph(at)
            found.push({ kind: "code", start: at, end })
            fence = mark
        } else if (isBlank) {
            endParagraph(at)
        } else if (/^(?: {4}|\t)/.test(line) && isAfterBlank && !isInList) {
            // The next line is code too: it is as if this one were blank.
            found.push({ kind: "code", start: at, end })
            at = end
            continue
        } else if (LINK_ADDRESS_LINE.test(line)) {
            labels.add(LINK_ADDRESS_LINE.exec(line)?.[1]?.toLowerCase() ?? "")
            endParagraph(at)
        } else {
            paragraph ??= at
            if (/^ {0,3}(?:[-*+]|\d+[.)])\s/.test(line)) isInList = true
            else if (isAfterBlank && /^\S/.test(line)) isInList = false
        }
        isAfterBlank = isBlank
        at = end
    }
    endParagraph(at)
    const stretches = found.sort((one, other) => one.start - other.start)
    return { stretches, labels }
}

function stretchesIn(text: string, start: number, end: number): Stretch[] {
    const found: Stretch[] = []
    let at = start
    for (const match of text.slice(start, end).matchAll(NOT_WORDS)) {
        const from = start + match.index
        const to = from + match[0].length
        found.push({ kind: "words", start: at, end: from })
        found.push({
            kind:
                (match.groups?.code ?? match.groups?.html) === undefined
                    ? "other"
                    : "code",
            start: from,
            end: to,
        })
        at = to
    }
    found.push({ kind: "words", start: at, end })
    return found
}

/** How many are kept: more than are shown, since some may be discarded later. */
const KEPT = 60

const mentioned = atom(
    { plugin: "tcw", key: "mentioned" } as const,
    [] as string[],
    {
        shape: "mentioned-1",
    }
)

/** Texts of the conversation that came while no list of items was at hand. */
let waiting: string[] = []

/** Keeps a text of the conversation until `countMentions` looks for items in it. */
export function noteText(text: string): void {
    waiting = [...waiting, text].slice(-200)
}

/** Forgets the texts noted, when the conversation they belong to has ended. */
export function forgetTexts(): void {
    waiting = []
}

/** Counts the items named in the texts noted since the last time. */
export async function countMentions(
    $: EngineInterface,
    list: ItemList
): Promise<void> {
    if (list.readAt === null) return
    const texts = waiting
    waiting = []
    const ids = texts.flatMap((text) =>
        mentionsIn(text, list.items).map(({ item }) => item.id)
    )
    if (ids.length === 0) return
    // Kept with the conversation, so it survives resuming and compaction.
    await update(
        $,
        mentioned,
        (last) => latest([...last, ...ids]).slice(-KEPT),
        {
            lasts: "transcript",
        }
    )
}

/** Each once, where it was named last. */
function latest(ids: string[]): string[] {
    return ids.filter((id, at) => ids.lastIndexOf(id) === at)
}

/** The items mentioned in the conversation, the most recent first. */
export async function mentionedItems(
    $: EngineInterface,
    list: ItemList
): Promise<ListedItem[]> {
    const ids = await read($, mentioned)
    return ids
        .map((id) => list.items.find((item) => item.id === id))
        .filter((item) => item !== undefined)
        .reverse()
}
