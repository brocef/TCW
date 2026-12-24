import { atom, read, update } from "claude-code"
import type { Elements, EngineInterface, RenderElement } from "claude-code"

import { knownItems } from "./items"
import { capabilityListing, termListing, workListing } from "./lists"
import type { Group, Listing } from "./lists"
import {
    findInList,
    keepFind,
    moveKeyboard,
    placeOf,
    scrollToTop,
    shownInPane,
} from "./reading"
import { knownCapabilities, knownTerms } from "./records"
import { clean, cutTo, eitherOf, timeOf } from "./texts"
import { withoutKeyboard } from "./tools"
import type { ListPlace, Place } from "./types"

type Parts = Pick<Elements["terminal"], "Box" | "Text" | "Button" | "Input">

/**
 * The key of a list's field. It is another one each time the field is given a text: Claude
 * Code empties a field on Enter, and one with the same key and text would stay empty.
 */
const FIND = "find"

function keyOfField({ field }: ListPlace): string {
    return `${FIND} ${field.number}`
}

/** An entry that is drawn, and its place among all that are, from 0. */
type Drawn = { id: string; at: number }

/**
 * The key of an entry's button. It is another one when the entry has another place, so that
 * Claude Code waits for that drawing before it moves the keyboard there.
 */
const ENTRY = "entry"

function keyOfEntry({ id, at }: Drawn): string {
    return `${ENTRY} ${at} ${id}`
}

/** The columns at the right that Claude Code 2.1.357 keeps of those it says a pane has. */
const KEPT = 3
/** With longer lines, 100 entries could be more than Claude Code draws at once. */
const LONGEST_LINE = 300
/** How far an entry's name, and what is said of it, stand from the left. */
const NAME = 2
const MORE = 5

/** What each list is called, what it holds, and what it says without anything in it. */
const LISTS = {
    work: {
        title: "Work",
        records: "work items",
        empty: "This project has no work items.",
    },
    taxonomy: {
        title: "Taxonomy",
        records: "terms",
        empty: "This project has no terms.",
    },
    capabilities: {
        title: "Capabilities",
        records: "capabilities",
        empty: "This project has no capabilities.",
    },
} as const

/** Where the keyboard is in a list. In the field, a letter is typed and presses nothing. */
const keyboard = atom(
    { plugin: "tcw", key: "keyboard" } as const,
    "field" as "field" | "entry" | "other",
    { shape: "keyboard-1" }
)

const ENTRY_KEY = new RegExp(`^${ENTRY} (\\d+) (.+)$`)

/**
 * The entry that the keyboard is on. It is no atom, since each move would then draw the
 * whole list again.
 */
let held: Drawn | null = null

/** Notes whether the keyboard is in a list's field or on one of its entries. */
export async function noteKeyboard(
    $: EngineInterface,
    element: string | undefined
): Promise<void> {
    const [, place, id] = ENTRY_KEY.exec(element ?? "") ?? []
    held = id === undefined ? null : { id, at: Number(place) }
    const at = element?.startsWith(`${FIND} `)
        ? "field"
        : held === null
          ? "other"
          : "entry"
    if ((await read($, keyboard)) !== at) await update($, keyboard, () => at)
}

/** Puts the keyboard on an element. Claude Code does not tell a mod of its own moves. */
async function giveKeyboard($: EngineInterface, key: string): Promise<void> {
    if (await moveKeyboard($, key)) await noteKeyboard($, key)
}

/**
 * Puts the keyboard in the field of a list that was just opened, and answers whether it is.
 * If it is not yet, it starts there once the pane has it, and a letter is then typed.
 */
export async function goToField(
    $: EngineInterface,
    place: ListPlace
): Promise<boolean> {
    const key = keyOfField(place)
    await noteKeyboard($, key)
    return moveKeyboard($, key)
}

/** The entries of a list that are drawn, from top to bottom. */
function drawnOf({ groups }: Listing): Drawn[] {
    return groups
        .flatMap(({ entries }) => entries)
        .map(({ id }, at) => ({ id, at }))
}

/** How the pane is on screen, and what its place adds to the list. */
export type ListFrame = {
    place: ListPlace
    isReading: boolean
    isFocused: boolean
    /** Whether the entries scroll by themselves, under a top that stays. */
    isFixed: boolean
    /** Whether the pane is a few rows above the prompt. */
    isInline: boolean
    closesOnEscape: boolean
    /** Whether Page Down scrolls also while the keyboard is in the field. */
    scrollsFromField: boolean
    columns: number
    rows: number
    readAgain: () => Promise<void>
    /** Makes the pane take the whole window; null where it cannot. */
    grow: (() => Promise<unknown>) | null
    open: (id: string, place: Place) => Promise<void>
    /** Says that the person moves the keyboard now, so that nothing else does. */
    leaveKeyboard: () => void
}

