import type { Elements, RenderElement } from "claude-code"

type Drawn = Pick<Elements["terminal"], "Box" | "Text" | "Button">

/** What the buttons at the top of the pane do. One that is null is not drawn. */
export type Tools = {
    back: (() => Promise<void>) | null
    readAgain: () => Promise<void>
    /** Makes the pane take the whole window. */
    grow: (() => Promise<unknown>) | null
    /** Which part of a long text is shown, from 0, and how many there are. */
    part: number
    parts: number
    showPart: (part: number) => Promise<void>
}

/**
 * The key of the button that reads again, where it is the first thing the keyboard can go to.
 * After "back" it has another one, so that Claude Code waits for the drawing in which it is
 * the first before it moves the keyboard there.
 */
export const READ_AGAIN = "read again"

/** The columns at the right that Claude Code keeps of those it says a pane has. */
const KEPT = 3

/** The buttons that every place in the pane has, each with its key. */
export function toolsOf(
    { Box, Text, Button }: Drawn,
    { back, readAgain, grow, part, parts, showPart }: Tools
): RenderElement {
    return (
        <Box columnGap={3} flexWrap="wrap">
            {back !== null && (
                <Button key="back" plain hotkey="b" onPress={back}>
                    back
                </Button>
            )}
            <Button
                key={back === null ? READ_AGAIN : `${READ_AGAIN} after back`}
                plain
                hotkey="r"
                onPress={readAgain}
            >
                read again
            </Button>
            {grow !== null && (
                <Button key="whole window" plain hotkey="w" onPress={grow}>
                    whole window
                </Button>
            )}
            {part + 1 < parts && (
                <Button
                    key="next"
                    plain
                    hotkey="n"
                    onPress={() => showPart(part + 1)}
                >
                    next part
                </Button>
            )}
            {part > 0 && (
                <Button
                    key="previous"
                    plain
                    hotkey="p"
                    onPress={() => showPart(part - 1)}
                >
                    previous part
                </Button>
            )}
            {parts > 1 && (
                <Text dimColor>
                    part {part + 1} of {parts}
                </Text>
            )}
        </Box>
    )
}

/** What a pane without the keyboard says. */
export function withoutKeyboard({ Text }: Pick<Drawn, "Text">): RenderElement {
    return (
        <Text color="suggestion">
            What you type goes to the prompt. To use the keys here, press
            Ctrl+X, then Tab. After that, Ctrl+X, then X closes this.
        </Text>
    )
}

/** What the line of keys of an opened item, document or record depends on. */
export type Keys = {
    /** The keys before those that scroll and after them; empty for none. */
    before?: string
    after?: string
    scroll: string
    closesOnEscape: boolean
    /** Whether the pane is a few rows above the prompt. */
    isInline: boolean
    columns: number
}

/**
 * The line of keys, which ends with what Escape does. Where it is too long it says less of
 * scrolling. If that is too long as well it takes another row, and in a few rows, where it
 * may not, it says nothing of scrolling.
 */
export function keysLine(
    { Text }: Pick<Drawn, "Text">,
    { before = "", after = "", scroll, ...frame }: Keys
): RenderElement {
    const lineOf = (scrolling: string) =>
        [
            before,
            scrolling,
            after,
            `Esc: ${frame.closesOnEscape ? "close" : "prompt"}`,
        ]
            .filter((part) => part !== "")
            .join(" · ")
    const lines = [
        lineOf(`${scroll}: scroll if there is more`),
        lineOf(`${scroll}: scroll`),
        ...(frame.isInline ? [lineOf("")] : []),
    ]
    const room = frame.columns - KEPT
    return (
        <Text dimColor wrap={frame.isInline ? "truncate-end" : "wrap"}>
            {lines.find(({ length }) => length <= room) ?? lines.at(-1)}
        </Text>
    )
}
