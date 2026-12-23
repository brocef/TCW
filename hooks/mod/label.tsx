import type { On } from "claude-code"

import { handShown, itemInHand } from "./hand"
import type { Shown } from "./hand"
import { knownItems } from "./items"
import { isActive } from "./project"
import { clean, shortName, workOf } from "./texts"

/** What the footer says of the item in hand, or null when there is none. */
export function labelOf(shown: Shown | null): string | null {
    if (shown === null) return null
    const { id, key, isNotMoved } = shown
    const label = workOf(key ?? shortName(id), shown)
    return clean(isNotMoved ? `${label}, not moved` : label)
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
