import type { EngineInterface, On } from "claude-code"

import { noteAgentCommands, noteHandedOver, noteStarts } from "./agents"
import { stageCommands, stageSkill } from "./commands"
import type { StageCommand } from "./commands"
import { itemInHand, noteCommands } from "./hand"
import { changesItems, knownItems, refreshItems } from "./items"
import { noteChoice } from "./noticing"
import { isActive } from "./project"
import { readViewAgain } from "./reading"

/**
 * Hears the shell commands and the two skills that say which item is being worked on. The
 * list of items is read again after a `tcw` command that changed it, also with
 * `hasProgress` off. What a subagent runs is its own, and not about the item in hand. With
 * `hasChoices`, a choice that Claude asks about several items is noticed too.
 */
export function followCommands(
    on: On,
    hasProgress: boolean,
    hasChoices: boolean
): void {
    on("tool.call", { tool: /^(?:Bash|PowerShell)$/ }, async ($, e, next) => {
        const command = "command" in e ? String(e.command) : ""
        const isHeard = hasProgress && isActive()
        const commands =
            isHeard && /tcw/.test(command)
                ? stageCommands(
                      command,
                      await $.session.root(),
                      await $.session.cwd()
                  )
                : []
        // From before the command, which changes both.
        const list = await knownItems($)
        const hand = await itemInHand($)
        const isOwn = e.agentId === undefined
        const folder =
            hasChoices && isOwn && /choice/.test(command)
                ? await $.session.cwd()
                : null
        const result = await next(e)
        const isLeft =
            ("run_in_background" in e && e.run_in_background === true) ||
            hasTask(result.result)
        const text = isLeft ? null : (result.deny ?? result.text ?? "")
        if (e.agentId !== undefined)
            await noteAgentCommands($, e.agentId, commands)
        const isDone = result.deny === undefined && result.isError !== true
        const goOn = () => {
            if (folder !== null && isDone) noteChoice($, command, folder)
            const after = changesItems(command) ? refreshItems($) : null
            if (after !== null && hasProgress)
                void readViewAgain($).catch(notShown)
            if (isOwn)
                void noteCommands($, {
                    commands,
                    list,
                    hand,
                    after,
                    text,
                }).catch(notShown)
        }
        // Once this call is over. When the person interrupts a call, as with Escape at the
        // permission question, Claude Code stops all that was started before its end.
        if (isActive()) $.clock.after(0, goOn)
        return result
    })
    if (!hasProgress) return

    on("tool.call", { tool: "Skill" }, async ($, e, next) => {
        const loaded = stageSkill(e.skill, e.args ?? "")
        if (!isActive() || loaded === null) return next(e)
        if (e.agentId === undefined) await noteSkill($, loaded)
        else if (!HANDS_OVER.test(e.skill))
            await noteAgentCommands($, e.agentId, [loaded])
        const called = next(e)
        if (HANDS_OVER.test(e.skill) && e.agentId === undefined)
            void noteHandedOver(loaded, await $.clock.now(), called)
        return called
    })
    // The same two, typed by the person.
    on("command.run", { command: "tcw:stage-prompt" }, async ($, e, next) => {
        const loaded = stageSkill(e.command, e.args)
        if (isActive() && loaded !== null) await noteSkill($, loaded)
        return next(e)
    })
    on("command.run", { command: "tcw:stage-subagent" }, async ($, e, next) => {
        const loaded = stageSkill(e.command, e.args)
        if (!isActive() || loaded === null) return next(e)
        await noteSkill($, loaded)
        const called = next(e)
        void noteHandedOver(loaded, await $.clock.now(), called)
        return called
    })
    noteStarts(on)
}

/** The skill whose call lasts as long as the subagent that it starts. */
const HANDS_OVER = /stage-subagent$/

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
    loaded: StageCommand
): Promise<void> {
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
