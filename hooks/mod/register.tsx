import type { Register } from "claude-code"

import { enterProject } from "./project"

/**
 * TCW's own interface inside Claude Code. Each part of it is in a file of its
 * own; this one only says when they start.
 */
export const register: Register = (on, options) => {
    if (options.interface === false) return

    // A session that already has a screen when it starts: the terminal.
    on("session.start", async ($, e, next) => {
        if (e.surface !== null) await enterProject($)
        return next(e)
    })

    // One whose screen joins later: the desktop app and VS Code. Under
    // `claude -p` no screen ever does, so nothing starts there.
    on("session.attach", async ($, e, next) => {
        await enterProject($)
        return next(e)
    })
}
