import type {
    CommandPresentation,
    EngineInterface,
    On,
    RenderElement,
} from "claude-code"

import {
    drawQuestions,
    leaveQuestions,
    noteField,
    returnToQuestions,
    startAnswering,
} from "./answering"
import { drawList, noteKeyboard, returnToList } from "./browse"
import { drawChoice } from "./choosing"
import { handShown, idInHand, itemInHand } from "./hand"
import { noteKey } from "./holding"
import { itemNamed, knownItems, readItemsIfNone } from "./items"
import { keptQuestions } from "./kept"
import { LIST_NAMES } from "./lists"
import { openChoice } from "./noticing"
import { partsOf } from "./parts"
import { pickerOf } from "./picker"
import { agentParts, handParts, otherParts, othersShown } from "./progress"
import { isActive } from "./project"
import { liveQuestions } from "./questions"
import {
    PANE,
    copyOf,
    goBack,
    goTo,
    idOf,
    noteOpen,
    openFromList,
    placeOf,
    readAgain,
    readPlace,
    scrollToTop,
    shownInPane,
    showPart,
    startAt,
} from "./reading"
import { drawRecord } from "./record"
import { bringBack } from "./saved"
import { goToStart, leaveKeyboard, startOnceDrawn } from "./starting"
import {
    aboutOf,
    clean,
    documentText,
    eitherOf,
    itemText,
    nameOf,
    titleOf,
} from "./texts"
import {
    lastWatched,
    readWatchedAgain,
    showAll,
    stopWatching,
    watchView,
} from "./watch"
import { keysLine, toolsOf, withoutKeyboard } from "./tools"
import type { ItemCopy, ItemList, Place, QuestionList } from "./types"

const COMMAND = "tcw-work-item"
const BROWSE_COMMAND = "tcw-browse"
const QUESTIONS_COMMAND = "tcw-questions"
const PROGRESS_COMMAND = "tcw-progress"
const CHOICES_COMMAND = "tcw-choices"
/** Escape then closes the pane: it covers the chat. */
const WHOLE_WINDOW = { placement: "full", closeOnEscape: true } as const
/**
 * The questions and a choice ask for more rows than any window has, since how high it is
 * cannot be known when their command runs. Their view is then as high as its text needs and
 * the window allows.
 */
const ROWS_WANTED = 1000
/** From this width Claude Code seats a pane beside the chat. */
const COLUMNS_FOR_A_DOCK = 110
/** With fewer rows than this, the top of the pane scrolls away with the rest. */
const ROWS_FOR_A_FIXED_TOP = 14

/**
 * The first Claude Code in which a part of a pane can scroll by itself. An older one
 * draws nothing of a pane that asks for it.
 */
const SCROLLS_A_PART_SINCE = "2.1.337"
/** The first in which a pane can take the whole window. In an older one it stays. */
const FILLS_THE_WINDOW_SINCE = "2.1.334"
/** The first in which Page Down scrolls a pane also while a field in it has the keyboard. */
const SCROLLS_FROM_A_FIELD_SINCE = "2.1.337"

/** The Claude Code this is, or "0": one that cannot say its version is an old one. */
let version = "0"

/** Learns which Claude Code this is, since an older one draws less of a pane. */
export async function learnVersion($: EngineInterface): Promise<void> {
    try {
        version = (await $.session.version()).base ?? "0"
    } catch {
        version = "0"
    }
}

function isSince(first: string): boolean {
    return version.localeCompare(first, "en", { numeric: true }) >= 0
}

/** Where the pane was when it was last drawn; empty before that, and once it is closed. */
let seat = ""

export async function addCommand($: EngineInterface): Promise<void> {
    await $.command.register({
        name: COMMAND,
        description: "Read a TCW work item and its documents",
        argumentHint: "[item]",
        immediate: true,
    })
}

export async function addBrowseCommand($: EngineInterface): Promise<void> {
    await $.command.register({
        name: BROWSE_COMMAND,
        description:
            "Find and read this project's work items, terms and capabilities",
        argumentHint: `[${LIST_NAMES.join("|")}]`,
        immediate: true,
    })
}

export async function addQuestionsCommand($: EngineInterface): Promise<void> {
    await $.command.register({
        name: QUESTIONS_COMMAND,
        description:
            "Answer the questions that wait for you, or bring the last session's back",
        argumentHint: "[back]",
        immediate: true,
    })
}

