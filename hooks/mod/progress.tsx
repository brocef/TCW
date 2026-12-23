import type { Elements, RenderElement } from "claude-code"

import type { Shown } from "./hand"
import { itemNamed } from "./items"
import { nameOf, timeOf } from "./texts"
import type { Hand, ItemCopy, ItemList } from "./types"

type Drawn = Pick<Elements["terminal"], "Box" | "Text">

/** The first part of the view above the item's documents: how its work stands. */
export function handParts(
    { Box, Text }: Drawn,
    list: ItemList,
    { refused }: Hand,
    shown: Shown | null,
    copy: ItemCopy | undefined,
    linkTo: (label: string, id: string) => RenderElement
): RenderElement {
    if (shown === null)
        return (
            <Text>
                No work item is in hand. One is as soon as Claude or you load a
                stage's instructions, or Claude moves an item with tcw.
            </Text>
        )
    const blockers = copy?.blockedBy ?? []
    return (
        <Box flexDirection="column" flexShrink={0}>
            {refused !== null && (
                <Box flexDirection="column" paddingBottom={1}>
                    <Text color="warning">
                        {`The last move did not change the stage, at ${timeOf(refused.at)}:`}
                    </Text>
                    <Text>
                        {refused.said || "The command printed nothing."}
                    </Text>
                </Box>
            )}
            {blockers.length > 0 && <Text dimColor>Blocked by</Text>}
            {blockers.map((id) => linkTo(`  ${blockerName(list, id)}`, id))}
        </Box>
    )
}

/** A blocker with its stage. One the list does not hold, as another project's, has none. */
function blockerName(list: ItemList, id: string): string {
    const stage = itemNamed(list, id)?.stage
    return nameOf(list, id) + (stage === undefined ? "" : ` (${stage})`)
}
