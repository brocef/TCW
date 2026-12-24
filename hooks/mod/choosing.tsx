import type { Elements, EngineInterface, RenderElement } from "claude-code"

import { itemName, labelOf, messageOf, rowsOf, withPick } from "./choices"
import { itemNamed, knownItems } from "./items"
import { UNREADABLE, changeChoice, keptChoice } from "./noticing"
import { putInPrompt } from "./prompt"
import { PANE } from "./reading"
import { clean, rowsOfWords, timeOf } from "./texts"
import { withoutKeyboard } from "./tools"
import type { AskedChoice, Choosing, ItemList } from "./types"

/**
 * The view in which a person answers a choice that Claude asked about several items: one
 * item at a time, and then a page that puts the answers in the prompt.
 */

type Parts = Pick<
    Elements["terminal"],
    "Box" | "Text" | "Button" | "Input" | "Select"
>

/** The columns at the right that Claude Code keeps of those it says a pane has. */
const KEPT = 3
const NEWER = "Claude asked a newer choice. To see it, type /tcw-choices again."
const REFUSED =
    "Claude Code did not take them now. Press 1 to try again, or type this in the prompt:"
const UNKNOWN =
    "Claude Code did not say whether it took them. Look in the prompt first."

/**
 * The key of the list, or of the line on the final page. Claude Code remembers the row that was
 * picked last in a list by its key, and a field's text, so each visit has another one.
 */
function keyOf({ shown, at, visits }: Choosing): string {
    return shown !== null && at < shown.items.length
        ? `item ${at}#${visits}`
        : `put#${visits}`
}

/**
 * Puts the keyboard in the list, or in the line on the final page. Where the pane beside the
 * chat showed another view, `autoFocus` alone does not do that.
 */
export async function goToChoice($: EngineInterface): Promise<void> {
    const key = keyOf(await keptChoice($))
    try {
        await $.ui.focus({ requestId: PANE, key })
    } catch {
        // Where a mod cannot move the keyboard, the person does.
    }
}

/** How the pane is on screen. */
export type ChoiceFrame = {
    isFocused: boolean
    /** Whether a part of the pane can scroll by itself, under a top that stays. */
    isFixed: boolean
    /** Whether Escape closes the pane, which then covers the prompt. */
    closesOnEscape: boolean
    close: () => Promise<void>
    columns: number
    rows: number
}

/** Draws the item on screen, what the options mean, or the final page. */
export async function drawChoice(
    $: EngineInterface,
    parts: Parts,
    frame: ChoiceFrame
): Promise<RenderElement> {
    const { Text } = parts
    const now = await keptChoice($)
    const { shown, at, isExplained } = now
    if (shown === null) return <Text>Claude has asked no choice here.</Text>
    const list = await knownItems($)
    if (isExplained) return meaningOf($, parts, now, shown, frame)
    return at < shown.items.length
        ? itemOf($, parts, now, shown, list, frame)
        : finalPageOf($, parts, now, shown, list, frame)
}

/**
 * Changes what is on screen. A key that was pressed before the last change was drawn does
 * nothing: it was meant for what the person saw.
 */
async function go(
    $: EngineInterface,
    { visits }: Choosing,
    change: (last: Choosing) => Choosing
): Promise<void> {
    await changeChoice($, (last) =>
        last.visits === visits ? { ...change(last), visits: visits + 1 } : last
    )
}

/** The line on a choice that Claude asked after the one on screen. */
function newerLine({ Text }: Parts, { next }: Choosing) {
    return (
        next !== null && (
            <Text color="warning">
                {next === "unreadable" ? UNREADABLE : NEWER}
            </Text>
        )
    )
}

/** How many rows these texts take, one below the other. */
function heightOf(texts: string[], columns: number): number {
    const width = Math.max(1, columns - KEPT)
    return texts.reduce((rows, text) => rows + rowsOfWords(text, width), 0)
}

