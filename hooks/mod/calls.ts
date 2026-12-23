import type { EngineInterface, On } from "claude-code"

import { stageCommands, stageSkill } from "./commands"
import type { StageCommand } from "./commands"
import { itemInHand, noteCommands } from "./hand"
import { changesItems, knownItems, refreshItems } from "./items"
import { isActive } from "./project"
import { readViewAgain } from "./reading"

/**
 * Hears the shell commands and the two skills that say which item is being worked on. The
 * list of items is read again after a `tcw` command that changed it, also with
 * `hasProgress` off. What a subagent does is not about the item in hand.
 */
export function followCommands(on: On, hasProgress: boolean): void {
    on("tool.call", { tool: /^(?:Bash|PowerShell)$/ }, async ($, e, next) => {
        const command = "command" in e ? String(e.command) : ""
        const isHeard = hasProgress && isActive() && e.agentId === undefined
        const commands =
            isHeard && /tcw/.test(command)
                ? stageCommands(command, await $.session.root())
                : []
        // From before the command, which changes both.
        const list = await knownItems($)
        const hand = await itemInHand($)
        const result = await next(e)
        const after =
            isActive() && changesItems(command) ? refreshItems($) : null
        if (after !== null && hasProgress) void readViewAgain($)
        const isLeft =
            ("run_in_background" in e && e.run_in_background === true) ||
            hasTask(result.result)
        const text = isLeft ? null : (result.deny ?? result.text ?? "")
        void noteCommands($, { commands, list, hand, after, text }).catch(
            notShown
        )
        return result
    })
    if (!hasProgress) return

    on("tool.call", { tool: "Skill" }, async ($, e, next) => {
        if (e.agentId === undefined)
            await noteSkill($, stageSkill(e.skill, e.args ?? ""))
        return next(e)
    })
    // The same two, typed by the person.
    on("command.run", { command: "tcw:stage-prompt" }, async ($, e, next) => {
        await noteSkill($, stageSkill(e.command, e.args))
        return next(e)
    })
    on("command.run", { command: "tcw:stage-subagent" }, async ($, e, next) => {
        await noteSkill($, stageSkill(e.command, e.args))
        return next(e)
    })
}

/** Whether Claude Code went on without waiting for the command, on its own account. */
function hasTask(result: unknown): boolean {
    return (
        typeof result === "object" &&
        result !== null &&
        "backgroundTaskId" in result &&
        result.backgroundTaskId !== undefined
    )
}

async function noteSkill(
    $: EngineInterface,
    loaded: StageCommand | null
): Promise<void> {
    if (!isActive() || loaded === null) return
    void noteCommands($, {
        commands: [loaded],
        list: await knownItems($),
        hand: await itemInHand($),
        after: null,
        text: null,
    }).catch(notShown)
}

/** What cannot be found out, as when Claude Code exits meanwhile, is not shown. */
function notShown(): void {}
