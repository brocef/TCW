import { folderOf, itemNamed } from "./items"
import { withJoinedLines } from "./lines"
import { withClosedCode } from "./parts"
import { liveQuestions } from "./questions"
import type {
    ItemCopy,
    ItemList,
    Pane,
    Place,
    Question,
    QuestionList,
} from "./types"

/** The pane's first line. */
export function titleOf(
    list: ItemList,
    place: Place,
    copy: ItemCopy | undefined
): string {
    if (place.kind === "picker") return "Items mentioned in this conversation"
    if (place.kind === "questions") return "Questions for you"
    const title = copy?.title ?? itemNamed(list, place.id)?.title ?? place.id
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
    place: Exclude<Place, { kind: "questions" }>,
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

function timeOf(at: number): string {
    return new Date(at).toLocaleTimeString([], {
        hour: "2-digit",
        minute: "2-digit",
    })
}

/**
 * What a person wrote, so that it can stand above other text. Its lines are left
 * as they are: text typed in Jira comes without the marks of its lists, tables and
 * code, so nothing says which lines belong together.
 */
function words(text: string): string {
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

/** The questions that wait for the person, as one Markdown text. */
export function questionsText(list: QuestionList): string {
    const live = liveQuestions(list)
    if (live.length === 0) return "No question is open or assumed."
    const partOf = (heading: string, state: Question["state"]) => {
        const questions = live.filter((one) => one.state === state)
        let last = ""
        return questions.flatMap((question, at) => {
            const { number, text, askedBy, assumption, item, background } =
                question
            const group = number.slice(0, number.lastIndexOf("."))
            const isNewGroup = group !== last
            last = group
            return [
                at === 0 ? heading : "",
                isNewGroup ? `### ${group} ${list.titles[group] ?? ""}` : "",
                `**${number}** ${text ?? ""}`,
                assumption === undefined ? "" : `Assumed: ${assumption}`,
                askedBy === undefined ? "" : `Asked by ${askedBy}`,
                item === undefined ? "" : `About ${item}`,
                words(background ?? ""),
            ]
        })
    }
    return [...partOf("## Open", "open"), ...partOf("## Assumed", "assumed")]
        .filter((one) => one !== "")
        .join("\n\n")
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
