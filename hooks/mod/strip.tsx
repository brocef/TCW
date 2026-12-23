import type { On, RenderElement } from "claude-code"

import { keptQuestions } from "./asking"
import { hasQuestionsBeside } from "./pane"
import { isActive } from "./project"
import { liveQuestions } from "./questions"
import { countsOf } from "./texts"
import type { Question } from "./types"

const MOST_ROWS = 6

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
        const { Box, Text } = $.ui.resolve(e)
        const live = liveQuestions(await keptQuestions($))
        if (live.length === 0 || (await hasQuestionsBeside($, e.surface)))
            return next(e)
        const ordered = [
            ...live.filter(({ state }) => state === "open"),
            ...live.filter(({ state }) => state === "assumed"),
        ]
        const { maxRows } = e.props
        const rows = rowsOf(maxRows, e.viewport?.rows ?? maxRows)
        const shown = ordered.slice(0, rows - 1)
        const left = ordered.length - shown.length
        const start = `${countsOf(live)} · /tcw-questions`
        const whole = left > 0 ? `${start} · ${left} not shown` : start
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

function rowOf({ number, state, askedBy, text }: Question): string {
    const mark = state === "assumed" ? "assumed · " : ""
    const by = askedBy === undefined ? "" : `${askedBy}: `
    return `${number} ${mark}${by}${text ?? ""}`
}