/** One item, with the list of what can be picked for it. */
function itemOf(
    $: EngineInterface,
    parts: Parts,
    now: Choosing,
    shown: AskedChoice,
    list: ItemList,
    { isFocused, closesOnEscape, columns, rows }: ChoiceFrame
): RenderElement {
    const { Box, Text, Select } = parts
    const { at, answers } = now
    const item = shown.items[at]
    const { rows: options, next } = rowsOf(now, rows)
    const title =
        item === undefined ? undefined : itemNamed(list, item.id)?.title
    const about =
        item === undefined
            ? []
            : [
                  shown.question,
                  [itemName(list, item), title ?? ""].join("  ").trim(),
                  item.note ?? "",
              ]
                  .map(clean)
                  .filter((text) => text !== "")
    // The line above the options takes a row too.
    const free = rows - options.length - 1
    const isAboutAbove = heightOf(about, columns) <= free
    const left = free - (isAboutAbove ? heightOf(about, columns) : 0)
    const hasKeys = isFocused && left > (now.next === null ? 0 : 1)
    const answer = answers[at]
    const hasAnswer = options.some(({ value }) => value === answer)
    return (
        <Box flexDirection="column">
            {isAboutAbove &&
                about.map((text, place) => (
                    <Text key={`about ${place}`} bold={place === 0}>
                        {text}
                    </Text>
                ))}
            <Select
                key={keyOf(now)}
                autoFocus
                label={labelOf(list, now, columns, isAboutAbove)}
                options={options}
                {...(hasAnswer ? { value: answer as string } : {})}
                onSelect={(value) =>
                    go($, now, (last) => withPick(last, value, next))
                }
            />
            {newerLine(parts, now)}
            {!isFocused && withoutKeyboard({ Text })}
            {hasKeys && (
                <Text dimColor wrap="truncate-end">
                    Up, Down: choose · Enter: answer · Esc:{" "}
                    {closesOnEscape ? "close, answers are kept" : "the prompt"}
                </Text>
            )}
        </Box>
    )
}

/** Each option with all that it says, and for the project's own what Claude is told. */
function meaningOf(
    $: EngineInterface,
    parts: Parts,
    now: Choosing,
    { options }: AskedChoice,
    { isFocused, isFixed }: ChoiceFrame
): RenderElement {
    const { Box, Text, Button } = parts
    return (
        <Box flexDirection="column">
            <Box flexDirection="column" flexShrink={0}>
                <Button
                    key={`leave ${now.visits}`}
                    plain
                    hotkey="b"
                    autoFocus
                    onPress={() =>
                        go($, now, (last) => ({ ...last, isExplained: false }))
                    }
                >
                    back to the list
                </Button>
                {newerLine(parts, now)}
                {!isFocused && withoutKeyboard({ Text })}
            </Box>
            <Box
                flexDirection="column"
                {...(isFixed
                    ? { overflowY: "scroll" as const, paddingRight: KEPT }
                    : {})}
            >
                {/* Not as Markdown: a project's text must not look like the pane's own. */}
                {options.map(({ id, label, description, instruction, own }) => (
                    <Box
                        key={`option ${id}`}
                        flexDirection="column"
                        flexShrink={0}
                    >
                        <Text bold>
                            {`${clean(label)}${own ? " (this project's)" : ""}`}
                        </Text>
                        <Box flexDirection="column" paddingLeft={2}>
                            <Text>{clean(description)}</Text>
                            {own && (
                                <Text>{`Claude is told: ${clean(instruction)}`}</Text>
                            )}
                        </Box>
                    </Box>
                ))}
            </Box>
        </Box>
    )
}

