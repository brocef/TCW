import type {
    EngineInterface,
    Next,
    On,
    PromptSubmitInput,
    PromptSubmitResult,
} from "claude-code"

import { noteSent } from "./answering"
import { withSent } from "./answers"
import { lineOf } from "./asking"
import {
    namedNote,
    returnedNote,
    summarizedNote,
    waitingNote,
} from "./guidance"
import {
    changeAnswers,
    changeQuestions,
    forgetCut,
    keepTyped,
    keptQuestions,
} from "./kept"
import { isActive } from "./project"
import {
    liveQuestions,
    questionsNamed,
    untoldQuestions,
    withTold,
} from "./questions"
import { beforeMessage, saveAnswers, saveQuestions } from "./saved"
import type { Question, QuestionList } from "./types"

/** Where a message of the person's own comes from: the terminal, a phone, an app. */
const PERSON = ["composer", "bridge", "sdk"]

/** Whether a message is the person's own, and not one that a program sent. */
export function isFromPerson({ isMeta, origin }: PromptSubmitInput): boolean {
    return !isMeta && PERSON.includes(origin.kind)
}

/**
 * Tells the agent which questions the person's message may answer, and notes which answers
 * were sent with it.
 */
export async function noteAnswers(
    $: EngineInterface,
    e: PromptSubmitInput,
    next: Next<"prompt.submit">
): Promise<PromptSubmitResult> {
    // First, so that what was typed just before the message counts as sent with the rest.
    await keepTyped($)
    await beforeMessage($)
    const list = await keptQuestions($)
    const untold = untoldQuestions(list)
    const note = [
        untold.length > 0 ? returnedNote(untold.map(wholeOf)) : null,
        noteFor(list, e.text),
    ]
        .filter((part) => part !== null)
        .join("\n")
    const sent = await next(
        note === "" ? e : { ...e, context: [...(e.context ?? []), note] }
    )
    if (sent.drop !== undefined) return sent
    const now = await $.clock.now()
    await changeAnswers($, (last) => withSent(last, e.text, now))
    await forgetCut($)
    await noteSent($, now)
    if (untold.length > 0) {
        const told = untold.map(({ number }) => number)
        await changeQuestions($, (last) => withTold(last, told))
        await saveQuestions($)
    } else await saveAnswers($)
    return sent
}

/** A question with its background, for an agent that has not seen it. */
function wholeOf(question: Question): string {
    const { background } = question
    return background === undefined
        ? lineOf(question)
        : `${lineOf(question)}\nBackground:\n${background}`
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
