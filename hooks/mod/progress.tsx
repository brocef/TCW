import type { Elements, RenderElement } from "claude-code"

import type { Shown } from "./hand"
import { folderOf, itemNamed } from "./items"
import { agoOf, clean, momentOf, nameOf, shortName, workOf } from "./texts"
import type {
    AgentRow,
    Hand,
    ItemCopy,
    ItemList,
    OtherRow,
    Watched,
} from "./types"

// Written here, since the formatter would take the first of the two spaces out of a tag.
const NO_AGENT = "  No subagent is at work."
const NO_OTHER = "  No other session is known."

/** The columns at the right that Claude Code 2.1.357 keeps of those it says a pane has. */
const KEPT = 3

type Drawn = Pick<Elements["terminal"], "Box" | "Text">

/** The first part of the view above the item's documents: how its work stands. */
export function handParts(
    { Box, Text }: Drawn,
    list: ItemList,
    { refused }: Hand,
    shown: Shown | null,
    copy: ItemCopy | undefined,
    now: number,
    linkTo: (label: string, id: string) => RenderElement
): RenderElement {
    if (shown === null)
        return (
            <Text>
                This session has no work item now. It gets one when you type,
                for example, /tcw:stage-prompt spec and the item's name, or when
                Claude loads a stage's instructions or moves an item to another
                stage.
            </Text>
        )
    const blockers = copy?.blockedBy ?? []
    return (
        <Box flexDirection="column" flexShrink={0}>
            {refused !== null && (
                <Box flexDirection="column" paddingBottom={1}>
                    <Text color="warning">
                        {`The last move did not change the stage, at ${momentOf(refused.at, now)}:`}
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
            {agents.length === 0 && <Text>{NO_AGENT}</Text>}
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
function shortNameOf(list: ItemList, name: string): string {
    const item = itemNamed(list, name)
    return item?.key ?? shortName(item?.id ?? name)
}

/** The other sessions that the person asked for: of this project, or of all. */
export function othersShown({ others, isAll, project }: Watched): OtherRow[] {
    return others.filter(
        ({ entry }) => isAll || project === null || entry.project === project
    )
}

/** The third part of the view: what the person's other sessions are at. */
export function otherParts(
    { Box, Text, Button }: Drawn & Pick<Elements["terminal"], "Button">,
    list: ItemList,
    watched: Watched,
    columns: number,
    open: (id: string) => Promise<void>,
    turn: (isAll: boolean) => Promise<void>
): RenderElement {
    const { problems, project } = watched
    const now = watched.readAt ?? 0
    // While this project is not known, no session can be told to be of it.
    const isAll = watched.isAll || project === null
    const rows = othersShown(watched)
    const said = [
        problems.project !== null &&
            `Your other sessions cannot see this one: ${problems.project}`,
        problems.store !== null &&
            `What sessions tell each other could not be read or written: ${problems.store}`,
        problems.sessions !== null &&
            `What these sessions are doing is not known: ${problems.sessions}`,
    ].filter((problem) => problem !== false)
    return (
        <Box flexDirection="column" flexShrink={0}>
            <Text dimColor>
                {`Other sessions of ${isAll ? "all projects" : "this project"}`}
            </Text>
            {said.map((problem) => (
                <Text key={problem} color="warning">
                    {clean(problem)}
                </Text>
            ))}
            {rows.length === 0 && <Text>{NO_OTHER}</Text>}
            {rows.map((row) => (
                <Box key={row.id} flexDirection="column">
                    {row.entry.item === null ? (
                        <Text>{`  ${otherRow(list, row)}`}</Text>
                    ) : (
                        <Button
                            key={`session ${row.id}`}
                            plain
                            onPress={() => open(row.entry.item ?? "")}
                        >
                            {`  ${otherRow(list, row)}`}
                        </Button>
                    )}
                    <Text
                        dimColor
                    >{`    ${whereOf(row, now, columns - 4 - KEPT)}`}</Text>
                </Box>
            ))}
            {project !== null && (
                <Button key="all" plain hotkey="a" onPress={() => turn(!isAll)}>
                    {isAll ? "show this project only" : "show all projects"}
                </Button>
            )}
        </Box>
    )
}

function otherRow(
    list: ItemList,
    { entry, state, waitingFor }: OtherRow
): string {
    const { item, openQuestions = 0 } = entry
    const waiting = waitingFor === null ? "waiting" : `waiting: ${waitingFor}`
    return clean(
        [
            item === null
                ? "no work item"
                : workOf(shortNameOf(list, item), entry),
            state === "waiting"
                ? waiting
                : state === "gone"
                  ? "ended without closing"
                  : (state ?? ""),
            openQuestions === 0
                ? ""
                : `${openQuestions} open question${openQuestions === 1 ? "" : "s"}`,
        ]
            .filter((word) => word !== "")
            .join(" · ")
    )
}

/** When a session wrote its entry, and its folder, of which the end says most. */
function whereOf({ entry }: OtherRow, now: number, columns: number): string {
    const time = `as of ${momentOf(entry.at, now)} · `
    const folder = clean(entry.folder).replace(/\s/g, " ")
    const room = Math.max(10, columns - time.length)
    return time + (folder.length > room ? `…${folder.slice(1 - room)}` : folder)
}