/**
 * Puts the keyboard back on the entry that was opened, if a list is on screen again, or in
 * the field when that entry is gone. Answers whether it is a list.
 */
export async function returnToList($: EngineInterface): Promise<boolean> {
    const place = placeOf(await shownInPane($))
    if (place?.kind !== "list") return false
    const { listing } = await listOf($, place)
    const entry = drawnOf(listing).find(({ id }) => id === place.opened)
    await giveKeyboard(
        $,
        entry === undefined ? keyOfField(place) : keyOfEntry(entry)
    )
    return true
}

/** Keeps what the field holds, and puts the keyboard on the first entry, if there is one. */
async function goToFirst($: EngineInterface): Promise<void> {
    await keepFind($)
    // Not the first one that was drawn: a text and Enter can arrive before a new drawing.
    const place = placeOf(await shownInPane($))
    if (place?.kind !== "list") return
    const [first] = drawnOf((await listOf($, place)).listing)
    if (first !== undefined) await giveKeyboard($, keyOfEntry(first))
}

/**
 * Keeps the keyboard on its entry when the list on screen has changed, or puts it in the
 * field when that entry is gone. Claude Code keeps the keyboard's place by its number, so
 * another entry would have it. Nothing moves while the keyboard is elsewhere.
 */
export async function stayOnEntry($: EngineInterface): Promise<void> {
    const before = held
    const place = placeOf(await shownInPane($))
    if (before === null || place?.kind !== "list") return
    const entries = drawnOf((await listOf($, place)).listing)
    const now = entries.find(({ id }) => id === before.id)
    // The person may have moved it meanwhile.
    if (held !== before || now?.at === before.at) return
    // Refused while the keys go to the prompt. Coming back from there starts in the field.
    await giveKeyboard(
        $,
        now === undefined ? keyOfField(place) : keyOfEntry(now)
    )
}

/** Draws a list: its title, the field that narrows it, and its entries under headings. */
export async function drawList(
    $: EngineInterface,
    { Box, Text, Button, Input }: Parts,
    frame: ListFrame
): Promise<RenderElement> {
    const { place, isFixed, isInline } = frame
    const { listing, readAt, problem } = await listOf($, place)
    const at = await read($, keyboard)
    const drawn = drawnOf(listing)
    const [first] = drawn
    const keyOf = new Map(drawn.map((entry) => [entry.id, keyOfEntry(entry)]))
    const words = LISTS[place.of]
    const isFirstRead = readAt === null && problem === null

    const lineOf = (indent: number, text: string) => {
        const room = Math.min(frame.columns - KEPT, LONGEST_LINE)
        return cutTo(" ".repeat(indent) + text, room)
    }
    // In the few rows above the prompt, a long message would leave none for the entries.
    const message = problem === null ? null : clean(problem)
    const inOneRow =
        message === null ? null : lineOf(0, message.replace(/\s+/g, " "))
    const isCut = isInline && message !== null && inOneRow !== message
    // Claude Code keeps the keyboard's place by its number, so a button that comes and goes
    // must stand after the entries, and one before them must always be there.
    const button = (
        hotkey: string,
        label: string,
        onPress: () => Promise<unknown>
    ) => (
        <Button
            key={label}
            plain
            {...(at === "field" || !frame.isFocused ? {} : { hotkey })}
            onPress={onPress}
        >
            {label}
        </Button>
    )
    const about = [
        readAt === null
            ? ""
            : `${listing.matching} ${listing.finished > 0 ? "unfinished " : ""}of ${listing.total}`,
        readAt === null ? "" : `read at ${timeOf(readAt)}`,
        frame.isReading || isFirstRead ? "reading…" : "",
    ].filter((word) => word !== "")

    const keys = frame.isFocused ? (
        <Text dimColor wrap="truncate-end">
            {keysOf(listing, at, frame)}
        </Text>
    ) : (
        withoutKeyboard({ Text })
    )
    const top = (
        <Box flexDirection="column" flexShrink={0}>
            <Box columnGap={2}>
                <Text bold>{words.title}</Text>
                <Text dimColor wrap="truncate-end">
                    {about.join(" · ")}
                </Text>
                {button("r", "read again", frame.readAgain)}
            </Box>
            {message !== null && (
                <Text color="warning">{isCut ? inOneRow : message}</Text>
            )}
            {!isInline && keys}
            <Input
                key={keyOfField(place)}
                label="Find"
                autoFocus
                submitLabel={
                    first === undefined ? "nothing to open" : "first entry"
                }
                value={place.field.text}
                onInput={async (text) => {
                    await findInList($, text)
                    // The first matches are what the person looks for.
                    await scrollToTop($)
                }}
                onSubmit={() => {
                    frame.leaveKeyboard()
                    return goToFirst($)
                }}
            />
        </Box>
    )
    const isEmpty = readAt !== null && listing.total === 0
    const hasNoMatch =
        !isEmpty && listing.matching === 0 && place.find.trim() !== ""
    const rest = (
        <Box
            flexDirection="column"
            {...(isFixed
                ? { overflowY: "scroll" as const, paddingRight: 3 }
                : {})}
        >
            {isFirstRead && (
                <Text>{`Reading the project's ${words.records}…`}</Text>
            )}
            {isEmpty && <Text>{words.empty}</Text>}
            {(isEmpty || (readAt === null && problem !== null)) && (
                <Text>{otherLists(place.of, frame.isFocused)}</Text>
            )}
            {hasNoMatch && readAt !== null && (
                <Text>
                    {lineOf(0, `Nothing here holds: ${place.find.trim()}`)}
                </Text>
            )}
            {listing.groups.map((group) => (
                <Box key={group.title} flexDirection="column" flexShrink={0}>
                    <Text bold>{lineOf(0, headingOf(group))}</Text>
                    {group.entries.map(({ id, lines, depth, place: to }) => (
                        <Box key={id} flexDirection="column" flexShrink={0}>
                            <Button
                                key={keyOf.get(id) ?? id}
                                plain
                                onPress={() => frame.open(id, to)}
                            >
                                {lineOf(NAME + 2 * depth, lines[0] ?? id)}
                            </Button>
                            {lines[1] !== undefined && (
                                <Text dimColor>
                                    {lineOf(MORE + 2 * depth, lines[1])}
                                </Text>
                            )}
                        </Box>
                    ))}
                </Box>
            ))}
            {listing.notDrawn > 0 && (
                <Text>
                    {`${listing.notDrawn} more: type ${place.find.trim() === "" ? "a" : "another"} word to find them`}
                </Text>
            )}
            {listing.finished > 0 && (
                <Text>
                    {`${listing.finished} finished: type a word to find ${listing.finished === 1 ? "it" : "them"}`}
                </Text>
            )}
            {isCut && <Text color="warning">{message}</Text>}
            {isInline && keys}
            {frame.grow !== null && button("w", "whole window", frame.grow)}
        </Box>
    )
    return (
        <Box flexDirection="column">
            {top}
            {rest}
        </Box>
    )
}

