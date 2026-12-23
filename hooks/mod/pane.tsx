import type {
    CommandPresentation,
    EngineInterface,
    On,
    RenderElement,
    RenderSurface,
} from "claude-code"

import { itemNamed, knownItems, readItemsIfNone } from "./items"
import { keptQuestions } from "./kept"
import { questionParts, questionsOf } from "./listing"
import { partsOf } from "./parts"
import { pickerOf } from "./picker"
import { isActive } from "./project"
import { liveQuestions } from "./questions"
import {
    copyOf,
    goBack,
    goTo,
    noteSeat,
    placeOf,
    readAgain,
    readPlace,
    shownInPane,
    showPart,
    startAt,
} from "./reading"
import { bringBack } from "./saved"
import {
    aboutOf,
    clean,
    countsOf,
    documentText,
    itemText,
    nameOf,
    titleOf,
} from "./texts"
import type { ItemList, Place, QuestionList } from "./types"

const PANE = "tcw"
const COMMAND = "tcw-work-item"
const QUESTIONS_COMMAND = "tcw-questions"
/** Escape then closes the pane: it covers the chat. */
const WHOLE_WINDOW = { placement: "full", closeOnEscape: true } as const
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

export async function addQuestionsCommand($: EngineInterface): Promise<void> {
    await $.command.register({
        name: QUESTIONS_COMMAND,
        description:
            "Read the questions that wait for you, or bring the last session's back",
        argumentHint: "[back]",
        immediate: true,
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
    })
    await noteSeat($, isBeside && opened.isPlaced)
    // Not waited for: the pane says that it is reading.
    void readPlace($)
    return opened.isPlaced ? undefined : opened.reason
}

/** Whether the person sees the questions beside the chat. */
export async function hasQuestionsBeside(
    $: EngineInterface,
    surface: RenderSurface
): Promise<boolean> {
    const shown = await shownInPane($)
    if (placeOf(shown)?.kind !== "questions") return false
    // A window made narrow moves the pane from beside the chat into a few rows above the
    // prompt, and a wide one moves it back. Claude Code draws the pane first and then
    // the strip, which is what asks here. A drawing may not keep where it was itself.
    const isMoved = surface === "terminal" && seat !== ""
    if (!(isMoved ? seat === "dock" : shown.isBeside)) return false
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
        return answerOf(
            await openPane($, { kind: "questions" }, e.presentation)
        )
    })

    // The strip above the prompt comes back when the pane beside the chat is gone.
    on("ui.close", async ($, e, next) => {
        const closed = await next(e)
        if (e.id === PANE) {
            seat = ""
            await noteSeat($, false)
        }
        return closed
    })
}

/** Closes the pane if the questions are in it, once the list has been turned off. */
export async function closeOnQuestions($: EngineInterface): Promise<void> {
    const { trail } = await shownInPane($)
    if (trail.some(({ kind }) => kind === "questions"))
        await $.ui.close({ id: PANE })
}

function answerOf(problem: string | undefined): { text?: string } {
    return problem === undefined
        ? {}
        : { text: `The pane could not be opened: ${problem}` }
}

