import type { Elements, EngineInterface, On, RenderElement } from "claude-code"

import { isReadingItems, knownItems, readItemsIfNone } from "./items"
import {
    countMentions,
    forgetTexts,
    mentionedItems,
    noteText,
} from "./mentions"
import { isActive } from "./project"
import { nameOf } from "./texts"
import type { ItemList } from "./types"

/** How many of the items mentioned in the conversation can be picked. */
const SHOWN = 20

/** The doors by which the person's words, and Claude's replies, come in. */
const SAID = ["prompt", "command", "response"] as const
/** Who may have said them. A prompt can also come from a program. */
const SPEAKERS = ["composer", "bridge", "sdk", "model"]

/** Follows which items the person and Claude mention. */
export function followMentions(on: On): void {
    on("session.append", { door: SAID }, async ($, e, next) => {
        const { message, origin, agentId, door } = e
        if (isActive()) await readItemsIfNone($)
        if (
            isActive() &&
            agentId === undefined &&
            message.isMeta !== true &&
            SPEAKERS.includes(origin.kind)
        ) {
            for (const block of message.content) {
                if (block.type !== "text" || typeof block.text !== "string")
                    continue
                noteText(
                    door === "command" ? argumentsOf(block.text) : block.text
                )
            }
            // During a read of the list, what was noted is counted at its end.
            if (!isReadingItems()) await countMentions($, await knownItems($))
        }
        return next(e)
    })
    // `/clear`, for one, ends a conversation and not the program.
    on("session.end", (_, e, next) => {
        forgetTexts()
        return next(e)
    })
}

/** What the person typed after a command's name; the rest is Claude Code's. */
function argumentsOf(command: string): string {
    return /<command-args>([\s\S]*)<\/command-args>/.exec(command)?.[1] ?? ""
}

/** The list a person picks an item from with Up, Down and Enter. */
export async function pickerOf(
    $: EngineInterface,
    { Text, Select }: Pick<Elements["terminal"], "Text" | "Select">,
    list: ItemList,
    onPick: (id: string) => Promise<void>
): Promise<RenderElement> {
    if (list.readAt === null && list.problem === null) {
        return <Text>Reading the project's items…</Text>
    }
    const items = (await mentionedItems($, list)).slice(0, SHOWN)
    if (items.length === 0) {
        return (
            <Text>
                No item of this project has been mentioned in this conversation.
                To open one by name, type /tcw-work-item and its ID.
            </Text>
        )
    }
    return (
        <Select
            key="pick"
            autoFocus
            label="Pick an item"
            options={items.map(({ id, stage }) => ({
                value: id,
                label: `${nameOf(list, id)} (${stage})`,
            }))}
            onSelect={(id) => onPick(id)}
        />
    )
}