export async function addProgressCommand($: EngineInterface): Promise<void> {
    await $.command.register({
        name: PROGRESS_COMMAND,
        description:
            "See what this session works on, its subagents and your other sessions",
        immediate: true,
    })
}

/**
 * Without `immediate`, so that Claude Code runs it when Claude has finished. A permission
 * question can come at any moment before, and would take the key that is meant for the list.
 */
export async function addChoicesCommand($: EngineInterface): Promise<void> {
    await $.command.register({
        name: CHOICES_COMMAND,
        description:
            "Answer what Claude asked about several items, from a list",
    })
}

/**
 * Opens the pane at a place. It is beside the chat where Claude Code has room for
 * that, and otherwise takes the whole window: the space above the prompt is a few
 * rows. Answers why it could not be opened, if it could not.
 */
export async function openPane(
    $: EngineInterface,
    place: Place,
    screen: Pick<CommandPresentation, "isFullscreen" | "columns">
): Promise<string | undefined> {
    // The desktop app and VS Code have room of their own for a pane.
    const isTerminal = (await $.session.surfaces())[0] === "terminal"
    const isBesideNow =
        seat === "dock" && (await $.ui.panes()).some((one) => one.id === PANE)
    const isBeside =
        !isTerminal ||
        isBesideNow ||
        (screen.isFullscreen && screen.columns >= COLUMNS_FOR_A_DOCK)
    await startAt($, place)
    const opened = await $.ui.open({
        id: PANE,
        title: "TCW",
        focus: true,
        ...(isBeside ? {} : WHOLE_WINDOW),
        ...((place.kind === "questions" || place.kind === "choice") && !isBeside
            ? { rows: ROWS_WANTED }
            : {}),
    })
    await goToStart($)
    await noteOpen($, opened.isPlaced)
    // Not waited for: the pane says that it is reading.
    void readPlace($)
    void watchView($)
    return opened.isPlaced ? undefined : opened.reason
}

/** Closes the pane. Claude Code does not tell a mod of what it closes itself. */
async function closePane($: EngineInterface): Promise<void> {
    await $.ui.close({ id: PANE })
    await noteClosed($)
}

async function noteClosed($: EngineInterface): Promise<void> {
    seat = ""
    leaveKeyboard()
    stopWatching()
    // This has the strip above the prompt drawn again.
    await noteOpen($, false)
}

/** Whether the person sees the questions, beside the chat or elsewhere. */
export async function hasQuestionsOnScreen(
    $: EngineInterface
): Promise<boolean> {
    const shown = await shownInPane($)
    if (!shown.isOpen || placeOf(shown)?.kind !== "questions") return false
    // Another plugin's pane may stand in front of it.
    return (await $.ui.panes()).some((one) => one.id === PANE && one.isShown)
}

/** The questions' own command. The pane itself is the one `drawPane` draws. */
export function openQuestions(on: On): void {
    on("command.run", { command: QUESTIONS_COMMAND }, async ($, e, next) => {
        if (!isActive()) return next(e)
        if (e.args.trim() === "back") return { text: await bringBack($) }
        // An item that a question is about can be opened from there.
        await readItemsIfNone($)
        await startAnswering($)
        return answerOf(
            await openPane($, { kind: "questions" }, e.presentation)
        )
    })
}

/** The command of the view that says how the session's work goes. */
export function openProgress(on: On): void {
    on("command.run", { command: PROGRESS_COMMAND }, async ($, e, next) => {
        if (!isActive()) return next(e)
        await readItemsIfNone($)
        const id = idInHand(await itemInHand($))
        return answerOf(
            await openPane($, { kind: "progress", id }, e.presentation)
        )
    })
}

/** The command of the list in which the person answers a choice about several items. */
export function openChoices(on: On): void {
    on("command.run", { command: CHOICES_COMMAND }, async ($, e, next) => {
        if (!isActive()) return next(e)
        await readItemsIfNone($)
        const text = await openChoice($)
        if (text !== null) return { text }
        return answerOf(await openPane($, { kind: "choice" }, e.presentation))
    })
}

