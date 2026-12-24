import { itemNamed } from "./items"
import { clean, cutTo, shortName } from "./texts"
import type { AskedChoice, AskedItem, Choosing, ItemList } from "./types"

/**
 * A choice that Claude asked about several items, and a person's answers to it, as plain
 * functions: none of them calls Claude Code.
 */

/** With more items, or more characters of JSON, a choice is not kept. */
const MOST_ITEMS = 200
const LARGEST_CHOICE = 25_000
/** The columns that Claude Code needs behind the line above the rows, for the answer. */
const FOR_THE_ANSWER = 12
/** How much of that line a name may take where what the item is about follows it. */
const FOR_THE_NAME = 0.4

/** What the rows after the options do. No option has such an ID, since none holds a "/". */
export const LATER = "/later"
export const EXPLAIN = "/explain"
export const BACK = "/back"
export const MORE = "/more"

/** Before a choice was asked. */
export const NOTHING_ASKED: Choosing = {
    shown: null,
    next: null,
    answers: [],
    at: 0,
    page: null,
    isExplained: false,
    visits: 0,
    put: "",
    putAt: null,
    said: null,
    isChanged: false,
}

/**
 * Whether a choice is too long. Claude Code keeps no value of more than 100,000 characters,
 * and does not say so. It counts one more for each object. Two choices, the answers and the
 * lines for the prompt have to fit.
 */
export function isTooLong(choice: AskedChoice): boolean {
    const { items, options } = choice
    const length = JSON.stringify(choice).length + items.length + options.length
    return items.length > MOST_ITEMS || length > LARGEST_CHOICE
}

/** Whether it is the same question about the same items, in any order. */
export function isSameChoice(one: AskedChoice, other: AskedChoice): boolean {
    const idsOf = ({ items }: AskedChoice) =>
        items
            .map(({ id }) => id)
            .sort()
            .join("\n")
    return one.choice === other.choice && idsOf(one) === idsOf(other)
}

/** What `/tcw-choices` shows: the newest choice, or the last one where the person was. */
export function opened(last: Choosing): Choosing {
    const now = {
        ...last,
        page: null,
        isExplained: false,
        visits: last.visits + 1,
        said: null,
    }
    const { shown, next } = last
    if (next === null || next === "unreadable") return now
    if (shown === null || !isSameChoice(shown, next))
        return {
            ...NOTHING_ASKED,
            shown: next,
            answers: next.items.map(() => null),
            visits: now.visits,
        }
    const optionOf = ({ options }: AskedChoice, answer: string | null) =>
        JSON.stringify(options.find((option) => option.id === answer))
    const answers = next.items.map(({ id, note }) => {
        // "Do what the audit recommends" means what the note says. So with another note it
        // would be an answer that the person never gave.
        const before = shown.items.findIndex(
            (item) => item.id === id && item.note === note
        )
        const answer = last.answers[before] ?? null
        // So would one whose option says or does something else now.
        return optionOf(next, answer) === optionOf(shown, answer)
            ? answer
            : null
    })
    const countOf = (all: (string | null)[]) =>
        all.filter((answer) => answer !== null).length
    const isChanged = last.isChanged || countOf(answers) < countOf(last.answers)
    const first = answers.indexOf(null)
    const at = first < 0 ? answers.length : first
    return { ...now, shown: next, next: null, answers, at, isChanged }
}

/** What the row with this value does. `more` is the page that "More" shows. */
export function withPick(
    last: Choosing,
    value: string,
    more: number
): Choosing {
    const { at } = last
    const now = { ...last, visits: last.visits + 1 }
    if (value === MORE) return { ...now, page: more }
    if (value === EXPLAIN) return { ...now, isExplained: true }
    if (value === BACK) return { ...now, at: at - 1, page: null }
    const answer = value === LATER ? null : value
    const answers = last.answers.map((one, place) =>
        place === at ? answer : one
    )
    const isChanged = last.isChanged || last.answers[at] !== answer
    return { ...now, answers, at: at + 1, page: null, isChanged }
}

type Row = { value: string; label: string }

/**
 * The rows for the item on screen, where the line above them and they have this much room.
 * Those that do not fit are on other pages, and `next` is the one after this. Claude Code
 * does not bring a row below the pane's edge into view.
 */
export function rowsOf(
    { shown, answers, at, page }: Choosing,
    room: number
): { rows: Row[]; next: number } {
    if (shown === null || at >= shown.items.length) return { rows: [], next: 0 }
    const all: Row[] = [
        ...shown.options.map(({ id, label, own }) => ({
            value: id,
            label: `${clean(label)}${own ? " (this project's)" : ""}`,
        })),
        { value: LATER, label: "No answer now" },
        { value: EXPLAIN, label: "What these options mean" },
        ...(at > 0 ? [{ value: BACK, label: "Go back" }] : []),
    ]
    if (all.length < room) return { rows: all, next: 0 }
    // The line above them and "More" take one each.
    const size = Math.max(1, room - 2)
    const answered = all.findIndex(({ value }) => value === answers[at])
    const pages = Math.ceil(all.length / size)
    // After the last page the first comes again. A pane that was made higher has fewer.
    const now = (page ?? Math.floor(Math.max(0, answered) / size)) % pages
    return {
        rows: [
            ...all.slice(now * size, (now + 1) * size),
            { value: MORE, label: "More" },
        ],
        next: now + 1,
    }
}

/** An item's ticket key, or its name as the agent gave it. */
export function itemName(list: ItemList, { id, given }: AskedItem): string {
    return clean(itemNamed(list, id)?.key ?? given)
}

/**
 * The line above the rows: "3 of 12, TCW-40, Discard: done in TCW-38". What the item is about
 * is left out where it stands above the line in full.
 */
export function labelOf(
    list: ItemList,
    { shown, at }: Choosing,
    columns: number,
    isAboutAbove: boolean
): string {
    const item = shown?.items[at]
    if (shown === null || item === undefined) return ""
    const known = itemNamed(list, item.id)
    const about = isAboutAbove ? "" : (item.note ?? known?.title ?? "")
    const room = columns - FOR_THE_ANSWER
    // Agents name items by their full identifier, which would fill the line. In a narrow
    // pane the short name would too.
    const short = shortName(item.id)
    const name =
        known?.key ??
        (about === "" ? short : cutTo(short, Math.floor(room * FOR_THE_NAME)))
    const words = [`${at + 1} of ${shown.items.length}`, name, about]
    const line = clean(words.filter((word) => word !== "").join(", "))
    return cutTo(line.replace(/\s+/g, " "), room)
}

/**
 * The message for the prompt box; empty without an answer. Titles and notes are left out:
 * others wrote them, and the message counts as the person's own words.
 */
export function messageOf(
    list: ItemList,
    { shown, answers }: Choosing
): string {
    if (shown === null) return ""
    const lines: string[] = []
    const without: string[] = []
    for (const [at, item] of shown.items.entries()) {
        const option = shown.options.find(({ id }) => id === answers[at])
        if (option === undefined) {
            without.push(itemName(list, item))
            continue
        }
        const { id, own, label } = option
        const isToDiscard =
            id === "recommend" && !own && item.note?.startsWith("Discard:")
        const words = isToDiscard ? `${label}: discard it` : label
        lines.push(`- ${itemName(list, item)}: ${clean(words)} (${id})`)
    }
    if (lines.length === 0) return ""
    if (without.length > 0) lines.push(`No answer: ${without.join(", ")}`)
    return [`Answers to the TCW choice ${shown.choice}:`, ...lines].join("\n")
}
