import type { EngineInterface, On } from "claude-code"

import {
    ASK_TOOL,
    CLOSE_TOOL,
    LIST_IS_OFF,
    SECTION,
    waitingAnswer,
} from "./guidance"
import {
    changeQuestions,
    highestCounts,
    keepCounts,
    keptQuestions,
} from "./kept"
import { isActive } from "./project"
import type { Added, Asked, Closed, Closing } from "./questions"
import { addQuestions, closeQuestions, liveQuestions } from "./questions"
import { meetConversation, saveQuestions } from "./saved"
import type { Question, QuestionList } from "./types"

type Input = Record<string, unknown>
type Result = { result: string; isError?: true }

/** Offers the agents the two tools. Without them, the rest of the mod still works. */
export async function registerTools($: EngineInterface): Promise<void> {
    try {
        // Not deferred: an agent would have to look for a deferred tool first.
        await $.tool.register({ ...ASK_TOOL, isDeferred: false })
        await $.tool.register({ ...CLOSE_TOOL, isDeferred: false })
    } catch {
        // There is then no list, and agents ask in their replies.
    }
}

/**
 * With the list off, answers a call to either tool all the same. Claude Code keeps the
 * tools when the setting is turned off in a running session, and a call that nothing
 * answers would stop the agent at a permission question and then fail.
 */
export function refuseTools(on: On): void {
    const off = { result: LIST_IS_OFF, isError: true } as const
    on("tool.call", { tool: "mcp__tcw__ask_questions" }, () => off)
    on("tool.call", { tool: "mcp__tcw__close_questions" }, () => off)
    // Not before: in this conversation the agent has been told of them, and would only
    // read that there is no such tool.
    on("session.end", { reason: "clear" }, async ($, e, next) => {
        await removeTools($)
        return next(e)
    })
}

/** Takes away the tools that were there before the setting was turned off, if any were. */
async function removeTools($: EngineInterface): Promise<void> {
    try {
        const names = (await $.tool.list()).map(({ name }) => name)
        if (!names.includes("mcp__tcw__ask_questions")) return
        // Only what this load of the mod registered can be removed, so it does that first.
        const asking = await $.tool.register(ASK_TOOL)
        const closing = await $.tool.register(CLOSE_TOOL)
        await asking.dispose()
        await closing.dispose()
    } catch {
        // They then stay until Claude Code exits, and `refuseTools` answers them.
    }
}

/**
 * Answers the two tools, and tells the main agent about them. The calls are answered
 * ahead of Claude Code's permission check, so they never stop to ask. That is acceptable
 * because they change nothing of the person's own: only this session's list, and its file in
 * the person's Claude Code folder, which they also read. The first call may start one program,
 * `mkdir`, for that file's folder.
 */
export function answerTools(on: On): void {
    on("tool.call", { tool: "mcp__tcw__ask_questions" }, ($, e) => ask($, e))
    on("tool.call", { tool: "mcp__tcw__close_questions" }, ($, e) =>
        close($, e)
    )
    on("prompt.compose", async ($, e, next) => {
        const composed = await next(e)
        const isWanted =
            isActive() &&
            // A teammate is a subagent, and yet its prompt comes by here.
            !e.traits.includes("teammate") &&
            e.tools.includes("mcp__tcw__ask_questions")
        if (!isWanted) return composed
        const section = {
            id: "tcw:questions",
            text: SECTION,
            scope: "session",
        } as const
        return { sections: [...composed.sections, section] }
    })
}

async function ask($: EngineInterface, input: Input): Promise<Result> {
    await meetConversation($)
    const questions = input.questions ?? []
    if (Array.isArray(questions) && questions.length === 0)
        return { result: waiting(await keptQuestions($)) }
    if (isBadNumber(input.group))
        return {
            result: `Nothing was listed. ${NUMBER_AS_TEXT}`,
            isError: true,
        }
    const asked: Asked = {
        group: numberOf(input.group),
        title: textOf(input.title),
        askedBy: await askerOf($, input),
        questions: (Array.isArray(questions) ? questions : [questions]).map(
            (one) => ({
                text: textOf(one?.text),
                background: textOf(one?.background),
                item: textOf(one?.item),
                assumption: textOf(one?.assumption),
            })
        ),
    }
    const id = await $.session.id()
    const floor = await highestCounts($, id)
    let added = { numbers: [], cut: [], problem: null } as Omit<Added, "list">
    const after = await changeQuestions($, (last) => {
        const { list, ...rest } = addQuestions(last, asked, floor)
        added = rest
        return list
    })
    if (added.problem !== null) return { result: added.problem, isError: true }
    // The file first. While it waited for the counts, another call could change the list
    // and write it, and this one's older list would then come last.
    await saveQuestions($)
    await keepCounts($, id, after.counts)
    return {
        result: lines(
            `Listed as ${added.numbers.join(", ")}.`,
            cutLine(added.cut),
            waiting(after)
        ),
    }
}

async function close($: EngineInterface, input: Input): Promise<Result> {
    await meetConversation($)
    const all = Array.isArray(input.questions) ? input.questions : []
    const closings: Closing[] = all
        .map((one) => ({
            number: numberOf(one?.number),
            as: textOf(one?.as),
            assumption: textOf(one?.assumption),
        }))
        .filter(({ number }) => number !== "")
    let closed = { problems: [], cut: [] } as Omit<Closed, "list">
    const after = await changeQuestions($, (last) => {
        const { list, ...rest } = closeQuestions(last, closings)
        closed = rest
        return list
    })
    await saveQuestions($)
    const problems = [
        ...closed.problems,
        ...(closings.length < all.length || all.length === 0
            ? [`Each closing needs a number. ${NUMBER_AS_TEXT}`]
            : []),
    ]
    const result = lines(...problems, cutLine(closed.cut), waiting(after))
    return problems.length > 0 ? { result, isError: true } : { result }
}

/** Who asked: the agent named in the call, or else the subagent that made it. */
async function askerOf($: EngineInterface, input: Input): Promise<string> {
    const named = textOf(input.asked_by)
    if (named.trim() !== "" || input.agentId === undefined) return named
    const agent = (await $.agent.list()).find(({ id }) => id === input.agentId)
    return agent?.name || agent?.description || "a subagent"
}

/** A question in one line, as the model reads it. */
export function lineOf({
    number,
    state,
    text,
    assumption,
    askedBy,
}: Question): string {
    const stands =
        state === "assumed" && assumption !== undefined
            ? `assumed: ${assumption}`
            : state
    const by = askedBy === undefined ? "" : `, asked by ${askedBy}`
    const start = `${number} (${stands}${by})`
    return text === undefined ? start : `${start}: ${text}`
}

function waiting(kept: QuestionList): string {
    return waitingAnswer(liveQuestions(kept).map(lineOf))
}

function cutLine(cut: string[]): string {
    return cut.length === 0 ? "" : `Too long, so cut: ${cut.join(", ")}.`
}

function lines(...all: string[]): string {
    return all.filter((line) => line !== "").join("\n")
}

function textOf(value: unknown): string {
    return typeof value === "string" ? value : ""
}

const NUMBER_AS_TEXT = 'Give numbers as text, such as "1.3".'

/** Whether a value stands where a number belongs and is none: 1.3 may have been 1.30. */
function isBadNumber(value: unknown): boolean {
    return (value ?? "") !== "" && numberOf(value) === ""
}

/** A question's or a group's number, as a model may write it: "3.1", "3.1." or 3. */
function numberOf(value: unknown): string {
    const text = Number.isInteger(value) ? String(value) : textOf(value)
    return text.trim().replace(/\.$/, "")
}