/** The command that opens a list of the project's records. */
export function openBrowse(on: On): void {
    on("command.run", { command: BROWSE_COMMAND }, async ($, e, next) => {
        if (!isActive()) return next(e)
        const word = e.args.trim()
        const of = word === "" ? "work" : LIST_NAMES.find((one) => one === word)
        if (of === undefined)
            return {
                text: `There is no list called "${clean(word)}". Type ${eitherOf(LIST_NAMES.map((one) => `/${BROWSE_COMMAND} ${one}`))}.`,
            }
        const place = {
            kind: "list",
            of,
            find: "",
            // The pane beside the chat may show this list already. Claude Code keeps what is
            // typed in a field whose key stays the same.
            field: { text: "", number: await $.clock.now() },
            opened: null,
        } as const
        return answerOf(await openPane($, place, e.presentation))
    })
}

/** Closes the pane if this is in it, once the setting for it has been turned off. */
export async function closeOn(
    $: EngineInterface,
    part: "questions" | "progress" | "choice"
): Promise<void> {
    const { trail } = await shownInPane($)
    if (trail.some(({ kind }) => kind === part)) await closePane($)
}

/** Closes the pane if it is there, once TCW inside Claude Code has been turned off. */
export async function closeLeftOpen($: EngineInterface): Promise<void> {
    try {
        if ((await $.ui.panes()).some(({ id }) => id === PANE))
            await closePane($)
    } catch {
        // Where a mod cannot ask for the panes, the person closes it.
    }
}

function answerOf(problem: string | undefined): { text?: string } {
    return problem === undefined
        ? {}
        : { text: `The pane could not be opened: ${problem}` }
}

/**
 * Follows the person's moves of the keyboard in the pane, for the place that is on screen.
 * Claude Code refuses a mod that listens for them twice.
 */
export function followKeyboard(on: On): void {
    on("ui.focus", { requestId: PANE }, async ($, e, next) => {
        if (e.origin.kind === "person") noteKey()
        const moved = await next(e)
        if (moved.deny !== undefined) return moved
        if (e.origin.kind === "person") leaveKeyboard()
        const place = placeOf(await shownInPane($))
        if (place?.kind === "list") await noteKeyboard($, e.element)
        if (place?.kind === "questions") await noteField($, e.element)
        return moved
    })
}

/**
 * Draws the pane, whatever is in it. `hasProgress` says whether the view of the work can
 * be opened there.
 */