/** What is known of a list, narrowed to what was typed. */
async function listOf(
    $: EngineInterface,
    { of, find }: ListPlace
): Promise<{
    listing: Listing
    readAt: number | null
    problem: string | null
}> {
    if (of === "work") {
        const list = await knownItems($)
        return { ...list, listing: workListing(list, find) }
    }
    if (of === "taxonomy") {
        const list = await knownTerms($)
        return { ...list, listing: termListing(list, find) }
    }
    const list = await knownCapabilities($)
    return { ...list, listing: capabilityListing(list, find) }
}

/** Where else to look, for a person whose list has nothing in it. */
function otherLists(of: ListPlace["of"], isFocused: boolean): string {
    const others = Object.entries(LISTS).filter(([name]) => name !== of)
    const names = eitherOf(others.map(([, { records }]) => records))
    const commands = eitherOf(others.map(([name]) => `/tcw-browse ${name}`))
    return `To see this project's ${names}, ${isFocused ? "press Esc and " : ""}type ${commands}.`
}

/** A heading with its number of entries, and how many of them are drawn if not all are. */
function headingOf({ title, count, entries }: Group): string {
    const number =
        entries.length < count ? `${entries.length} of ${count}` : `${count}`
    return `${title} · ${number}`
}

/** The keys that do something where the keyboard is now. */
function keysOf(
    { groups }: Listing,
    at: "field" | "entry" | "other",
    { rows, scrollsFromField, closesOnEscape }: ListFrame
): string {
    const lines = groups.flatMap(({ entries }) => [
        "",
        ...entries.flatMap(({ lines }) => lines),
    ])
    // The title, the keys and the field are there too, and often a last line.
    const isLonger = lines.length + 4 > rows
    return [
        at === "field" && "Type to find",
        at === "field" && lines.length > 0 && "Down: first entry",
        at === "entry" && "Enter: open",
        at !== "field" && "Tab, Shift+Tab: move",
        isLonger &&
            (at !== "field" || scrollsFromField) &&
            "PgUp, PgDn: scroll",
        `Esc: ${closesOnEscape ? "close" : "prompt"}`,
    ]
        .filter((key) => key !== false)
        .join(" · ")
}
