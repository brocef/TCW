import type { Elements, RenderElement } from "claude-code"

type Drawn = Pick<Elements["terminal"], "Box" | "Text" | "Button">

/** What the buttons at the top of the pane do. One that is null is not drawn. */
export type Tools = {
    back: (() => Promise<void>) | null
    readAgain: (() => Promise<void>) | null
    /** Makes the pane take the whole window. */
    grow: (() => Promise<unknown>) | null
    /** Which part of a long text is shown, from 0, and how many there are. */
    part: number
    parts: number
    showPart: (part: number) => Promise<void>
}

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
            {readAgain !== null && (
                <Button key="read again" plain hotkey="r" onPress={readAgain}>
                    read again
                </Button>
            )}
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
            What you type goes to the prompt. To use the keys here, empty the
            prompt and press Ctrl+X, then Tab. After that, Ctrl+X, then X closes
            this.
        </Text>
    )
}
