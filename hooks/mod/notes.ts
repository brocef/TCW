import type { On } from "claude-code"

import { keptQuestions, lineOf } from "./asking"
import { namedNote, summarizedNote, waitingNote } from "./guidance"
import { isActive } from "./project"
import { liveQuestions, questionsNamed } from "./questions"
import type { QuestionList } from "./types"

/** Where a message of the person's own comes from: the terminal, a phone, an app. */
const PERSON = ["composer", "bridge", "sdk"]

/** Tells the agent which questions the person's message may answer. */
export function noteAnswers(on: On): void {
    on("prompt.submit", async ($, e, next) => {
        if (!isActive() || e.isMeta || !PERSON.includes(e.origin.kind))
            return next(e)
        const note = noteFor(await keptQuestions($), e.text)
        if (note === null) return next(e)
        return next({ ...e, context: [...(e.context ?? []), note] })
    })
}

/** The note only informs: a number in a message does not say that it is an answer. */
function noteFor(list: QuestionList, text: string): string | null {
    const named = questionsNamed(list, text)
    if (named.length > 0) return namedNote(named.map(lineOf))
    const live = liveQuestions(list)
    if (live.length === 0) return null
    const numbers = (state: string) =>
        live.filter((one) => one.state === state).map(({ number }) => number)
    return waitingNote(numbers("open"), numbers("assumed"))
}

/**
 * Gives the agent the questions again after a compaction, when the summary may have
 * lost them. They are added here and not with the person's next message, so that the
 * agent has them in the middle of a turn too. Before Claude Code 2.1.328 the message
 * is lost after `/compact`, and comes one request late in a turn.
 */
export function repeatAfterCompaction(on: On): void {
    on("session.compact", async ($, e, next) => {
        const compacted = await next(e)
        const isDone =
            compacted.messages !== undefined && e.trigger !== "precompute"
        if (!isActive() || !isDone || e.agentId !== undefined) return compacted
        const live = liveQuestions(await keptQuestions($))
        if (live.length > 0)
            await $.session.append({
                message: {
                    type: "user",
                    content: [
                        {
                            type: "text",
                            text: summarizedNote(live.map(lineOf)),
                        },
                    ],
                },
            })
        return compacted
    })
}
