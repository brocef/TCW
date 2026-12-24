import { atom, read, update } from "claude-code"
import type {
    Elements,
    EngineInterface,
    RenderElement,
    RenderSurface,
} from "claude-code"

import { inKeptOrder, questionsToShow, textOf, unsentOf } from "./answers"
import {
    hasCutFields,
    isJustTyped,
    keepTyped,
    keptQuestions,
    noteTyped,
    numberCut,
    takeCutFields,
} from "./kept"
import { putInPrompt } from "./prompt"
import { isLive, isUnsent, liveQuestions } from "./questions"
import { PANE, placeOf, shownInPane } from "./reading"
import { saveAnswers } from "./saved"
import { clean, countsOf, rowsOfText, timeOf, words } from "./texts"
import { withoutKeyboard } from "./tools"
import type { Answering, Question, QuestionList } from "./types"

/**
 * The view in which a person answers the questions that wait. Claude Code remembers a field
 * by its place in the drawing and not by its key. So while the view has the keyboard, no
 * question changes its place, and nothing that can be chosen comes or goes above a field.
 */

type Parts = Pick<
    Elements["terminal"],
    "Box" | "Text" | "Button" | "Input" | "Markdown"
>

/** How long after the last key an answer is kept, in milliseconds. */
const AFTER_TYPING = 1000
/** One more than all answers may have together, so that a longer one is still cut. */
const MOST_NOTED = 8001
/** How long after its drawing a question is brought into view, in milliseconds. */
const AFTER_MOVE = [30, 200]
/** How long after a drawing without the keyboard the questions take their usual order. */
const AFTER_DRAWING = 50
/** With more answered questions than this, each says so in a shorter line. */
const MOST_IN_FULL = 100
/** The rows of the title and the top line. */
const ROWS_OF_TOP = 3
/** How far what belongs to a question stands from the left. */
const INDENT = 4
/** The columns at the right that Claude Code keeps of those it says a pane has. */
const KEPT = 3
/** What the top line's field takes after its label, with what Enter does there. */
const AFTER_LABEL = 13
/** With fewer columns, what Enter does is said in one word, to leave the answer room. */
const NARROW = 60
/** The key of the button that lets the keyboard scroll in an older Claude Code. */
const READ = "read"
/** What the key of the top line starts with, where a question's has its number. */
const TOP = "put"

const answering = atom(
    { plugin: "tcw", key: "answering" } as const,
    {
        chosen: null,
        rows: [],
        visits: {},
        put: "",
        isPut: false,
        said: null,
    } as Answering,
    { shape: "answering-1" }
)

/** Whether the view had the keyboard when it was last drawn. */
let hasKeyboard = false

const NO_FIELD = { key: "", text: "" }
/** The field that has the keyboard, by its key, and the text that it was last given. */
let field = NO_FIELD

/**
 * The text to give the field that has the keyboard. While a person types there it is the
 * one that it was given before, and Claude Code then leaves what was typed. Another one
 * would take its place, and a key pressed just before that would be lost.
 */
function textToGive(key: string, number: string, text: string): string {
    if (key !== field.key || !isJustTyped(number, text)) field = { key, text }
    return field.text
}

/** The question to bring into view once it is drawn as the chosen one. */
let coming: string | null = null

/**
 * The key of a question's field, or of the top line. Its last number goes up when the field
 * is left with Enter, since Enter empties one that keeps its key, and when it is left after
 * its text was cut: what was typed would else stay there, although it was not kept.
 */
function keyOf(number: string | null, visits: Answering["visits"]): string {
    const name = number ?? TOP
    return `${name}#${visits[name] ?? 0}`
}

function visited(last: Answering, ...names: string[]): Answering {
    const visits = { ...last.visits }
    for (const name of names) visits[name] = (visits[name] ?? 0) + 1
    return { ...last, visits }
}

/**
 * Where the keyboard starts: the first question that has no answer yet, or else the top
 * line, which is null, when there is something to put in the prompt.
 */
function startOf(list: QuestionList): string | null {
    const all = questionsToShow(list)
    const first = all.find(
        (one) => !isUnsent(one) && one.answer?.sentAt === undefined
    )
    if (first !== undefined) return first.number
    return all.some(isUnsent) ? null : (all[0]?.number ?? null)
}