export function drawPane(on: On): void {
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

    on("ui.render", { component: "Pane", requestId: PANE }, async ($, e) => {
        const { Box, Text, Button, Markdown, Select } = $.ui.resolve(e)
        seat = e.props.placement
        const shown = await shownInPane($)
        const list = await knownItems($)
        const place = placeOf(shown)
        if (place === undefined) return <Text dimColor>Nothing to show.</Text>
        const copy = "id" in place ? copyOf(shown, place.id) : undefined
        const questions = await keptQuestions($)
        const text =
            place.kind === "document" ? documentText(shown) : itemText(copy)
        const waiting = liveQuestions(questions)
        const counts = countsOf(waiting)
        const problem =
            place.kind === "document"
                ? (shown.document?.problem ?? null)
                : place.kind === "picker"
                  ? list.problem
                  : place.kind === "questions"
                    ? null
                    : shown.problem
        // Claude Code refuses the whole window while the prompt holds text.
        const canGrow =
            isSince(FILLS_THE_WINDOW_SINCE) &&
            e.props.placement === "inline" &&
            e.props.isFocused &&
            e.viewport?.isFullscreen === true
        // The questions are not one text: each is drawn by itself.
        const parts =
            place.kind === "questions"
                ? questionParts(questions)
                : partsOf(text)
        const part = Math.min(shown.part, parts.length - 1)
        const shownPart = parts[part] ?? ""
        const isFixed =
            isSince(SCROLLS_A_PART_SINCE) &&
            e.props.scroll.bodyRows >= ROWS_FOR_A_FIXED_TOP

        // Above the prompt the pane is a few rows, so the questions come first there.
        const isShort =
            place.kind === "questions" && e.props.placement === "inline"

        const move = async (step: Promise<void>) => {
            await step
            await scrollToTop($)
        }
        const open = (label: string, to: Extract<Place, { id: string }>) => (
            <Button
                key={`open ${to.kind} ${to.kind === "document" ? to.path : to.id}`}
                plain
                onPress={() => move(goTo($, to))}
            >
                {label}
            </Button>
        )

        // The other places always hold something to open.
        const opensNothing =
            place.kind === "questions" &&
            itemsAskedAbout(questions, list).length === 0
        // Beside the chat it stays open, and Escape goes back to the prompt.
        const closesOnEscape =
            e.props.placement === "inline" || e.props.placement === "full"
        const top = (
            <Box flexDirection="column" flexShrink={0}>
                <Text bold wrap="truncate-end">
                    {titleOf(list, place, copy)}
                    {isShort && `: ${counts}`}
                </Text>
                {!isShort && (
                    <Text dimColor wrap="truncate-end">
                        {place.kind === "questions"
                            ? counts
                            : aboutOf(list, place, copy, shown.isReading)}
                    </Text>
                )}
                {problem !== null && (
                    <Text color="warning">{clean(problem)}</Text>
                )}
                {place.kind === "questions" && waiting[0] !== undefined && (
                    <Text>
                        To answer, type its number and your answer in the
                        prompt, such as: {waiting[0].number}. Yes
                    </Text>
                )}
                {!e.props.isFocused && (
                    <Text color="suggestion">
                        What you type goes to the prompt. To use the keys here,
                        empty the prompt and press Ctrl+X, then Tab. After that,
                        Ctrl+X, then X closes this.
                    </Text>
                )}
                <Box columnGap={3} flexWrap="wrap">
                    {shown.trail.length > 1 && (
                        <Button
                            key="back"
                            plain
                            hotkey="b"
                            onPress={() => move(goBack($))}
                        >
                            back
                        </Button>
                    )}
                    {place.kind !== "questions" && (
                        <Button
                            key="read again"
                            plain
                            hotkey="r"
                            onPress={() => readAgain($)}
                        >
                            read again
                        </Button>
                    )}
                    {canGrow && (
                        <Button
                            key="whole window"
                            plain
                            hotkey="w"
                            onPress={() =>
                                $.ui.open({
                                    id: PANE,
                                    title: "TCW",
                                    focus: true,
                                    ...WHOLE_WINDOW,
                                })
                            }
                        >
                            whole window
                        </Button>
                    )}
                    {part + 1 < parts.length && (
                        <Button
                            key="next"
                            plain
                            hotkey="n"
                            onPress={() => move(showPart($, part + 1))}
                        >
                            next part
                        </Button>
                    )}
                    {part > 0 && (
                        <Button
                            key="previous"
                            plain
                            hotkey="p"
                            onPress={() => move(showPart($, part - 1))}
                        >
                            previous part
                        </Button>
                    )}
                    {parts.length > 1 && (
                        <Text dimColor>
                            part {part + 1} of {parts.length}
                        </Text>
                    )}
                </Box>
                {e.props.isFocused && (
                    <Text dimColor wrap="truncate-end">
                        Up, Down, PgUp, PgDn: scroll if there is more
                        {opensNothing ? "" : " · Tab, Enter: open"} · Esc:{" "}
                        {closesOnEscape ? "close" : "prompt"}
                    </Text>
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
        const itemsAsked =
            place.kind === "questions" &&
            part === 0 &&
            links("Work items", itemsAskedAbout(questions, list))
        const rest = (
            <Box
                flexDirection="column"
                rowGap={1}
                paddingTop={isShort ? 0 : 1}
                {...(isFixed
                    ? { overflowY: "scroll" as const, paddingRight: 3 }
                    : {})}
            >
                {place.kind === "picker" &&
                    (await pickerOf($, { Text, Select }, list, (id) =>
                        move(goTo($, { kind: "item", id }))
                    ))}
                {!isShort && itemsAsked}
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
                        <Text dimColor>
                            {copy.documents.length > 0
                                ? "Documents"
                                : "No documents"}
                        </Text>
                        {copy.documents.map(({ label, path }) =>
                            open(`  ${label}`, {
                                kind: "document",
                                id: copy.id,
                                label,
                                path,
                            })
                        )}
                    </Box>
                )}
                {typeof shownPart === "string"
                    ? shownPart !== "" && <Markdown text={shownPart} />
                    : questionsOf(
                          { Box, Text, Markdown },
                          questions,
                          shownPart,
                          isShort ? 0 : 1
                      )}
                {isShort && itemsAsked}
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

/** The items of this project that the waiting questions are about, each once. */
function itemsAskedAbout(questions: QuestionList, list: ItemList): string[] {
    const ids = liveQuestions(questions).flatMap(({ item }) => {
        const known = item === undefined ? undefined : itemNamed(list, item)
        return known === undefined ? [] : [known.id]
    })
    return [...new Set(ids)]
}

/** A new place is read from its top. Where a surface cannot scroll, it just stays. */
async function scrollToTop($: EngineInterface): Promise<void> {
    try {
        await $.ui.scroll({ in: PANE, to: "start" })
    } catch {
        // The place has changed already, which is what the person asked for.
    }
}
