import type { Elements, RenderElement } from "claude-code"

import { PART_LENGTH } from "./parts"
import { liveQuestions } from "./questions"
import { words } from "./texts"
import type { Question, QuestionList } from "./types"

/** About what one question takes in a drawing besides its own words. */
const AROUND_A_QUESTION = 500

/** The questions that wait for the person, in parts that Claude Code can draw at once. */
export function questionParts(list: QuestionList): Question[][] {
    const live = liveQuestions(list)
    const parts: Question[][] = [[]]
    let length = 0
    for (const state of ["open", "assumed"])
        for (const question of live.filter((one) => one.state === state)) {
            const more = JSON.stringify(question).length + AROUND_A_QUESTION
            if (length > 0 && length + more > PART_LENGTH) {
                parts.push([])
                length = 0
            }
            parts.at(-1)?.push(question)
            length += more
        }
    return parts
}

/**
 * One part of the questions, under a heading for each state and group. A question and
 * its assumption are drawn as they were written. Only its background is Markdown, and
 * drawn by itself, so that a mark left open in it changes nothing after it.
 */
export function questionsOf(
    {
        Box,
        Text,
        Markdown,
    }: Pick<Elements["terminal"], "Box" | "Text" | "Markdown">,
    list: QuestionList,
    questions: Question[],
    rowGap: number
): RenderElement {
    if (questions.length === 0)
        return <Text>No question is open or assumed.</Text>
    return (
        <Box flexDirection="column" rowGap={rowGap}>
            {questions.map((question, at) => {
                const last = questions[at - 1]
                const group = groupOf(question)
                const isNewState = question.state !== last?.state
                const isNewGroup =
                    isNewState || last === undefined || group !== groupOf(last)
                const { number, text, assumption, askedBy, item } = question
                return (
                    <Box key={number} flexDirection="column" flexShrink={0}>
                        {isNewState && (
                            <Text bold underline>
                                {question.state === "open" ? "Open" : "Assumed"}
                            </Text>
                        )}
                        {isNewGroup && (
                            <Text
                                bold
                            >{`${group} ${list.titles[group] ?? ""}`}</Text>
                        )}
                        <Text>{`${number} ${text ?? ""}`}</Text>
                        {assumption !== undefined && (
                            <Text>{`Assumed: ${assumption}`}</Text>
                        )}
                        {askedBy !== undefined && (
                            <Text dimColor>{`Asked by ${askedBy}`}</Text>
                        )}
                        {item !== undefined && (
                            <Text dimColor>{`About ${item}`}</Text>
                        )}
                        {question.background !== undefined && (
                            <Markdown text={words(question.background)} />
                        )}
                    </Box>
                )
            })}
        </Box>
    )
}

function groupOf({ number }: Question): string {
    return number.slice(0, number.lastIndexOf("."))
}
