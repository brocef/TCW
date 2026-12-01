import type { TaxonomyItem } from "./types"

/** One `key = value` choice of the Labels facet (TCW-179 spec D9.3). */
export type TChoice = { key: string; value: string }

/** A row of a term's labels editor. */
export type TLabelRow = { key: string; value: string }

const KEY_PATTERN = /^[a-z0-9]+(?:-[a-z0-9]+)*$/
const SEPARATOR = " = "

/** The facet's text for one choice. */
export function choiceText(key: string, value: string): string {
    return `${key}${SEPARATOR}${value}`
}

/** A facet option read back as its choice: split at the first ` = `. */
export function parseChoice(text: string): TChoice {
    const at = text.indexOf(SEPARATOR)
    return at < 0
        ? { key: text, value: "" }
        : { key: text.slice(0, at), value: text.slice(at + SEPARATOR.length) }
}

/** Whether one record's labels satisfy the choices (spec D6.4): for each
 * key chosen, any of its chosen values. */
export function matchesChoices(
    labels: Record<string, string>,
    choices: TChoice[]
): boolean {
    const byKey = new Map<string, string[]>()
    for (const choice of choices)
        byKey.set(choice.key, [...(byKey.get(choice.key) ?? []), choice.value])
    for (const [key, values] of byKey)
        if (!values.includes(labels[key] as string)) return false
    return true
}

/** Spec D6.5: the term's own labels match, or any one entry of its
 * `labels-by-project` does, each tested on its own. */
export function rowMatches(item: TaxonomyItem, choices: TChoice[]): boolean {
    if (!choices.length) return true
    if (matchesChoices(item.labels ?? {}, choices)) return true
    return (item["labels-by-project"] ?? []).some((entry) =>
        matchesChoices(entry.labels, choices)
    )
}

/** Every `key = value` on the items and their `labels-by-project`,
 * sorted: the facet's options. */
export function labelPairs(items: TaxonomyItem[]): string[] {
    const found = new Set<string>()
    const add = (labels: Record<string, string> | undefined) => {
        for (const [key, value] of Object.entries(labels ?? {}))
            found.add(choiceText(key, value))
    }
    for (const item of items) {
        add(item.labels)
        for (const entry of item["labels-by-project"] ?? []) add(entry.labels)
    }
    return [...found].sort()
}

/** Why a label row cannot be saved (spec D2), or null; the words match
 * the server's (`tcw/labels.py`). */
export function labelProblem(key: string, value: string): string | null {
    if (!key) return "give the label a key"
    if (!KEY_PATTERN.test(key))
        return `label key '${key}' must be lowercase letters and digits in words joined by single hyphens`
    if (!value)
        return `label '${key}' is empty; give a value, or remove the row`
    if (/[\r\n]/.test(value))
        return `label '${key}' must be one line; its value holds a line break`
    return null
}

/** The changes an edit sends (spec D9.2): each key set to its new value,
 * and each key removed set to null; empty when nothing changed. */
export function labelChanges(
    before: Record<string, string>,
    after: Record<string, string>
): Record<string, string | null> {
    const changes: Record<string, string | null> = {}
    // `Object.hasOwn`, never `in` or a plain lookup: a label may be named
    // like a property every object has, such as `constructor`.
    for (const [key, value] of Object.entries(after))
        if (!Object.hasOwn(before, key) || before[key] !== value)
            changes[key] = value
    for (const key of Object.keys(before))
        if (!Object.hasOwn(after, key)) changes[key] = null
    return changes
}

/** Editor rows as the object a request sends. */
export function rowsToLabels(rows: TLabelRow[]): Record<string, string> {
    return Object.fromEntries(rows.map((row) => [row.key, row.value]))
}

/** A record's labels as editor rows, in key order. */
export function labelsToRows(
    labels: Record<string, string> | undefined
): TLabelRow[] {
    return Object.entries(labels ?? {})
        .sort(([a], [b]) => (a < b ? -1 : a > b ? 1 : 0))
        .map(([key, value]) => ({ key, value }))
}

/** The problem with each row of a labels editor (TCW-179 spec D9.2), by
 * row: a bad key or value, or a key another row already uses. */
export function labelRowProblems(rows: TLabelRow[]): Array<string | null> {
    return rows.map((row, index) => {
        const problem = labelProblem(row.key, row.value)
        if (problem) return problem
        return rows.findIndex((other) => other.key === row.key) < index
            ? `label key '${row.key}' is used by another row`
            : null
    })
}
