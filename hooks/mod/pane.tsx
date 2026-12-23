import type {
    CommandPresentation,
    EngineInterface,
    On,
    RenderElement,
} from "claude-code"

import { itemNamed, knownItems, readItemsIfNone } from "./items"
import { partsOf } from "./parts"
import { pickerOf } from "./picker"
import { isActive } from "./project"
import {
    copyOf,
    goBack,
    goTo,
    placeOf,
    readAgain,
    readPlace,
    shownInPane,
    showPart,
    startAt,
} from "./reading"
import {
    aboutOf,
    clean,
    documentText,
    itemText,
    nameOf,
    titleOf,
} from "./texts"
import type { Place } from "./types"

const PANE = "tcw"
const COMMAND = "tcw-work-item"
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

/** Where the pane was when it was last drawn. */
let seat = ""

export async function addCommand($: EngineInterface): Promise<void> {
    await $.command.register({
        name: COMMAND,
        description: "Read a TCW work item and its documents",
        argumentHint: "[item]",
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
    // Not waited for: the pane says that it is reading.
    void readPlace($)
    return opened.isPlaced ? undefined : opened.reason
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
        return problem === undefined
            ? {}
            : { text: `The pane could not be opened: ${problem}` }
    })

    on("ui.render", { component: "Pane", requestId: PANE }, async ($, e) => {
        const { Box, Text, Button, Markdown, Select } = $.ui.resolve(e)
        seat = e.props.placement
        const shown = await shownInPane($)
        const list = await knownItems($)
        const place = placeOf(shown)
        if (place === undefined) return <Text dimColor>Nothing to show.</Text>
        const copy =
            place.kind === "picker" ? undefined : copyOf(shown, place.id)
        const text =
            place.kind === "document" ? documentText(shown) : itemText(copy)
        const problem =
            place.kind === "document"
                ? (shown.document?.problem ?? null)
                : place.kind === "picker"
                  ? list.problem
                  : shown.problem
        // Claude Code refuses the whole window while the prompt holds text.
        const canGrow =
            isSince(FILLS_THE_WINDOW_SINCE) &&
            e.props.placement === "inline" &&
            e.props.isFocused &&
            e.viewport?.isFullscreen === true
        const parts = partsOf(text)
        const part = Math.min(shown.part, parts.length - 1)
        const isFixed =
            isSince(SCROLLS_A_PART_SINCE) &&
            e.props.scroll.bodyRows >= ROWS_FOR_A_FIXED_TOP

        const move = async (step: Promise<void>) => {
            await step
            await scrollToTop($)
        }
        const open = (
            label: string,
            to: Exclude<Place, { kind: "picker" }>
        ) => (
            <Button
                key={`open ${to.kind} ${to.kind === "document" ? to.path : to.id}`}
                plain
                onPress={() => move(goTo($, to))}
            >
                {label}
            </Button>
        )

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
                {!e.props.isFocused && (
                    <Text color="suggestion">
                        For the keyboard here, press Ctrl+X then Tab once the
                        prompt is empty. Ctrl+X then X closes this.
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
                    <Button
                        key="read again"
                        plain
                        hotkey="r"
                        onPress={() => readAgain($)}
                    >
                        read again
                    </Button>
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
                        Up, Down, PgUp, PgDn: scroll · Tab, Enter: open · Esc:
                        prompt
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
        const rest = (
            <Box
                flexDirection="column"
                rowGap={1}
                paddingTop={1}
                {...(isFixed
                    ? { overflowY: "scroll" as const, paddingRight: 3 }
                    : {})}
            >
                {place.kind === "picker" &&
                    (await pickerOf($, { Text, Select }, list, (id) =>
                        move(goTo($, { kind: "item", id }))
                    ))}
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
                {parts[part] !== "" && <Markdown text={parts[part] ?? ""} />}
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

/** A new place is read from its top. Where a surface cannot scroll, it just stays. */
async function scrollToTop($: EngineInterface): Promise<void> {
    try {
        await $.ui.scroll({ in: PANE, to: "start" })
    } catch {
        // The place has changed already, which is what the person asked for.
    }
}