/** The view as it is opened: the questions in their order, and where the keyboard starts. */
export async function startAnswering($: EngineInterface): Promise<void> {
    await keepTyped($)
    const list = await keptQuestions($)
    await update($, answering, (last) => ({
        ...last,
        rows: questionsToShow(list).map(({ number }) => number),
        chosen: startOf(list),
        isPut: false,
        said: null,
    }))
}

/** Puts the keyboard where `startAnswering` said that it starts. */
export async function goToStart($: EngineInterface): Promise<void> {
    await goTo($, (await read($, answering)).chosen)
}

/** Shows the questions again after an item was opened from them. */
export async function returnToQuestions($: EngineInterface): Promise<boolean> {
    if (placeOf(await shownInPane($))?.kind !== "questions") return false
    await startAnswering($)
    await goToStart($)
    return true
}

/** Puts the keyboard in a question's field, or in the top line for null. */
async function goTo($: EngineInterface, number: string | null): Promise<void> {
    const { visits } = await read($, answering)
    const key = keyOf(number, visits)
    try {
        const moved = await $.ui.focus({ requestId: PANE, key })
        if (moved.deny !== undefined) return
    } catch {
        // Where a mod cannot move the keyboard, the person does.
        return
    }
    // Claude Code does not tell a mod of the moves that it makes itself.
    await choose($, number)
}

async function goToFirst($: EngineInterface): Promise<void> {
    const [first] = await numbersNow($)
    if (first !== undefined) await goTo($, first)
}

/** The numbers in the order in which they are drawn while the view has the keyboard. */
async function numbersNow($: EngineInterface): Promise<string[]> {
    const { rows } = await read($, answering)
    return inKeptOrder(await keptQuestions($), rows).map(({ number }) => number)
}

async function choose($: EngineInterface, chosen: string | null) {
    coming = chosen
    const left = takeCutFields(chosen)
    if (left.length > 0 || (await read($, answering)).chosen !== chosen)
        await update($, answering, (last) => ({
            ...visited(last, ...left),
            chosen,
        }))
    else if (chosen !== null) showSoon($, chosen)
}

/** Brings a question into view once it is on screen, which may take longer than the first wait. */
function showSoon($: EngineInterface, number: string): void {
    for (const wait of AFTER_MOVE)
        $.clock.after(wait, async () => {
            const { chosen } = await read($, answering)
            if (chosen === number) await showQuestion($, number)
        })
}

/** Brings a whole question into view, or its top when it is longer than the window. */
async function showQuestion($: EngineInterface, number: string): Promise<void> {
    try {
        await $.ui.scroll({ in: PANE, to: { key: `q ${number}` } })
    } catch {
        // It can still be answered where it is.
    }
}

