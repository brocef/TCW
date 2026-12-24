import type { On, PromptAutocompleteSuggestion } from "claude-code"

import { STAGES } from "./commands"
import {
    folderOf,
    isFinished,
    itemNamed,
    knownItems,
    pathOf,
    readItemsIfNone,
} from "./items"
import { LIST_NAMES, byPriority } from "./lists"
import { isActive } from "./project"
import { clean, cutTo } from "./texts"
import type { ItemList, ListedItem } from "./types"

/** A longer description takes a second row at 80 columns, and fewer items then fit. */
const LONGEST_DESCRIPTION = 60
const MOST_ROWS = 30

/** The stages whose instructions `tcw work stage prompt` prints: those that are worked. */
const WORKED = STAGES.filter((stage) => !isFinished({ stage }))

/** What a command's arguments are, as far as something can be suggested for them. */
type Arguments =
    /** One of these stages, and then an item. */
    | { kind: "stage"; stages: string[] }
    /** An item, first or for as long as only items come before it. */
    | { kind: "item"; isRepeated: boolean; hasFinished: boolean }
    | { kind: "list" }

const ONE_ITEM: Arguments = {
    kind: "item",
    isRepeated: false,
    hasFinished: false,
}

const COMMANDS = new Map<string, Arguments>([
    ["tcw:stage-prompt", { kind: "stage", stages: WORKED }],
    [
        "tcw:stage-subagent",
        {
            kind: "stage",
            // Those two are never handed to a subagent, and the skill refuses them.
            stages: WORKED.filter(
                (stage) => stage !== "inbox" && stage !== "request"
            ),
        },
    ],
    ["tcw:commands-drive-work-to-completion", ONE_ITEM],
    ["tcw:commands-plan-work", ONE_ITEM],
    ["tcw:extras-autonomous-work", { ...ONE_ITEM, isRepeated: true }],
    ["tcw-work-item", { ...ONE_ITEM, hasFinished: true }],
    ["tcw-browse", { kind: "list" }],
])

/** Suggests what fits while a person types an argument of a TCW command. */
export function suggestArguments(on: On): void {
    // Claude Code refuses a mod that has two of these.
    on("prompt.autocomplete", async ($, e, next) => {
        const given = await next(e)
        const typed = typedBefore(e.text, e.start)
        if (!isActive() || typed === null) return given
        // Not waited for: what it brings is there for a later letter.
        if (typed.takes.kind !== "list") void readItemsIfNone($)
        const own = suggestionsFor(
            e.text,
            e.start,
            e.token,
            await knownItems($)
        )
        return { suggestions: [...given.suggestions, ...own] }
    })
}

/** The command at the start of a text, and its whole words before `start`. */
function typedBefore(
    text: string,
    start: number
): { takes: Arguments; words: string[] } | null {
    const found = /^\/(\S+)\s([\s\S]*)$/.exec(text.slice(0, start))
    const takes = COMMANDS.get(found?.[1] ?? "")
    return takes === undefined
        ? null
        : { takes, words: (found?.[2] ?? "").split(/\s+/).filter(Boolean) }
}

/** What can stand in place of `token`, which begins at `start` in the text. */
export function suggestionsFor(
    text: string,
    start: number,
    token: string,
    list: ItemList
): PromptAutocompleteSuggestion[] {
    const typed = typedBefore(text, start)
    if (typed === null) return []
    const { takes, words } = typed
    const [first] = words
    if (takes.kind === "list")
        return first === undefined ? wordsLike(token, LIST_NAMES, "") : []
    if (takes.kind === "stage") {
        if (first === undefined) return wordsLike(token, takes.stages, " ")
        const isTaken = words.length > 1 || !takes.stages.includes(first)
        return isTaken || first === "inbox"
            ? []
            : itemsLike(token, list.items, (item) =>
                  first === "postmortem"
                      ? item.stage === "completed"
                      : !isFinished(item)
              )
    }
    const before = words.map((word) => itemNamed(list, word))
    if (words.length > 0 && !(takes.isRepeated && !before.includes(undefined)))
        return []
    const items = list.items.filter((item) => !before.includes(item))
    const open = itemsLike(token, items, (item) => !isFinished(item))
    const finished = takes.hasFinished
        ? itemsLike(token, items, isFinished)
        : []
    return [...open, ...finished].slice(0, MOST_ROWS)
}

/** The words that begin as `token` does, each written with `end` after it. */
function wordsLike(
    token: string,
    words: readonly string[],
    end: string
): PromptAutocompleteSuggestion[] {
    return words
        .filter(
            (word) => word !== token && word.startsWith(token.toLowerCase())
        )
        .map((word) => ({ text: word + end, label: word }))
}

function itemsLike(
    token: string,
    items: ListedItem[],
    isWanted: (item: ListedItem) => boolean
): PromptAutocompleteSuggestion[] {
    // Tab takes the first one: an item that is named in full, and then the most urgent.
    const found = byPriority(
        items.filter((item) => isWanted(item) && isLike(token, item))
    )
    return [
        ...found.filter((item) => isNamed(token, item)),
        ...found.filter((item) => !isNamed(token, item)),
    ]
        .slice(0, MOST_ROWS)
        .map(({ id, key, stage, title }) => ({
            text: key ?? pathOf(id),
            label: key ?? folderOf(id),
            description: cutTo(
                clean(`${stage} · ${title}`).replace(/\s+/g, " "),
                LONGEST_DESCRIPTION
            ),
        }))
}

/** What names an item by itself: its key, the number in its key, and its folder's name. */
function namesOf({ id, key }: ListedItem): string[] {
    return [key ?? "", key?.split("-").at(-1) ?? "", folderOf(id)].map((name) =>
        name.toLowerCase()
    )
}

/** Whether the word is one of an item's names in full, as `9` is for `APP-9`. */
function isNamed(token: string, item: ListedItem): boolean {
    return token !== "" && namesOf(item).includes(token.toLowerCase())
}

/**
 * Whether an item is one that a person may be typing: `token` starts its key, its key's
 * number, its folder's name or a word of its title. One typed in full needs no more.
 */
function isLike(token: string, item: ListedItem): boolean {
    if (token === (item.key ?? pathOf(item.id))) return false
    const start = token.toLowerCase()
    return (
        namesOf(item).some((name) => name.startsWith(start)) ||
        hasWordLike(item.title.toLowerCase(), start)
    )
}

/** Whether a word of the text starts so. A word may hold marks, as "4.0" does. */
function hasWordLike(text: string, start: string): boolean {
    for (
        let at = text.indexOf(start);
        at >= 0;
        at = text.indexOf(start, at + 1)
    )
        if (at === 0 || !/[\p{L}\p{N}]/u.test(text[at - 1] ?? "")) return true
    return false
}
