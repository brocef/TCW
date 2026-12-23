import type { EngineInterface } from "claude-code"

/**
 * The terminals in which Claude Code's own drawing shows a link as its words
 * alone, by the name each gives itself. In any other, a link would print its whole
 * address. Seen in Claude Code 2.1.356 with each one's environment variables set, not
 * in the programs themselves.
 */
const SHOWING_LINKS = new Set(["iTerm.app", "ghostty", "WezTerm", "vscode"])

let isShowingLinks = false
let mark = "●"

/** The mark Claude Code draws at the start of a reply: another one on macOS. */
export function replyMark(): string {
    return mark
}

/** Whether a link can be drawn without its address in this session's terminal. */
export function showsLinks(): boolean {
    return isShowingLinks
}

/**
 * Learns which terminal this is. It does not change during a session. Where that
 * cannot be told, replies get titles without links.
 */
export async function learnTerminal($: EngineInterface): Promise<void> {
    let platform
    try {
        platform = (await $.session.info()).platform
    } catch {
        // Claude Code 2.1.299 cannot say, so the mark to draw is not known.
        isShowingLinks = false
        return
    }
    mark = platform === "macos" ? "⏺" : "●"
    const name = await $.env.get("TERM_PROGRAM")
    // Kitty gives no name. Its mark goes when another program, such as tmux, draws.
    const isKitty = (await $.env.get("TERM")) === "xterm-kitty"
    const isRefused = (await $.env.get("FORCE_HYPERLINK")) === "0"
    isShowingLinks = !isRefused && (isKitty || SHOWING_LINKS.has(name ?? ""))
}