/** What the person's own move of the keyboard, by a key or a click, went to. */
export async function noteField(
    $: EngineInterface,
    element: string | undefined
): Promise<void> {
    await keepTyped($)
    await choose($, /^(\d[\d.]*)#/.exec(element ?? "")?.[1] ?? null)
    void saveAnswers($)
}

let letters = 0

/** Notes what is in a field, and keeps it once no key was pressed for a second. */
async function noteTyping(
    $: EngineInterface,
    number: string,
    text: string
): Promise<void> {
    const mine = (letters += 1)
    await noteTyped($, { number, text: clean(text).slice(0, MOST_NOTED) })
    $.clock.after(AFTER_TYPING, async () => {
        if (mine === letters) await leaveQuestions($)
    })
}

/** Keeps what was typed last, also in the question file. */
export async function leaveQuestions($: EngineInterface): Promise<void> {
    await keepTyped($)
    // The keyboard may have gone to the prompt before the text was kept.
    if (!hasKeyboard) await renewCutFields($)
    await saveAnswers($)
}

/** Has the fields whose text was cut show what was kept, once nobody types in the view. */
async function renewCutFields($: EngineInterface): Promise<void> {
    const left = takeCutFields(null)
    if (left.length > 0)
        await update($, answering, (last) => visited(last, ...left))
}

/** What Enter does in an answer: keeps it and goes on, from the last one to the top line. */
async function goOn(
    $: EngineInterface,
    number: string,
    text: string
): Promise<void> {
    await noteTyping($, number, text)
    await keepTyped($)
    const left = new Set([number, ...takeCutFields(null)])
    await update($, answering, (last) => visited(last, ...left))
    // Not the one that was drawn after it: Claude may have asked something meanwhile.
    const numbers = await numbersNow($)
    await goTo($, numbers[numbers.indexOf(number) + 1] ?? null)
    void saveAnswers($)
}

/**
 * Gives the questions their usual order, and the fields what was kept of a text that was
 * cut, once the view does not have the keyboard. Beside the chat it stays open then, and
 * Claude Code 2.1.299 has no event for that.
 */
async function renewRows($: EngineInterface): Promise<void> {
    // The person may have come back already, and then nothing may move.
    if (hasKeyboard) return
    await renewCutFields($)
    const list = await keptQuestions($)
    const renewed = renewedRows(list, await read($, answering))
    if (renewed !== null)
        await update($, answering, (last) => ({ ...last, ...renewed }))
}

/** The usual order, and where the keyboard comes back; null when both are so already. */
function renewedRows(
    list: QuestionList,
    { rows, chosen }: Answering
): Pick<Answering, "rows" | "chosen"> | null {
    const usual = questionsToShow(list).map(({ number }) => number)
    const isThere = chosen === null || usual.includes(chosen)
    if (isThere && usual.join() === rows.join()) return null
    return { rows: usual, chosen: isThere ? chosen : startOf(list) }
}

let isPutting = false

/**
 * Puts all answers that were not sent in the prompt, where the person reads and sends them.
 * `close` is called then, where the view covers the prompt.
 */
async function putAnswers(
    $: EngineInterface,
    close: QuestionsFrame["close"]
): Promise<void> {
    // The key may be typed twice before the first text is in the prompt.
    if (isPutting) return
    isPutting = true
    try {
        await leaveQuestions($)
        const text = textOf(unsentOf(await keptQuestions($)))
        if (text === "") return
        const said = await putInPrompt($, text, (await read($, answering)).put)
        await update($, answering, (last) => ({
            ...visited(last, TOP),
            said,
            // When Claude Code did not say, the text may be there.
            ...(said === "refused" ? {} : { put: text, isPut: said === "in" }),
        }))
        if (said === "in" && close !== null) await close()
    } finally {
        isPutting = false
    }
}

/** Whether the answers that were not sent are in the prompt, as far as the mod knows. */
export async function isInPrompt($: EngineInterface): Promise<boolean> {
    const { isPut, put } = await read($, answering)
    return isPut && textOf(unsentOf(await keptQuestions($))) === put
}

/**
 * A message was sent at this time. So nothing says any more that answers are in the prompt.
 * The field with the keyboard is emptied when the message answered its question, as one
 * from a phone may: under another key, since it would else keep what was typed.
 */
export async function noteSent($: EngineInterface, at: number): Promise<void> {
    const { chosen, isPut, said } = await read($, answering)
    const { questions } = await keptQuestions($)
    const isAnswered = questions.some(
        ({ number, answer }) => number === chosen && (answer?.sentAt ?? 0) >= at
    )
    if (isPut || said !== null || isAnswered)
        await update($, answering, (last) => ({
            ...(isAnswered && chosen !== null ? visited(last, chosen) : last),
            isPut: false,
            said: null,
        }))
}

/** How the pane is on screen, and what its place adds to the questions. */
export type QuestionsFrame = {
    surface: RenderSurface
    isFocused: boolean
    /** Whether the questions scroll by themselves, under a top that stays. */
    isFixed: boolean
    /** Whether the pane is a few rows above the prompt. */
    isInline: boolean
    /** Closes the view; null beside the chat, where Escape does not close it either. */
    close: (() => Promise<void>) | null
    /** Whether Page Down scrolls also while the keyboard is in a field. */
    scrollsFromField: boolean
    columns: number
    rows: number
    /** The work items that questions are about. */
    items: { id: string; name: string }[]
    open: (id: string) => Promise<void>
}

/** Draws the questions, each with a field for its answer. */
export async function drawQuestions(
    $: EngineInterface,
    { Box, Text, Button, Input, Markdown }: Parts,
    frame: QuestionsFrame
): Promise<RenderElement> {
    const { isFocused, isFixed, isInline, scrollsFromField } = frame
    const list = await keptQuestions($)
    const now = await read($, answering)
    const cut = await numberCut($)
    const isPut = await isInPrompt($)
    hasKeyboard = isFocused
    if (!isFocused && (hasCutFields() || renewedRows(list, now) !== null))
        $.clock.after(AFTER_DRAWING, () => renewRows($))
    const { chosen } = now
    if (!isFocused || chosen === null) field = NO_FIELD
    if (chosen !== null && chosen === coming) {
        // The background of the one before is gone only in this drawing.
        coming = null
        showSoon($, chosen)
    }

    const shown = isFocused
        ? inKeptOrder(list, now.rows)
        : questionsToShow(list)
    const count = unsentOf(list).length
    const isShort =
        shown.filter(({ answer }) => answer?.sentAt !== undefined).length >
        MOST_IN_FULL
    const isTerminal = frame.surface === "terminal"
    // Without Page Down in a field, a question that is not chosen can be read too.
    const hasAllBackgrounds = !isTerminal || !scrollsFromField
    const readsFromTop = isTerminal && !scrollsFromField

    const [saying, label] = topLine(count, isPut, now.said)
    const line = `${saying} ${label}`.trim()
    const isOneRow = line.length + AFTER_LABEL <= frame.columns - KEPT

    const top = (
        <Box flexDirection="column" flexShrink={0}>
            <Text bold wrap="truncate-end">
                Questions for you: {countsOf(liveQuestions(list))}
            </Text>
            {readsFromTop && (
                <Button key={READ} plain onPress={() => goToFirst($)}>
                    To read long texts: PgDn, PgUp here. Enter here: the first
                    question
                </Button>
            )}
            {!isOneRow && saying !== "" && <Text>{saying}</Text>}
            <Input
                key={keyOf(null, now.visits)}
                label={isOneRow ? line : label}
                submitLabel="back"
                {...(now.chosen === null ? { autoFocus: true as const } : {})}
                onInput={async (text) => {
                    if (text.endsWith("1")) await putAnswers($, frame.close)
                }}
                onSubmit={() => goToFirst($)}
            />
            {/* With the answers in the prompt, nobody should be told to empty it. */}
            {!isFocused && !isPut && withoutKeyboard({ Text })}
        </Box>
    )

    const drawn = shown.map((question, at) => {
        const { number, answer, text, assumption, askedBy, item } = question
        const group = groupOf(question)
        const before = shown[at - 1]
        const isNewGroup = before === undefined || group !== groupOf(before)
        const isChosen = number === now.chosen
        const isMarked = isChosen && isFocused
        const key = keyOf(number, now.visits)
        const written = answer?.text ?? ""
        return (
            <Box key={`q ${number}`} flexDirection="column" flexShrink={0}>
                {isNewGroup && (
                    <Text
                        dimColor
                    >{`${group} ${list.titles[group] ?? ""}`}</Text>
                )}
                <Text bold={isMarked}>
                    {`${isMarked ? "❯" : " "} ${number} ${text ?? ""}`}
                </Text>
                {question.state === "assumed" && (
                    <Text>
                        {`    Claude goes ahead with this: ${assumption ?? ""}`}
                    </Text>
                )}
                {!isLive(question) && (
                    <Text color="warning">{closedLine(question)}</Text>
                )}
                {answer?.sentAt !== undefined && (
                    <Text dimColor>
                        {sentLine(answer.sentAt, answer.missed, isShort)}
                    </Text>
                )}
                <Input
                    key={key}
                    label={
                        question.state === "assumed"
                            ? "    To overrule it, type here"
                            : "    Your answer"
                    }
                    value={
                        isMarked ? textToGive(key, number, written) : written
                    }
                    submitLabel={
                        at + 1 === shown.length
                            ? "top line"
                            : frame.columns < NARROW
                              ? "next"
                              : "next question"
                    }
                    {...(isChosen ? { autoFocus: true as const } : {})}
                    onInput={async (value) => {
                        await noteTyping($, number, value)
                        await showQuestion($, number)
                    }}
                    onSubmit={(value) => goOn($, number, value)}
                />
                {cut === number && (
                    <Box paddingLeft={INDENT}>
                        <Text color="warning">{CUT}</Text>
                    </Box>
                )}
                {isMarked && (
                    <Box flexDirection="column" paddingLeft={INDENT}>
                        {!isFixed && (
                            <Text dimColor>
                                {count === 0 ? "" : `${count} written. `}
                                After the last question: Enter, then 1 puts all
                                in the prompt
                            </Text>
                        )}
                        <Text dimColor>{keysOf(question, frame)}</Text>
                    </Box>
                )}
                {(isChosen || hasAllBackgrounds) && (
                    <Box flexDirection="column" paddingLeft={INDENT}>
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
                )}
            </Box>
        )
    })
    return (
        <Box flexDirection="column">
            {top}
            <Box
                flexDirection="column"
                rowGap={isInline ? 0 : 1}
                paddingTop={isInline ? 0 : 1}
                // Without a space at the right, unlike the other views: with one, a field
                // shows a longer text as one row that ends in "…".
                {...(isFixed ? { overflowY: "scroll" as const } : {})}
            >
                {shown.length === 0 && (
                    <Text>No question is open or assumed.</Text>
                )}
                {drawn}
                {frame.items.length > 0 && (
                    <Box flexDirection="column" flexShrink={0}>
                        <Text dimColor>Work items</Text>
                        {frame.items.map(({ id, name }) => (
                            <Button
                                key={`open item ${id}`}
                                plain
                                onPress={() => frame.open(id)}
                            >
                                {`  ${name}`}
                            </Button>
                        ))}
                    </Box>
                )}
            </Box>
        </Box>
    )
}

const CUT =
    "This was cut: your answers that are not sent can have 8,000 characters together. Type a longer text in the prompt."

function groupOf({ number }: Question): string {
    return number.slice(0, number.lastIndexOf("."))
}

/** What the top line says, and what stands before its field. */
function topLine(
    count: number,
    isPut: boolean,
    said: Answering["said"]
): [string, string] {
    if (count === 0) return ["", "No answer written yet"]
    if (said === "refused")
        return [
            "Claude Code did not take them now. They are kept here.",
            "To try again, press 1",
        ]
    if (said === "unknown")
        return [
            "Claude Code did not say whether it took them. Look in the prompt first.",
            "To put them there, press 1",
        ]
    if (isPut)
        return [
            `${count} put in the prompt, not sent yet.`,
            "Prompt empty? Press 1 again",
        ]
    return [
        `${count} written, not sent.`,
        "Go up here: 1 puts them in the prompt",
    ]
}

function closedLine(question: Question): string {
    const line = `    Claude closed this question as ${question.state}.`
    return isUnsent(question) ? `${line} Your answer below was not sent.` : line
}

/** When the question was answered. The line is not kept, and Claude Code draws only so much. */
function sentLine(
    at: number,
    missed: string | undefined,
    isShort: boolean
): string {
    const line = isShort
        ? `    Sent at ${timeOf(at)}.`
        : `    You answered this at ${timeOf(at)}. Claude has not closed it yet.`
    return missed === undefined
        ? line
        : `${line} Your message did not have what was written here: ${clean(missed)}`
}

/** The keys that do something at the chosen question, on one line where that is possible. */
function keysOf(question: Question, frame: QuestionsFrame): string {
    const { close, scrollsFromField, surface, columns } = frame
    const rest = [
        `Esc: ${close === null ? "the prompt" : "close"}, answers are kept`,
        scrollsFromField && isTooHigh(question, frame) && "PgDn, PgUp: scroll",
        surface === "terminal" && !scrollsFromField && "top row: read on",
    ].filter((key) => key !== false)
    const lineOf = (move: string) => [`Up, Down: ${move}`, ...rest].join(" · ")
    const whole = lineOf("another question")
    return whole.length > columns - INDENT - KEPT ? lineOf("move") : whole
}

/** Whether a question takes more rows than there are, as far as can be told from its text. */
function isTooHigh(
    { text, assumption, askedBy, item, background, answer }: Question,
    { rows, columns, isFixed }: QuestionsFrame
): boolean {
    const room = Math.max(1, columns - INDENT - KEPT)
    // Its field, the two lines under that, and the group's title.
    let height = 4
    for (const one of [text, assumption, askedBy, item, background])
        if (one !== undefined) height += rowsOfText(one, room)
    if (answer?.text !== undefined) height += rowsOfText(answer.text, room) - 1
    if (answer?.sentAt !== undefined)
        height += 1 + rowsOfText(answer.missed ?? "", room)
    return height > (isFixed ? rows - ROWS_OF_TOP : rows)
}