/** The page after the last item: what was answered, and the line that takes a 1. */
function finalPageOf(
    $: EngineInterface,
    parts: Parts,
    now: Choosing,
    shown: AskedChoice,
    list: ItemList,
    { isFocused, isFixed, closesOnEscape, close, columns, rows }: ChoiceFrame
): RenderElement {
    const { Box, Text, Input } = parts
    const text = messageOf(list, now)
    const countOf = (id: string | null, label: string) => {
        const count = now.answers.filter((one) => one === id).length
        return count === 0 ? [] : [`${count}  ${clean(label)}`]
    }
    const counts = [
        clean(shown.question),
        ...shown.options.flatMap(({ id, label }) => countOf(id, label)),
        ...countOf(null, "No answer"),
    ]
    const said = sentencesOf(now, text)
    const line = (
        <Input
            key={keyOf(now)}
            autoFocus
            label={
                text === ""
                    ? "No answer yet"
                    : "To put these answers in the prompt box, press 1"
            }
            submitLabel="back"
            onInput={async (typed) => {
                if (typed.endsWith("1"))
                    await putChoice($, now, closesOnEscape ? close : null)
            }}
            onSubmit={() =>
                go($, now, (last) => ({
                    ...last,
                    at: shown.items.length - 1,
                }))
            }
        />
    )
    const linesOf = (texts: string[], isBold: boolean) =>
        texts.map((one, place) => (
            <Text key={`${isBold} ${place}`} bold={isBold && place === 0}>
                {one}
            </Text>
        ))
    // Claude Code does not bring a line below the pane's edge into view.
    const fits = heightOf([...counts, ...said], columns) < rows
    const isPut = isStillPut(now, text)
    return (
        <Box flexDirection="column">
            {fits && linesOf(counts, true)}
            {fits && linesOf(said, false)}
            <Box flexDirection="column" flexShrink={0}>
                {line}
                {newerLine(parts, now)}
                {/* With the answers in the prompt, nobody should be told to empty it. */}
                {!isFocused && !isPut && withoutKeyboard({ Text })}
            </Box>
            {!fits && (
                <Box
                    flexDirection="column"
                    {...(isFixed
                        ? { overflowY: "scroll" as const, paddingRight: KEPT }
                        : {})}
                >
                    {linesOf(said, false)}
                    {linesOf(counts, true)}
                </Box>
            )}
        </Box>
    )
}

/**
 * Whether the answers are those that were put in the prompt last. Their text can differ all
 * the same: after resuming, the items have no ticket keys until TCW's list was read.
 */
function isStillPut({ put, isChanged }: Choosing, text: string): boolean {
    return put !== "" && (text === put || !isChanged)
}

/** What became of the answers, and for a refusal the message to type. */
function sentencesOf(now: Choosing, text: string): string[] {
    const { said, putAt } = now
    if (said === "refused" && text !== "") return [REFUSED, text]
    if (said === "unknown") return [UNKNOWN]
    if (putAt === null) return []
    const when = `Put in the prompt at ${timeOf(putAt)}.`
    if (text === "")
        return [
            `${when} You took all answers away since. That text stays there.`,
        ]
    return [
        isStillPut(now, text)
            ? `${when} If it is still there, Enter sends it.`
            : `${when} You changed an answer since. 1 puts the new text there.`,
    ]
}

let isPutting = false

/**
 * Puts the answers in the prompt, where the person reads and sends them. `close` is called
 * then, where the pane covers the prompt.
 */
async function putChoice(
    $: EngineInterface,
    { visits }: Choosing,
    close: (() => Promise<void>) | null
): Promise<void> {
    // The key may be typed twice before the first text is in the prompt.
    if (isPutting) return
    isPutting = true
    try {
        const now = await keptChoice($)
        const list = await knownItems($)
        const text = messageOf(list, now)
        if (text === "" || now.visits !== visits) return
        const said = await putInPrompt($, text, now.put)
        const at = await $.clock.now()
        await changeChoice($, (last) => ({
            ...last,
            visits: last.visits + 1,
            said,
            // When Claude Code did not say, the text may be there.
            ...(said === "refused"
                ? {}
                : {
                      put: text,
                      putAt: said === "in" ? at : null,
                      // An answer may have been changed while the text was on its way.
                      isChanged: messageOf(list, last) !== text,
                  }),
        }))
        if (said === "in" && close !== null) await close()
    } finally {
        isPutting = false
    }
}
