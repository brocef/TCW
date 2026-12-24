import type { Elements, EngineInterface, RenderElement } from "claude-code"

import { folderOf } from "./items"
import { withJoinedLines } from "./lines"
import { linksTo, termAt } from "./lists"
import { partsOf } from "./parts"
import { knownCapabilities, knownCopies, knownTerms } from "./records"
import { clean, timeOf } from "./texts"
import { keysLine, toolsOf, withoutKeyboard } from "./tools"
import type { Tools } from "./tools"
import type { ListedTerm, RecordList, RecordPlace } from "./types"

type Drawn = Pick<Elements["terminal"], "Box" | "Text" | "Button" | "Markdown">

/** The fields of a capability that hold the full identifiers of terms. */
const TERM_FIELDS = ["Feature", "Subject"]

/** How the pane is on screen, and what the keys do in it. */
export type RecordFrame = Omit<Tools, "parts"> & {
    place: RecordPlace
    isReading: boolean
    problem: string | null
    isFocused: boolean
    /** Whether the text scrolls by itself, under a top that stays. */
    isFixed: boolean
    closesOnEscape: boolean
    /** Whether the pane is a few rows above the prompt. */
    isInline: boolean
    columns: number
    open: (place: RecordPlace) => Promise<void>
}

/** What the page of a term and that of a capability have in common. */
type Page = {
    title: string
    about: string[]
    readAt: number | null
    /** Lines that are only read. */
    facts: string[]
    /** Terms to open, under what they are to this record. */
    links: { title: string; terms: { id: string; name: string }[] }[]
    text: string
}

/** Draws one term or capability, read from `tcw` or as far as its list knows it. */
export async function drawRecord(
    $: EngineInterface,
    { Box, Text, Button, Markdown }: Drawn,
    frame: RecordFrame
): Promise<RenderElement> {
    const { place, isReading, problem, isFocused, isFixed } = frame
    const page =
        place.kind === "term"
            ? await termPage($, place.ref)
            : await capabilityPage($, place.ref)
    const parts = partsOf(withJoinedLines(clean(page.text)))
    const part = Math.min(frame.part, parts.length - 1)
    const links = part === 0 ? page.links : []
    const about = [
        ...page.about,
        page.readAt === null ? "" : `read at ${timeOf(page.readAt)}`,
        isReading ? "reading…" : "",
    ].filter((word) => word !== "")
    return (
        <Box flexDirection="column">
            <Box flexDirection="column" flexShrink={0}>
                <Text bold wrap="truncate-end">
                    {clean(page.title)}
                </Text>
                <Text dimColor wrap="truncate-end">
                    {clean(about.join(" · "))}
                </Text>
                {problem !== null && (
                    <Text color="warning">{clean(problem)}</Text>
                )}
                {!isFocused && withoutKeyboard({ Text })}
                {toolsOf(
                    { Box, Text, Button },
                    { ...frame, part, parts: parts.length }
                )}
                {isFocused &&
                    keysLine(
                        { Text },
                        {
                            ...frame,
                            scroll: "Up, Down, PgUp, PgDn",
                            after: links.length > 0 ? "Tab, Enter: open" : "",
                        }
                    )}
            </Box>
            <Box
                flexDirection="column"
                rowGap={1}
                paddingTop={1}
                {...(isFixed
                    ? { overflowY: "scroll" as const, paddingRight: 3 }
                    : {})}
            >
                {part === 0 && page.facts.length > 0 && (
                    <Box flexDirection="column" flexShrink={0}>
                        {page.facts.map((fact) => (
                            <Text key={fact}>{clean(fact)}</Text>
                        ))}
                    </Box>
                )}
                {links.map(({ title, terms }) => (
                    <Box key={title} flexDirection="column" flexShrink={0}>
                        <Text dimColor>{title}</Text>
                        {terms.map(({ id, name }) => (
                            <Button
                                key={`${title} ${id}`}
                                plain
                                onPress={() =>
                                    frame.open({ kind: "term", ref: id })
                                }
                            >
                                {`  ${clean(name)}`}
                            </Button>
                        ))}
                    </Box>
                ))}
                {parts[part] !== "" && <Markdown text={parts[part] ?? ""} />}
            </Box>
        </Box>
    )
}

async function termPage($: EngineInterface, id: string): Promise<Page> {
    const list = await knownTerms($)
    const copy = (await knownCopies($)).terms.find((one) => one.id === id)
    const term = copy ?? list.rows.find((one) => one.id === id)
    const parent = term?.parent ?? null
    return {
        title: term?.name ?? folderOf(id),
        about:
            term === undefined
                ? []
                : [
                      term.kind === "Vocabulary"
                          ? "Vocabulary term"
                          : term.kind,
                      `in project ${term.owner}`,
                  ],
        readAt: copy?.readAt ?? null,
        facts: (copy?.labels ?? []).map(([key, value]) => `${key}: ${value}`),
        links: [
            {
                title: "Parent",
                terms: linked(list, parent === null ? [] : [parent]),
            },
            { title: "Links to", terms: linked(list, term?.links ?? []) },
            { title: "Linked from", terms: linksTo(list, id) },
        ].filter(({ terms }) => terms.length > 0),
        text: copy?.description ?? "",
    }
}

async function capabilityPage($: EngineInterface, id: string): Promise<Page> {
    const terms = await knownTerms($)
    const copy = (await knownCopies($)).capabilities.find(
        (one) => one.id === id
    )
    const capability =
        copy ?? (await knownCapabilities($)).rows.find((one) => one.id === id)
    const fields = copy?.fields ?? []
    return {
        title: capability?.name ?? folderOf(id),
        about:
            capability === undefined
                ? []
                : [
                      capability.status ?? "no status",
                      `in project ${capability.owner}`,
                  ],
        readAt: copy?.readAt ?? null,
        facts: fields
            .filter(([key]) => !TERM_FIELDS.includes(key))
            .map(([key, values]) => `${key}: ${values.join(", ")}`),
        links: TERM_FIELDS.flatMap((title) => {
            const values = fields.find(([key]) => key === title)?.[1] ?? []
            return values.length > 0
                ? [{ title, terms: linked(terms, values) }]
                : []
        }),
        text: copy?.text ?? "",
    }
}

/**
 * The terms that these identifiers mean, each once. One that is not listed goes by the end
 * of its path, and opens by its own identifier.
 */
function linked(
    list: RecordList<ListedTerm>,
    ids: string[]
): { id: string; name: string }[] {
    const terms = ids.map(
        (id) => termAt(list, id) ?? { id, name: folderOf(id) }
    )
    return terms.filter(
        ({ id }, at) => terms.findIndex((one) => one.id === id) === at
    )
}
