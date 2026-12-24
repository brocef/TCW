import type { EngineInterface } from "claude-code"

import { goToStart as goToQuestion } from "./answering"
import { goToField } from "./browse"
import { goToChoice } from "./choosing"
import { PICK, itemsToPick } from "./picker"
import { moveKeyboard, placeOf, shownInPane } from "./reading"
import { READ_AGAIN } from "./tools"
import type { Place } from "./types"

/**
 * Where the keyboard starts in each view. Claude Code keeps its place in the pane by a number.
 * So a view that takes the place of another one would start on whatever has that number, and
 * `autoFocus` does not change that.
 */

/** How long after a drawing the keyboard is moved, in milliseconds. */
const AFTER_DRAWING = 50

/**
 * The view that was opened and in which the keyboard is not yet where it starts; null once it
 * is there, or once the person moved it.
 */
let coming: Place["kind"] | null = null
let isPlanned = false

/** Puts the keyboard where the view starts that was just opened. */
export async function goToStart($: EngineInterface): Promise<void> {
    coming = placeOf(await shownInPane($))?.kind ?? null
    await tryStart($)
}

/** The keyboard is the person's from now on: they moved it, or closed the pane. */
export function leaveKeyboard(): void {
    coming = null
}

/**
 * To be called at each drawing. The keyboard may have been in the prompt when the view was
 * opened, or the list to pick from may have come later.
 */
export async function startOnceDrawn(
    $: EngineInterface,
    isFocused: boolean
): Promise<void> {
    if (!isFocused || coming === null || isPlanned) return
    // Without this, each move would have the pane drawn, and each drawing would move it.
    if (coming === "picker" && !(await canPick($))) return
    isPlanned = true
    $.clock.after(AFTER_DRAWING, async () => {
        isPlanned = false
        await tryStart($)
    })
}

async function tryStart($: EngineInterface): Promise<void> {
    const wanted = coming
    const place = placeOf(await shownInPane($))
    if (place === undefined || place.kind !== wanted) return
    if ((await goTo($, place)) && coming === wanted) coming = null
}

/** Moves the keyboard to the start of a view, and answers whether it is there. */
async function goTo($: EngineInterface, place: Place): Promise<boolean> {
    if (place.kind === "list") return goToField($, place)
    if (place.kind === "questions") return goToQuestion($)
    if (place.kind === "choice") return goToChoice($)
    if (place.kind === "picker" && (await canPick($)))
        return moveKeyboard($, PICK)
    // Enter opens nothing there, and Up and Down scroll.
    const isMoved = await moveKeyboard($, READ_AGAIN)
    return isMoved && place.kind !== "picker"
}

async function canPick($: EngineInterface): Promise<boolean> {
    return (await itemsToPick($)).length > 0
}
