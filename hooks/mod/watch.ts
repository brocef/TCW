import { atom, read, update } from "claude-code"
import type { EngineInterface, Timer } from "claude-code"

import { readAgents } from "./agents"
import { isActive } from "./project"
import { placeOf, shownInPane } from "./reading"
import type { Watched } from "./types"

const PANE = "tcw"
/** How long the view shows what it read, in milliseconds. */
const PERIOD = 10_000

/** What the view last read of the subagents and of other sessions. */
const watched = atom(
    { plugin: "tcw", key: "watched" } as const,
    { agents: [], readAt: null } as Watched,
    { shape: "watched-1" }
)

export async function lastWatched($: EngineInterface): Promise<Watched> {
    return read($, watched)
}

/** The mod's one timer that repeats. It runs only while the view is in the pane. */
let timer: Timer | null = null
let reading: Promise<void> | null = null

/** Called when the pane may have come to show the view, or something else. */
export async function watchView($: EngineInterface): Promise<void> {
    if ((await whereIsView($)) === "away") return stopWatching()
    if (timer !== null) return
    timer = $.clock.every(PERIOD, () => void lookAgain($))
    await readNow($)
}

/** Ends the timer: the pane was closed, or shows something else. */
export function stopWatching(): void {
    timer?.cancel()
    timer = null
}

async function lookAgain($: EngineInterface): Promise<void> {
    const where = await whereIsView($)
    if (where === "away") return stopWatching()
    // One reading that takes long is not joined by a second.
    if (where === "shown" && reading === null) await readNow($)
}

/** Whether the person sees the view, or another plugin's pane in front of it. */
async function whereIsView(
    $: EngineInterface
): Promise<"shown" | "behind" | "away"> {
    if (!isActive() || placeOf(await shownInPane($))?.kind !== "progress")
        return "away"
    const pane = (await $.ui.panes()).find(({ id }) => id === PANE)
    if (pane === undefined) return "away"
    return pane.isShown ? "shown" : "behind"
}

/** What `r` does. The answer of a reading under way may be too old for it. */
export async function readWatchedAgain($: EngineInterface): Promise<void> {
    await reading
    await readNow($)
}

/** Reads everything once. While that is under way, all who ask share it. */
async function readNow($: EngineInterface): Promise<void> {
    reading ??= readAll($).finally(() => {
        reading = null
    })
    await reading
}

async function readAll($: EngineInterface): Promise<void> {
    const agents = await readAgents($)
    const readAt = await $.clock.now()
    await update($, watched, () => ({ agents, readAt }))
}
