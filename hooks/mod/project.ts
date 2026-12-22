import type { EngineInterface } from "claude-code"

const MARKER = ".tcw/tcw-config.yaml"

let isInProject = false

/** Whether this session is in a TCW project and has a screen to draw on. */
export function isActive(): boolean {
    return isInProject
}

/**
 * Starts the mod when the session's folder is in a TCW project, and answers
 * whether this call is the one that started it.
 */
export async function enterProject($: EngineInterface): Promise<boolean> {
    if (isInProject) return false
    const isFound = await isTcwProject($, await $.session.root())
    // Another screen may have joined while the folders were looked at.
    if (isInProject || !isFound) return false
    isInProject = true
    return true
}

/**
 * Whether a folder, or one above it, is a TCW project. This is the one time the
 * mod looks for a TCW file itself, so that outside a TCW project it never
 * starts `tcw`.
 */
async function isTcwProject(
    $: EngineInterface,
    folder: string
): Promise<boolean> {
    for (let at = folder; ; at = parentOf(at)) {
        if (await $.fs.exists(`${at.replace(/[\\/]$/, "")}/${MARKER}`))
            return true
        if (parentOf(at) === at) return false
    }
}

/** The folder that holds `folder`, or `folder` itself at the top of a disk. */
function parentOf(folder: string): string {
    const end = Math.max(folder.lastIndexOf("/"), folder.lastIndexOf("\\"))
    if (end < 0) return folder
    const parent = folder.slice(0, end)
    // The top of a disk keeps its separator: `/`, or `C:\`.
    return parent === "" || /^[A-Za-z]:$/.test(parent)
        ? folder.slice(0, end + 1)
        : parent
}