export function drawPane(on: On, hasProgress: boolean): void {
    on("command.run", { command: COMMAND }, async ($, e, next) => {
        if (!isActive()) return next(e)
        await readItemsIfNone($)
        const name = e.args.trim()
        const id = itemNamed(await knownItems($), name)?.id ?? name
        const problem = await openPane(
            $,
            name === "" ? { kind: "picker" } : { kind: "item", id },
            e.presentation
        )
        return answerOf(problem)
    })

    on("ui.close", async ($, e, next) => {
        const closed = await next(e)
        if (e.id === PANE) {
            await noteClosed($)
            if (placeOf(await shownInPane($))?.kind === "questions")
                await leaveQuestions($)
        }
        return closed
    })

    on("ui.render", { component: "Pane", requestId: PANE }, async ($, e) => {
        const { Box, Text, Button, Input, Markdown, Select } = $.ui.resolve(e)
        seat = e.props.placement
        await startOnceDrawn($, e.props.isFocused)
        const shown = await shownInPane($)
        const list = await knownItems($)
        const place = placeOf(shown)
        if (place === undefined)
            return (
                <Text>
                    /clear and /resume empty this. To fill it again, type{" "}
                    {hasProgress && `/${PROGRESS_COMMAND}, `}/{BROWSE_COMMAND}{" "}
                    or /{COMMAND}. To close it, press Ctrl+X, then Tab, and then
                    Ctrl+X, then X.
                </Text>
            )
        // Claude Code refuses the whole window while the prompt holds text.
        const canGrow =
            isSince(FILLS_THE_WINDOW_SINCE) &&
            e.props.placement === "inline" &&
            e.props.isFocused &&
            e.viewport?.isFullscreen === true
        const isFixed =
            isSince(SCROLLS_A_PART_SINCE) &&
            e.props.scroll.bodyRows >= ROWS_FOR_A_FIXED_TOP

        // Above the prompt the pane is a few rows, so the questions come first there.
        const isInline = e.props.placement === "inline"
        // Beside the chat it stays open, and Escape goes back to the prompt.
        const closesOnEscape =
            e.props.placement === "inline" || e.props.placement === "full"
        const grow = canGrow
            ? () =>
                  $.ui.open({
                      id: PANE,
                      title: "TCW",
                      focus: true,
                      ...WHOLE_WINDOW,
                  })
            : null
        const move = async (step: Promise<void>) => {
            await step
            await scrollToTop($)
            await watchView($)
        }
        const back =
            shown.trail.length > 1
                ? async () => {
                      await goBack($)
                      if (await returnToList($)) return
                      if (await returnToQuestions($)) return
                      await move(Promise.resolve())
                  }
                : null
        if (place.kind === "list")
            return drawList(
                $,
                { Box, Text, Button, Input },
                {
                    place,
                    isReading: shown.isReading,
                    isFocused: e.props.isFocused,
                    isFixed,
                    isInline,
                    closesOnEscape,
                    scrollsFromField: isSince(SCROLLS_FROM_A_FIELD_SINCE),
                    columns: e.props.bodyColumns,
                    rows: e.props.scroll.bodyRows,
                    readAgain: () => readAgain($),
                    grow,
                    open: async (id, to) => {
                        await openFromList($, id, to)
                        await scrollToTop($)
                        await readPlace($)
                    },
                    leaveKeyboard,
                }
            )
        if ("ref" in place)
            return drawRecord(
                $,
                { Box, Text, Button, Markdown },
                {
                    place,
                    isReading: shown.isReading,
                    problem: shown.problem,
                    isFocused: e.props.isFocused,
                    isFixed,
                    isInline,
                    closesOnEscape,
                    columns: e.props.bodyColumns,
                    back,
                    readAgain: () => readAgain($),
                    grow,
                    part: shown.part,
                    showPart: (next) => move(showPart($, next)),
                    open: (to) => move(goTo($, to)),
                }
            )
        if (place.kind === "questions")
            return drawQuestions(
                $,
                { Box, Text, Button, Input, Markdown },
                {
                    surface: e.surface,
                    isFocused: e.props.isFocused,
                    isFixed,
                    isInline,
                    close: closesOnEscape ? () => closePane($) : null,
                    scrollsFromField: isSince(SCROLLS_FROM_A_FIELD_SINCE),
                    columns: e.props.bodyColumns,
                    rows: e.props.scroll.bodyRows,
                    items: itemsAskedAbout(await keptQuestions($), list).map(
                        (id) => ({ id, name: nameOf(list, id) })
                    ),
                    open: (id) => move(goTo($, { kind: "item", id })),
                }
            )
        if (place.kind === "choice")
            return drawChoice(
                $,
                { Box, Text, Button, Input, Select },
                {
                    isFocused: e.props.isFocused,
                    isFixed,
                    closesOnEscape,
                    close: () => closePane($),
                    columns: e.props.bodyColumns,
                    rows: e.props.scroll.bodyRows,
                }
            )
        const copy = copyOf(shown, idOf(place) ?? "")
        const hand = await itemInHand($)
        const isView = place.kind === "progress"
        const watched = await lastWatched($)
        const text =
            place.kind === "document"
                ? documentText(shown)
                : place.kind === "item"
                  ? itemText(copy)
                  : ""
        const problem =
            place.kind === "document"
                ? (shown.document?.problem ?? null)
                : place.kind === "picker"
                  ? list.problem
                  : place.id === null
                    ? list.problem
                    : shown.problem
        const parts = partsOf(text)
        const part = Math.min(shown.part, parts.length - 1)
        const shownPart = parts[part] ?? ""

        const open = (
            label: string,
            to: Extract<Place, { kind: "item" | "document" }>
        ) => (
            <Button
                key={`open ${to.kind} ${to.kind === "document" ? to.path : to.id}`}
                plain
                onPress={() => move(goTo($, to))}
            >
                {label}
            </Button>
        )

        const opensNothing =
            place.kind === "document" ||
            (place.kind === "item" && !(part === 0 && leadsOn(copy))) ||
            (isView &&
                !opensFromView(copy) &&
                othersShown(watched).every(({ entry }) => entry.item === null))
        const top = (
            <Box flexDirection="column" flexShrink={0}>
                <Text bold wrap="truncate-end">
                    {titleOf(list, place, copy)}
                </Text>
                <Text dimColor wrap="truncate-end">
                    {aboutOf(list, place, copy, shown.isReading)}
                </Text>
                {problem !== null && (
                    <Text color="warning">{clean(problem)}</Text>
                )}
                {!e.props.isFocused && withoutKeyboard({ Text })}
                {toolsOf(
                    { Box, Text, Button },
                    {
                        back,
                        readAgain: async () => {
                            await Promise.all([
                                readAgain($),
                                isView && readWatchedAgain($),
                            ])
                        },
                        grow,
                        part,
                        parts: parts.length,
                        showPart: (next) => move(showPart($, next)),
                    }
                )}
                {e.props.isFocused &&
                    keysLine(
                        { Text },
                        {
                            ...(isView
                                ? {
                                      before: opensNothing
                                          ? ""
                                          : "Tab: choose, Enter: open",
                                      scroll: "PgUp, PgDn",
                                  }
                                : {
                                      scroll: "Up, Down, PgUp, PgDn",
                                      after: opensNothing
                                          ? ""
                                          : "Tab, Enter: open",
                                  }),
                            closesOnEscape,
                            isInline,
                            columns: e.props.bodyColumns,
                        }
                    )}
            </Box>
        )
        const links = (label: string, ids: string[]) =>
            ids.length > 0 && (
                <Box flexDirection="column">
                    <Text dimColor>{label}</Text>
                    {ids.map((id) =>
                        open(`  ${nameOf(list, id)}`, { kind: "item", id })
                    )}
                </Box>
            )
        const documentsOf = ({ id, documents }: ItemCopy) => (
            <Box flexDirection="column">
                <Text dimColor>
                    {documents.length > 0 ? "Documents" : "No documents"}
                </Text>
                {documents.map(({ label, path }) =>
                    open(`  ${label}`, { kind: "document", id, label, path })
                )}
            </Box>
        )
        const rest = (
            <Box
                flexDirection="column"
                rowGap={1}
                paddingTop={isView && isInline ? 0 : 1}
                {...(isFixed
                    ? { overflowY: "scroll" as const, paddingRight: 3 }
                    : {})}
            >
                {place.kind === "picker" &&
                    (await pickerOf($, { Text, Select }, list, (id) =>
                        move(goTo($, { kind: "item", id }))
                    ))}
                {isView && (
                    <Box flexDirection="column" flexShrink={0}>
                        {handParts(
                            { Box, Text },
                            list,
                            hand,
                            handShown(hand, list),
                            copy,
                            watched.readAt ?? hand.refused?.at ?? 0,
                            (label, id) => open(label, { kind: "item", id })
                        )}
                        {copy !== undefined && documentsOf(copy)}
                    </Box>
                )}
                {isView && watched.readAt === null && (
                    <Text>Looking for subagents and other sessions…</Text>
                )}
                {isView &&
                    watched.readAt !== null &&
                    agentParts(
                        { Box, Text },
                        list,
                        watched.agents,
                        watched.readAt
                    )}
                {isView &&
                    watched.readAt !== null &&
                    otherParts(
                        { Box, Text, Button },
                        list,
                        watched,
                        e.props.bodyColumns,
                        (id) => move(goTo($, { kind: "item", id })),
                        (isAll) => showAll($, isAll)
                    )}
                {place.kind === "item" && copy !== undefined && part === 0 && (
                    <Box flexDirection="column" flexShrink={0}>
                        {copy.priority !== null && (
                            <Text>Priority: {copy.priority}</Text>
                        )}
                        {copy.tags.length > 0 && (
                            <Text>Tags: {copy.tags.join(", ")}</Text>
                        )}
                        {links(
                            "Parent",
                            copy.parent === null ? [] : [copy.parent]
                        )}
                        {links("Children", copy.children)}
                        {links("Blocked by", copy.blockedBy)}
                        {documentsOf(copy)}
                    </Box>
                )}
                {shownPart !== "" && <Markdown text={shownPart} />}
            </Box>
        )
        return (
            <Box flexDirection="column">
                {top}
                {rest}
            </Box>
        ) as RenderElement
    })
}

/** Whether an item has something that can be opened from it. */
function leadsOn(copy: ItemCopy | undefined): boolean {
    if (copy === undefined) return false
    const { parent, children } = copy
    return parent !== null || children.length > 0 || opensFromView(copy)
}

/** The same in `/tcw-progress`, which shows no parent and no children. */
function opensFromView(copy: ItemCopy | undefined): boolean {
    return (
        copy !== undefined && copy.blockedBy.length + copy.documents.length > 0
    )
}

/** The items of this project that the waiting questions are about, each once. */
function itemsAskedAbout(questions: QuestionList, list: ItemList): string[] {
    const ids = liveQuestions(questions).flatMap(({ item }) => {
        const known = item === undefined ? undefined : itemNamed(list, item)
        return known === undefined ? [] : [known.id]
    })
    return [...new Set(ids)]
}
