import type { Elements, RenderElement } from "claude-code"

import type { Shown } from "./hand"
import { folderOf, itemNamed } from "./items"
import { agoOf, clean, nameOf, timeOf } from "./texts"
import type { AgentRow, Hand, ItemCopy, ItemList } from "./types"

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

/** The second part of the view: the subagents that have not ended. */
export function agentParts(
    { Box, Text }: Drawn,
    list: ItemList,
    agents: AgentRow[],
    now: number
): RenderElement {
    return (
        <Box flexDirection="column" flexShrink={0}>
            <Text dimColor>Subagents</Text>
            {agents.length === 0 && <Text> No subagent is at work.</Text>}
            {agents.map((agent) => (
                <Text key={agent.id} wrap="truncate-end">
                    {`  ${agentRow(list, agent, now)}`}
                </Text>
            ))}
        </Box>
    )
}

function agentRow(list: ItemList, agent: AgentRow, now: number): string {
    const { name, state, startedAt, item, stage } = agent
    const work =
        item === null ? "" : `${shortNameOf(list, item)} ${stage ?? ""}`
    return clean(
        [
            name.replace(/\s+/g, " "),
            state,
            startedAt === null ? "" : `started ${agoOf(now - startedAt)} ago`,
            work.trim(),
        ]
            .filter((word) => word !== "")
            .join(" · ")
    )
}

/** An item's key, or its folder's name where it has none or is another project's. */
export function shortNameOf(list: ItemList, name: string): string {
    const item = itemNamed(list, name)
    return item?.key ?? folderOf(item?.id ?? name)
}
