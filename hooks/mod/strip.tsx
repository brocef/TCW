import type { On, RenderElement } from "claude-code"

import { keptQuestions } from "./kept"
import { hasQuestionsBeside } from "./pane"
import { isActive } from "./project"
import { liveQuestions } from "./questions"
import { isUnmet, meetConversation, shownAsLeft } from "./saved"
import { countsOf } from "./texts"
import type { Conversation, Question } from "./types"

const MOST_ROWS = 6
/** How long after a drawing its conversation is met, in milliseconds. */
const AFTER_DRAWING = 50

/**
 * How many rows the strip takes: at most half of those Claude Code allows and an
 * eighth of the window. Outside fullscreen display mode Claude Code allows them all.
 */
export function rowsOf(allowed: number, windowRows: number): number {
    const most = Math.min(allowed / 2, windowRows / 8, MOST_ROWS)
    return Math.max(1, Math.floor(most))
}

/** Draws the questions that wait for the person above the prompt. */
export function drawStrip(on: On): void {
    on("ui.render", { component: "AbovePrompt" }, async ($, e, next) => {
        if (!isActive() || e.props.hasSurvey) return next(e)
        // After `/resume` in a running Claude Code, nothing but this drawing tells that
        // the conversation is another one. A drawing may not change a value itself.
        if (await isUnmet($))
            $.clock.after(AFTER_DRAWING, () => meetConversation($))
        const { Box, Text } = $.ui.resolve(e)
        const live = liveQuestions(await keptQuestions($))
        const left = live.length === 0 ? await shownAsLeft($) : null
        if (left !== null)
            return (
                <Text bold wrap="truncate-end">
                    {rowOfLeft(left, e.props.bodyColumns)}
                </Text>
            ) as RenderElement
        if (live.length === 0 || (await hasQuestionsBeside($, e.surface)))
            return next(e)
        const ordered = [
            ...live.filter(({ state }) => state === "open"),
            ...live.filter(({ state }) => state === "assumed"),
        ]
        const { maxRows } = e.props
        const rows = rowsOf(maxRows, e.viewport?.rows ?? maxRows)
        const shown = ordered.slice(0, rows - 1)
        const unseen = ordered.length - shown.length
        const start = `${countsOf(live)} · /tcw-questions`
        const whole = unseen > 0 ? `${start} · ${unseen} not shown` : start
        // Cutting the row would take the last letters of the command with it.
        const first = whole.length > e.props.bodyColumns ? start : whole
        return (
            <Box flexDirection="column">
                <Text bold wrap="truncate-end">
                    {first}
                </Text>
                {shown.map((question) => (
                    <Text key={question.number} wrap="truncate-end">
                        {rowOf(question)}
                    </Text>
                ))}
            </Box>
        ) as RenderElement
    })
}

/** What the last session left, in words that leave room for the command. */
function rowOfLeft(
    { count, answers = 0 }: NonNullable<Conversation["left"]>,
    columns: number
): string {
    // Of a session that settled all its questions only answers are left.
    const what =
        count > 0
            ? `${count} still open`
            : `${answers} ${answers === 1 ? "answer" : "answers"} not sent`
    const row = (where: string) => `${what}${where} · /tcw-questions back`
    const whole = row(" from your last session here")
    return whole.length > columns ? row("") : whole
}

function rowOf({ number, state, askedBy, text }: Question): string {
    const mark = state === "assumed" ? "assumed · " : ""
    const by = askedBy === undefined ? "" : `${askedBy}: `
    return `${number} ${mark}${by}${text ?? ""}`
}
