import type { On } from "claude-code"

import { stageCommands, stageSkill } from "./commands"
import { noteCommands } from "./hand"
import { changesItems, knownItems, refreshItems } from "./items"
import { isActive } from "./project"

/**
 * Hears the shell commands and the two skills that say which item is being worked on. The
 * list of items is read again after a `tcw` command that changed it, also with
 * `hasProgress` off. What a subagent does is not about the item in hand.
 */
export function followCommands(on: On, hasProgress: boolean): void {
    on("tool.call", { tool: /^(?:Bash|PowerShell)$/ }, async ($, e, next) => {
        const result = await next(e)
        const command = "command" in e ? String(e.command) : ""
        if (!isActive()) return result
        const after = changesItems(command) ? refreshItems($) : null
        if (hasProgress && e.agentId === undefined) {
            const commands = stageCommands(command, await $.session.root())
            void noteCommands($, commands, await knownItems($), after)
        }
        return result
    })
    if (!hasProgress) return

    on("tool.call", { tool: "Skill" }, async ($, e, next) => {
        const loaded = stageSkill(e.skill, e.args ?? "")
        if (isActive() && loaded !== null && e.agentId === undefined)
            void noteCommands($, [loaded], await knownItems($), null)
        return next(e)
    })
    // The same two, typed by the person.
    on("command.run", { command: "tcw:stage-prompt" }, async ($, e, next) => {
        const loaded = stageSkill(e.command, e.args)
        if (isActive() && loaded !== null)
            void noteCommands($, [loaded], await knownItems($), null)
        return next(e)
    })
    on("command.run", { command: "tcw:stage-subagent" }, async ($, e, next) => {
        const loaded = stageSkill(e.command, e.args)
        if (isActive() && loaded !== null)
            void noteCommands($, [loaded], await knownItems($), null)
        return next(e)
    })
}
