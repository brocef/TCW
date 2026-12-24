import type { On, RenderElement } from "claude-code"

import { isInPrompt } from "./answering"
import { questionsToShow, unsentOf } from "./answers"
import { keptQuestions } from "./kept"
import { hasQuestionsOnScreen } from "./pane"
import { isActive } from "./project"
import { isLive, liveQuestions } from "./questions"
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
        const list = await keptQuestions($)
        const questions = questionsToShow(list)
        const left = questions.length === 0 ? await shownAsLeft($) : null
        if (left !== null)
            return (
                <Text bold wrap="truncate-end">
                    {rowOfLeft(left, e.props.bodyColumns)}
                </Text>
            ) as RenderElement
        if (questions.length === 0 || (await hasQuestionsOnScreen($)))
            return next(e)
        const { maxRows } = e.props
        const rows = rowsOf(maxRows, e.viewport?.rows ?? maxRows)
        const shown = questions.slice(0, rows - 1)
        const first = firstRow(
            countsOf(liveQuestions(list)),
            questions.length - shown.length,
            unsentOf(list).length,
            await isInPrompt($),
            e.props.bodyColumns
        )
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

/**
 * The first row, with as much as fits. Claude Code would cut a longer one, and with it the
 * last letters of the command.
 */
function firstRow(
    counts: string,
    unseen: number,
    unsent: number,
    isPut: boolean,
    columns: number
): string {
    const answers = answersOf(unsent)
    // The command is named only for an empty prompt: typed after the answers, it would be
    // sent with them. The mod does not know whether the person emptied it.
    if (isPut) {
        const whole = `${answers} put in the prompt, not sent yet. Prompt empty? /tcw-questions`
        return whole.length > columns
            ? `${answers} not sent: look in the prompt`
            : whole
    }
    const start = `${counts} · /tcw-questions`
    const more = unseen > 0 ? ` · ${unseen} not shown` : ""
    const last = unsent > 0 ? ` · ${answers} not sent` : ""
    const fits = [start + more + last, start + last, start + more]
    return fits.find(({ length }) => length <= columns) ?? start
}

function answersOf(count: number): string {
    return `${count} ${count === 1 ? "answer" : "answers"}`
}

/** What the last session left, in words that leave room for the command. */
function rowOfLeft(
    { count, answers = 0 }: NonNullable<Conversation["left"]>,
    columns: number
): string {
    // Of a session that settled all its questions only answers are left.
    const what =
        count > 0 ? `${count} still open` : `${answersOf(answers)} not sent`
    const row = (where: string) => `${what}${where} · /tcw-questions back`
    const whole = row(" from your last session here")
    return whole.length > columns ? row("") : whole
}

function rowOf(question: Question): string {
    const { number, state, askedBy, text } = question
    const mark = !isLive(question)
        ? "closed · "
        : state === "assumed"
          ? "assumed · "
          : ""
    const by = askedBy === undefined ? "" : `${askedBy}: `
    return `${number} ${mark}${by}${text ?? ""}`
}
