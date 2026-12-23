import { describe, expect, test } from "claude-code/testing"

import { ASK_TOOL, CLOSE_TOOL, SECTION } from "./guidance"

const DESCRIPTIONS = `${ASK_TOOL.description}\n${CLOSE_TOOL.description}`

test("the tools and the section take at most 4,500 characters", () => {
    const length = [ASK_TOOL, CLOSE_TOOL]
        .map(
            ({ name, description, inputSchema }) =>
                name.length +
                description.length +
                JSON.stringify(inputSchema).length
        )
        .reduce((sum, one) => sum + one, SECTION.length)
    expect(length).toBeLessThanOrEqual(4500)
})

describe("the main agent is told", () => {
    const points: Record<string, string[]> = {
        "to list whatever waits for the person": [
            "Whatever waits for the person's word goes in the list",
            "a choice to check, a request to go ahead or an offer",
        ],
        "to write a new question out once, with its number": [
            "in full once in your reply, beginning with its number",
            "Do not repeat open questions",
        ],
        "to close an answered question first": ["before anything else"],
        "what to do with half an answer": [
            "covers only a part, or overrules only a part of an assumption",
            "list the rest as a new question in the same group",
        ],
        "to leave a question open after an unclear answer": [
            "unclear, or is itself a question, leave it open",
            "say what is unclear, by number",
        ],
        "how to treat a question in an agent's report": [
            "is in the list already: do not ask it again",
            "without a number with asked_by: the agent's name, or the description",
        ],
        "to pass an answer on": ["Pass an answer on to the agent that asked"],
        "what to do with decisions handed over": [
            "close those as answered and state each decision",
        ],
        "to keep to the list when the person is away": [
            "use the list and never a dialog",
        ],
        "that the project's own instructions come first": [
            "This project's own instructions on whether, when and how to ask come first",
        ],
    }
    for (const [point, phrases] of Object.entries(points))
        test(point, () => {
            for (const phrase of phrases) expect(SECTION).toContain(phrase)
        })
})

describe("the descriptions alone, which are all a subagent has, say", () => {
    const points: Record<string, string[]> = {
        "what to list": [
            "List whatever waits for the person's word",
            "a choice you made and want checked, a request to go ahead",
            '"I can fix both if you like"',
            '"tell me if this is wrong"',
            "need not be worded as a question",
        ],
        "when to give an assumption": [
            "only when the work is complete if the person never answers",
            "A blank left to fill in is not an assumption",
        ],
        "to name the numbers in the report": [
            "names their numbers in its report",
        ],
    }
    for (const [point, phrases] of Object.entries(points))
        test(point, () => {
            for (const phrase of phrases) expect(DESCRIPTIONS).toContain(phrase)
        })
})
