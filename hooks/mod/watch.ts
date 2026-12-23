import { atom, read, update } from "claude-code"
import type { EngineInterface, Timer } from "claude-code"

import { readAgents } from "./agents"
import { renewEntry, storeProblem } from "./entries"
import { readOthers } from "./others"
import { isActive } from "./project"
import { placeOf, shownInPane } from "./reading"
import { lastProject, readProject } from "./tcw"
import type { Watched } from "./types"

const PANE = "tcw"
/** How long the view shows what it read, in milliseconds. */
const PERIOD = 10_000

/** What the view last read of the subagents and of other sessions. */
const watched = atom(
    { plugin: "tcw", key: "watched" } as const,
    {
        agents: [],
        others: [],
        isAll: false,
        project: null,
        problems: { project: null, sessions: null, store: null },
        readAt: null,
    } as Watched,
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
    try {
        if ((await whereIsView($)) === "away") return stopWatching()
        if (timer !== null) return
        timer = $.clock.every(PERIOD, () => void lookAgain($).catch(nothing))
        await readNow($)
    } catch {
        // As for a reading by the timer.
    }
}

/** Claude Code exited, or loaded the mod again, while something was being read. */
function nothing(): void {}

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

/** Shows the sessions of all projects, or again those of this one. */
export async function showAll(
    $: EngineInterface,
    isAll: boolean
): Promise<void> {
    await update($, watched, (last) => ({ ...last, isAll }))
}

/** What `r` does. The answer of a reading under way may be too old for it. */
export async function readWatchedAgain($: EngineInterface): Promise<void> {
    // Nothing else asks `tcw` again but the next message.
    if (projectProblem() !== null) {
        renewEntry()
        await readProject($)
    }
    await reading
    await readNow($)
}

/** Why this session has no entry, when its project is not known. */
function projectProblem(): string | null {
    const answer = lastProject()
    if (answer === null) return null
    if (!answer.isAnswered) return answer.problem
    return answer.value.id === null
        ? "tcw did not say which project this is."
        : null
}

/** Reads everything once. While that is under way, all who ask share it. */
async function readNow($: EngineInterface): Promise<void> {
    reading ??= readAll($).finally(() => {
        reading = null
    })
    await reading
}

async function readAll($: EngineInterface): Promise<void> {
    const own = await $.session.id()
    const [agents, others] = await Promise.all([
        readAgents($).catch(() => []),
        readOthers($, own),
    ])
    const readAt = await $.clock.now()
    const answer = lastProject()
    await update($, watched, (last) => ({
        ...last,
        agents,
        others: others?.rows ?? [],
        project: answer?.isAnswered ? answer.value.id : null,
        problems: {
            project: projectProblem(),
            sessions: others?.problem ?? null,
            store: storeProblem(),
        },
        readAt,
    }))
}
