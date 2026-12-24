import { folderOf, itemNamed } from "./items"
import { withJoinedLines } from "./lines"
import { withClosedCode } from "./parts"
import type {
    ItemCopy,
    ItemList,
    ListPlace,
    Pane,
    Place,
    Question,
    RecordPlace,
} from "./types"

const LONGEST_NAME = 24

/** A place that `drawPane` draws itself. */
type OwnPlace = Exclude<
    Place,
    ListPlace | RecordPlace | { kind: "questions" | "choice" }
>

/** The pane's first line. */
export function titleOf(
    list: ItemList,
    place: OwnPlace,
    copy: ItemCopy | undefined
): string {
    if (place.kind === "picker") return "Items mentioned in this conversation"
    if (place.id === null) return "Progress of work"
    const title = copy?.title ?? itemNamed(list, place.id)?.title ?? place.id
    if (place.kind === "progress") return clean(`Working on: ${title}`)
    return clean(place.kind === "document" ? `${title}: ${place.label}` : title)
}

/** How many questions are open and how many assumed, in words. */
export function countsOf(live: Question[]): string {
    const open = live.filter(({ state }) => state === "open").length
    return `${open} open, ${live.length - open} assumed`
}

/** The line under the title: what the item is, and when that was read. */
export function aboutOf(
    list: ItemList,
    place: OwnPlace,
    copy: ItemCopy | undefined,
    isReading: boolean
): string {
    if (place.kind === "picker") {
        return list.readAt === null
            ? ""
            : `The project's items were read at ${timeOf(list.readAt)}`
    }
    const words =
        copy === undefined
            ? []
            : [
                  copy.key ?? folderOf(copy.id),
                  copy.stage,
                  copy.readAt === null
                      ? "not read yet"
                      : `read at ${timeOf(copy.readAt)}`,
              ]
    return [...words, isReading ? "reading…" : ""]
        .filter((word) => word !== "")
        .join(" · ")
}

/** An item in a list of links: its key, or its folder's name, and its title. */
export function nameOf(list: ItemList, id: string): string {
    const item = itemNamed(list, id)
    if (item === undefined) return folderOf(id)
    return clean(`${item.key ?? folderOf(id)}  ${item.title}`)
}

/** Characters that take two columns of a terminal: those of East Asia, and emoji. */
const WIDE =
    /[\u1100-\u115f\u2e80-\ua4cf\uac00-\ud7a3\uf900-\ufaff\ufe30-\ufe6f\uff00-\uff60\uffe0-\uffe6\u{20000}-\u{3fffd}]|\p{Emoji_Presentation}/u

/** A text on one line of a terminal, ending in "…" where it is longer. */
export function cutTo(text: string, columns: number): string {
    let width = 0
    let kept = ""
    let short = ""
    for (const letter of text) {
        width += WIDE.test(letter) ? 2 : 1
        if (width > columns) return `${short}…`
        kept += letter
        // What stands before the mark, which takes a column itself.
        if (width < columns) short = kept
    }
    return text
}

/** How many rows of this many columns a text takes at least. */
export function rowsOfText(text: string, columns: number): number {
    const lines = text.split("\n")
    return lines.reduce(
        (rows, line) => rows + Math.max(1, Math.ceil(line.length / columns)),
        0
    )
}

/** How many columns of a terminal a text takes. */
function widthOf(text: string): number {
    let width = 0
    for (const letter of text) width += WIDE.test(letter) ? 2 : 1
    return width
}

/** How many rows a text takes where a word that does not fit goes to the next one. */
export function rowsOfWords(text: string, columns: number): number {
    let rows = 0
    for (const line of text.split("\n")) {
        rows += 1
        let used = 0
        for (const word of line.split(" ")) {
            const width = widthOf(word)
            const after = used === 0 ? width : used + 1 + width
            if (after <= columns) {
                used = after
                continue
            }
            if (used > 0) rows += 1
            // A word that is longer than a row goes on in the next.
            const more = Math.max(0, Math.ceil(width / columns) - 1)
            rows += more
            used = width - more * columns
        }
    }
    return rows
}

export function timeOf(at: number): string {
    return new Date(at).toLocaleTimeString([], {
        hour: "2-digit",
        minute: "2-digit",
    })
}

/** A time, with its day when that is not the day of `now`. */
export function momentOf(at: number, now: number): string {
    const isSameDay =
        new Date(at).toDateString() === new Date(now).toDateString()
    const day = new Date(at).toLocaleDateString([], {
        month: "short",
        day: "numeric",
    })
    return isSameDay ? timeOf(at) : `${day}, ${timeOf(at)}`
}

/** An item's folder name without its date, cut to fit. */
export function shortName(id: string): string {
    const name = folderOf(id).replace(/^\d{4}-\d{2}-\d{2}-/, "")
    return name.length > LONGEST_NAME
        ? `${name.slice(0, LONGEST_NAME - 1)}…`
        : name
}

/** An item with its stage, and whether it is blocked. */
export function workOf(
    name: string,
    { stage, isBlocked }: { stage: string | null; isBlocked: boolean }
): string {
    const work = stage === null ? name : `${name} ${stage}`
    return isBlocked ? `${work}, blocked` : work
}

/** "a, b or c". */
export function eitherOf(words: string[]): string {
    return words.length < 2
        ? words.join("")
        : `${words.slice(0, -1).join(", ")} or ${words.at(-1)}`
}

/** A length of time in its largest units, such as "2 h 5 min". */
export function agoOf(ms: number): string {
    const seconds = Math.max(0, Math.floor(ms / 1000))
    const minutes = Math.floor(seconds / 60)
    const hours = Math.floor(minutes / 60)
    if (minutes === 0) return `${seconds} s`
    return hours === 0 ? `${minutes} min` : `${hours} h ${minutes % 60} min`
}

/**
 * What a person wrote, so that it can stand above other text. Its lines are left
 * as they are: text typed in Jira comes without the marks of its lists, tables and
 * code, so nothing says which lines belong together.
 */
export function words(text: string): string {
    return withClosedCode(clean(text))
}

/** The request and the comments, as one Markdown text. */
export function itemText(copy: ItemCopy | undefined): string {
    if (copy === undefined || copy.readAt === null) return ""
    const comments = copy.comments.map(({ at, author, text }) =>
        [
            `**${[at.replace("T", " ").replace(/:\d\dZ$/, " UTC"), author].filter(Boolean).join(", ")}**`,
            words(text),
        ].join("\n\n")
    )
    return clean(
        [
            "## Request",
            words(copy.request ?? "This item has no request."),
            comments.length > 0 ? "## Comments" : "This item has no comments.",
            ...comments,
        ].join("\n\n")
    )
}

/** The document on screen as Markdown. One of another kind is shown as code. */
export function documentText({ document }: Pane): string {
    if (document === null || document.problem !== null) return ""
    const text = clean(document.text)
    if (!/\.md$/i.test(document.path)) return `\`\`\`\`yaml\n${text}\n\`\`\`\``
    // Properties at the top of a file would be drawn as a heading.
    return withJoinedLines(
        text.replace(/^---\n([\s\S]*?)\n---\n/, "```yaml\n$1\n```\n")
    )
}

/** Without the control characters Claude Code refuses to draw. */
export function clean(text: string): string {
    return text
        .replace(/\r\n?/g, "\n")
        .replace(/[\u0000-\u0008\u000b-\u001f\u007f-\u009f]/g, "")
}
