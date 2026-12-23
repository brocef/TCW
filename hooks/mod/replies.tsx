import type { On, RenderElement } from "claude-code"

import { knownItems } from "./items"
import { mentionsIn } from "./mentions"
import { openPane } from "./pane"
import { PART_LENGTH } from "./parts"
import { isActive } from "./project"
import { replyMark, showsLinks } from "./terminals"
import type { ListedItem } from "./types"

/** Claude Code refuses to draw more than 100,000 characters of a mod's at once. */
const LARGEST_DRAWING = 99_000

/** A reply's text with titles, and which item each link that was added opens. */
export type Marked = { text: string; opens: Record<string, string> }

/**
 * Adds an item's title after its first mention in a block of a reply. Where links
 * can be shown, the mention also becomes one. Code, links and addresses that Claude
 * wrote stay as they are.
 */
export function withTitles(
    text: string,
    items: readonly ListedItem[],
    isLinking: boolean
): Marked {
    const opens: Record<string, string> = {}
    const seen = new Set<string>()
    let marked = ""
    let at = 0
    for (const { item, start, end, isInCode } of mentionsIn(text, items)) {
        if (isInCode || seen.has(item.id) || item.title.trim() === "") continue
        seen.add(item.id)
        const name = text.slice(start, end)
        // A link Claude wrote to the same address must go on opening it.
        const address =
            isLinking && !text.includes(item.address ?? "")
                ? item.address
                : null
        if (address !== null) opens[address] = item.id
        // In angle brackets, so that a bracket in a folder's name does not end it.
        // Claude Code gives a click the address with its brackets not encoded.
        const mention = address === null ? name : `[${name}](<${address}>)`
        marked += `${text.slice(at, start)}${mention} (*${plain(item.title)}*)`
        at = end
    }
    return { text: marked + text.slice(at), opens }
}

/** A title as Markdown that draws exactly its characters. */
function plain(title: string): string {
    return title.trim().replace(/[\\`*_[\]<>|~&]/g, "\\$&")
}

export function drawTitles(on: On): void {
    on("ui.render", { component: "AssistantMessage" }, async ($, e, next) => {
        if (!isActive()) return next(e)
        const { text, isFirstOfReply, isSummary } = e.props
        const { items } = await knownItems($)
        const columns = e.viewport?.columns
        // A summary carries a mark of its own that only Claude Code can draw.
        const isLinking =
            e.surface === "terminal" &&
            e.viewport?.isFullscreen === true &&
            isSummary !== true &&
            text.length <= PART_LENGTH &&
            showsLinks()
        const { text: marked, opens } = withTitles(text, items, isLinking)
        if (marked === text) return next(e)
        const links = Object.keys(opens)
        if (
            links.length === 0 ||
            e.surface !== "terminal" ||
            columns === undefined ||
            marked.length > LARGEST_DRAWING
        ) {
            const titled = withTitles(text, items, false).text
            return next({ ...e, props: { ...e.props, text: titled } })
        }
        // Only a drawing of the mod's own can say what a click does, and it has to
        // draw the mark that opens a reply itself. It is one plain drawing on
        // purpose: laying links over Claude Code's own drawing left mixed-up text
        // on the screen after the window changed size.
        const { Box, Text, Markdown } = $.ui.resolve(e)
        return (
            <Box flexDirection="row" marginTop={1}>
                <Box width={2} flexShrink={0}>
                    <Text color="text">
                        {isFirstOfReply ? replyMark() : " "}
                    </Text>
                </Box>
                <Box flexDirection="column" flexGrow={1} flexShrink={1}>
                    <Markdown
                        key="reply"
                        text={marked}
                        pressableLinks={links}
                        onLinkPress={async ({ href }) => {
                            const id = opens[href]
                            if (id === undefined) return
                            await openPane(
                                $,
                                { kind: "item", id },
                                { isFullscreen: true, columns }
                            )
                        }}
                    />
                </Box>
            </Box>
        ) as RenderElement
    })
}
