import type { On } from "claude-code"

import { handShown, itemInHand } from "./hand"
import type { Shown } from "./hand"
import { folderOf, knownItems } from "./items"
import { isActive } from "./project"
import { clean } from "./texts"

const LONGEST_NAME = 24

/** What the footer says of the item in hand, or null when there is none. */
export function labelOf(shown: Shown | null): string | null {
    if (shown === null) return null
    const { id, key, stage, isBlocked, isNotMoved } = shown
    return clean(
        [
            [key ?? shortName(id), stage].filter(Boolean).join(" "),
            ...(isBlocked ? ["blocked"] : []),
            ...(isNotMoved ? ["not moved"] : []),
        ].join(", ")
    )
}

/** An item's folder name without its date, cut to fit. */
function shortName(id: string): string {
    const name = folderOf(id).replace(/^\d{4}-\d{2}-\d{2}-/, "")
    return name.length > LONGEST_NAME
        ? `${name.slice(0, LONGEST_NAME - 1)}…`
        : name
}

/** Draws the item in hand after the labels at the right end of the footer. */
export function drawLabel(on: On): void {
    on("ui.render", { component: "SessionMode" }, async ($, e, next) => {
        if (!isActive()) return next(e)
        const shown = handShown(await itemInHand($), await knownItems($))
        const label = labelOf(shown)
        if (label === null) return next(e)
        const modes = [...e.props.modes, label]
        return next({ ...e, props: { ...e.props, modes } })
    })
}
