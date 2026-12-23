import { atom, read, update } from "claude-code"
import type { AgentInfo, EngineInterface, On } from "claude-code"

import type { StageCommand } from "./commands"
import { itemNamed, knownItems } from "./items"
import { isActive } from "./project"
import type { AgentRow, AgentsSeen, AgentSeen } from "./types"

/** What the mod saw of each subagent, by its ID. */
const seen = atom({ plugin: "tcw", key: "agents" } as const, {} as AgentsSeen, {
    shape: "agents-1",
})

const NOTHING_SEEN: AgentSeen = { startedAt: null, item: null, stage: null }

async function noteAgent(
    $: EngineInterface,
    id: string,
    change: (last: AgentSeen) => AgentSeen
): Promise<void> {
    await update($, seen, (last) => ({
        ...last,
        [id]: change(last[id] ?? NOTHING_SEEN),
    }))
}

/** Notes when each subagent starts. Claude Code's list of them does not say. */
export function noteStarts(on: On): void {
    on("agent.spawn", async ($, e, next) => {
        const started = await next(e)
        if (isActive() && started.agentId !== undefined) {
            const startedAt = await $.clock.now()
            await noteAgent($, started.agentId, (last) => ({
                ...last,
                startedAt,
            }))
        }
        return started
    })
}

/** Notes the item and the stage that a subagent loaded itself. */
export async function noteAgentCommands(
    $: EngineInterface,
    id: string,
    commands: StageCommand[]
): Promise<void> {
    const list = await knownItems($)
    // A shell variable stands for an item, but names none.
    const last = commands
        .filter(
            ({ name, isDryRun }) =>
                !isDryRun &&
                !name.includes("$") &&
                (list.readAt === null ||
                    itemNamed(list, name) !== undefined ||
                    /^[^/]+\.work\/./.test(name))
        )
        .at(-1)
    if (last === undefined) return
    const { name: item, stage } = last
    const idOf = (name: string | null) =>
        name === null ? null : (itemNamed(list, name)?.id ?? name)
    // A move loads no stage, and the one loaded for another item is not this item's.
    await noteAgent($, id, (last) => ({
        ...last,
        item,
        stage: stage ?? (idOf(last.item) === idOf(item) ? last.stage : null),
    }))
}

/** The calls of the `stage-subagent` skill that run now. */
const handedOver = new Set<AgentSeen>()

/** How Claude Code describes the subagent of that skill. */
const BY_SKILL = /^\/?(?:tcw:)?stage-subagent$/

/**
 * Notes what a `stage-subagent` skill hands over, for as long as `ends` takes. Its subagent
 * gets the stage's text without a command, and raises no `agent.spawn`.
 */
export async function noteHandedOver(
    { name, stage }: StageCommand,
    startedAt: number,
    ends: Promise<unknown>
): Promise<void> {
    const call = { startedAt, item: name, stage }
    handedOver.add(call)
    try {
        await ends
    } catch {
        // It is over all the same.
    } finally {
        handedOver.delete(call)
    }
}

const OVER = ["completed", "failed", "killed"]

/** The subagents that have not ended, and what each is at. */
export async function readAgents($: EngineInterface): Promise<AgentRow[]> {
    // Before the list, so that one that starts meanwhile is not taken for gone.
    const before = Object.keys(await read($, seen))
    const live = (await $.agent.list()).filter(
        ({ status }) => !OVER.includes(status)
    )
    const ids = new Set(live.map(({ id }) => id))
    const gone = before.filter((id) => !ids.has(id))
    const kept = await update($, seen, (last) =>
        gone.some((id) => id in last)
            ? Object.fromEntries(
                  Object.entries(last).filter(([id]) => !gone.includes(id))
              )
            : last
    )
    // With two calls at once, nothing says which subagent is whose.
    const [call, second] = handedOver
    const given = second === undefined ? call : undefined
    return live.map((agent) => {
        const bySkill = BY_SKILL.test(agent.description) ? given : undefined
        const own = kept[agent.id] ?? NOTHING_SEEN
        return {
            id: agent.id,
            name: nameOfAgent(agent),
            state: stateOf(agent),
            startedAt: own.startedAt ?? bySkill?.startedAt ?? null,
            ...(own.item === null && bySkill !== undefined
                ? { item: bySkill.item, stage: bySkill.stage }
                : { item: own.item, stage: own.stage }),
        }
    })
}

function nameOfAgent(agent: AgentInfo & { name?: string }): string {
    return agent.name || agent.description || agent.type
}

function stateOf({ status }: AgentInfo): AgentRow["state"] {
    return status === "waiting" || status === "idle" ? status : "running"
}
