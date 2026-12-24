import type { EngineInterface, Register } from "claude-code"

import { stayOnEntry } from "./browse"
import { whenAListChanges } from "./changed"
import { followCommands } from "./calls"
import { answerTools, refuseTools, registerTools } from "./asking"
import { refreshItems, whenItemsChange } from "./items"
import { keepTyped, whenQuestionsChange } from "./kept"
import { drawLabel } from "./label"
import {
    noteMessage,
    removeEntry,
    removeOwnEntry,
    renewEntry,
    whenEntryIsDue,
    writeEntry,
} from "./entries"
import { followHand, idInHand, whenHandChanges } from "./hand"
import { holdQuestions } from "./holding"
import { forgetTexts } from "./mentions"
import {
    addBrowseCommand,
    addChoicesCommand,
    addCommand,
    addProgressCommand,
    addQuestionsCommand,
    closeLeftOpen,
    closeOn,
    drawPane,
    followKeyboard,
    learnVersion,
    openBrowse,
    openChoices,
    openProgress,
    openQuestions,
} from "./pane"
import { tellOfChoice } from "./noticing"
import { isFromPerson, noteAnswers, repeatAfterCompaction } from "./notes"
import { followMentions } from "./picker"
import { enterProject, isActive } from "./project"
import { forgetReads, turnViewTo } from "./reading"
import { drawTitles } from "./replies"
import {
    endConversation,
    meetConversation,
    removeOldFiles,
    saveAnswers,
} from "./saved"
import { drawStrip } from "./strip"
import { suggestArguments } from "./suggest"
import { learnTerminal } from "./terminals"
import { watchView } from "./watch"

/**
 * TCW's own interface inside Claude Code. Each part of it is in a file of its
 * own; this one only says when they start.
 */
export const register: Register = (on, options) => {
    const isOn = options.interface !== false
    const hasQuestions = isOn && options.questions !== false
    const hasProgress = isOn && options.progress !== false
    const hasChoices = isOn && options.choices !== false

    // Changing a setting has Claude Code load the mod again.
    if (!hasQuestions) refuseTools(on)

    // A session that already has a screen when it starts: the terminal.
    on("session.start", async ($, e, next) => {
        if (e.surface !== null && isOn)
            await start($, hasQuestions, hasProgress, hasChoices)
        else if (e.surface !== null) leave($)
        return next(e)
    })

    // One whose screen joins later: the desktop app and VS Code. Under
    // `claude -p` no screen ever does, so nothing starts there.
    on("session.attach", async ($, e, next) => {
        if (isOn) await start($, hasQuestions, hasProgress, hasChoices)
        else leave($)
        return next(e)
    })
    if (!isOn) return

    // `/clear`, for one, ends a conversation and not the program.
    on("session.end", async ($, e, next) => {
        forgetTexts()
        if (isActive())
            await Promise.all([
                hasQuestions && endConversation($),
                hasProgress && removeEntry($, e.sessionId),
            ])
        return next(e)
    })

    // Claude Code refuses a mod that has two of these.
    on("prompt.submit", async ($, e, next) => {
        if (!isActive() || !isFromPerson(e)) return next(e)
        if (hasProgress) {
            await noteMessage($)
            renewEntry()
        }
        return hasQuestions ? noteAnswers($, e, next) : next(e)
    })

    followCommands(on, hasProgress, hasChoices)
    followMentions(on)
    drawPane(on, hasProgress)
    openBrowse(on)
    followKeyboard(on)
    holdQuestions(on)
    suggestArguments(on)
    if (options.titles_in_replies !== false) drawTitles(on)
    if (hasQuestions) {
        answerTools(on)
        repeatAfterCompaction(on)
        drawStrip(on)
        openQuestions(on)
    }
    if (hasChoices) {
        tellOfChoice(on)
        openChoices(on)
    }
    if (hasProgress) {
        drawLabel(on)
        openProgress(on)
    }
}

/**
 * What is left to do with all of this turned off, perhaps just now: other sessions may still
 * read what this one wrote before, and the pane may still be open.
 */
function leave($: EngineInterface): void {
    void removeOwnEntry($)
    void closeLeftOpen($)
}

async function start(
    $: EngineInterface,
    hasQuestions: boolean,
    hasProgress: boolean,
    hasChoices: boolean
): Promise<void> {
    if (!(await enterProject($))) return
    // Claude Code draws before a session starts, when the mod draws nothing yet. Outside
    // fullscreen display mode it would draw again only at the next message.
    $.ui.invalidate("ui.render")
    await addCommand($)
    await addBrowseCommand($)
    whenAListChanges(() => void stayOnEntry($))
    if (hasQuestions) {
        await addQuestionsCommand($)
        await registerTools($)
        await meetConversation($)
        // Loading the mod again ended the timer that would have kept what was typed last.
        await keepTyped($)
        void saveAnswers($)
    }
    if (hasChoices) await addChoicesCommand($)
    if (hasProgress) {
        await addProgressCommand($)
        whenItemsChange((list) => void followHand($, list))
        whenHandChanges((hand) => {
            void turnViewTo($, idInHand(hand))
            void writeEntry($, hasQuestions, { hand })
        })
        whenQuestionsChange(
            (questions) => void writeEntry($, hasQuestions, { questions })
        )
        whenEntryIsDue(() => void writeEntry($, hasQuestions, null))
        renewEntry()
    }
    // Also with the list turned off, so that no file stays for good.
    void removeOldFiles($)
    await learnTerminal($)
    await learnVersion($)
    await forgetReads($)
    // Loading the mod again ended its timer, and left the pane open.
    if (hasProgress) void watchView($)
    // Not waited for: in Jira mode the list takes seconds.
    void refreshItems($)
    if (!hasQuestions) await closeOn($, "questions")
    if (!hasChoices) await closeOn($, "choice")
    if (!hasProgress) {
        await closeOn($, "progress")
        await removeOwnEntry($)
    }
}
