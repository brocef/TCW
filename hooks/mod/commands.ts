/** Every stage `tcw` knows, by the word it prints after a move. */
export const STAGES = [
    "inbox",
    "request",
    "spec",
    "plan",
    "implement",
    "review",
    "qa",
    "completed",
    "discarded",
    "postmortem",
]

/** One command that says which item is being worked on. */
export type StageCommand = {
    verb: "advance" | "discard" | "prompt"
    /** The item, as the command names it. */
    name: string
    /** The stage whose text is asked for, with `prompt` only. */
    stage: string | null
    /** The stage that a move names, with `--to`. */
    to: string | null
    isDryRun: boolean
    /** Whether it runs in another folder than the session's own. */
    isElsewhere: boolean
    /** Whether it is left to run by itself, so that its result comes later. */
    isBackground: boolean
}

/** One program with its arguments, and the mark that ends it. */
type Simple = { words: string[]; end: string }

/**
 * The programs a shell command starts, in order, with quotes taken away. It knows as much of
 * a shell as is needed to tell a command from a text that only holds its words: quotes,
 * comments, heredocs, and commands inside commands.
 */
function programsIn(text: string): Simple[] {
    const found: Simple[] = []
    let at = 0

    /** Reads commands up to the mark that closes them, or to the end. */
    const readList = (close: string) => {
        let words: string[] = []
        let word: string | null = null
        // The word after `>` is a file, and no argument.
        let isFile = false
        const heredocs: { mark: string; isIndented: boolean }[] = []
        const add = (more: string) => (word = (word ?? "") + more)
        const endWord = () => {
            if (word !== null && !isFile) words.push(word)
            if (word !== null) isFile = false
            word = null
        }
        const endCommand = (end: string) => {
            endWord()
            isFile = false
            if (words.length > 0) found.push({ words, end })
            words = []
            at += end.length
        }
        const next = (pattern: RegExp) => {
            pattern.lastIndex = at
            return pattern.exec(text)
        }

        while (at < text.length) {
            const letter = text[at] ?? ""
            if (letter === close) {
                endCommand("")
                at += 1
                return
            }
            if (letter === "\n") {
                endCommand("\n")
                for (const heredoc of heredocs.splice(0)) skipHeredoc(heredoc)
            } else if (/\s/.test(letter)) {
                endWord()
                at += 1
            } else if (letter === "#" && word === null) {
                const end = text.indexOf("\n", at)
                at = end < 0 ? text.length : end
            } else if (letter === "\\") {
                const after = text[at + 1] ?? ""
                // A folder's name on Windows has them without meaning to escape.
                if (after !== "\n")
                    add(/[\w.]/.test(after) ? `\\${after}` : after)
                at += 2
            } else if (letter === "'") {
                const end = text.indexOf("'", at + 1)
                add(text.slice(at + 1, end < 0 ? undefined : end))
                at = end < 0 ? text.length : end + 1
            } else if (letter === '"') {
                add(readQuoted())
            } else if (isInner()) {
                add(readInner())
            } else if (letter === "(") {
                endCommand("(")
                const first = found.length
                readList(")")
                if (next(/\s*&(?![&>])/y) !== null)
                    for (const one of found.slice(first)) one.end = "&"
            } else if (/[<>]/.test(letter) || next(/&>/y) !== null) {
                // `2` in `2>&1` is no word either.
                if (word !== null && /^\d+$/.test(word)) word = null
                endWord()
                const mark = next(/<<<|<<-?|&?>>|[<>&]?[<>][&|]?/y)?.[0] ?? ""
                at += mark.length
                if (/^<<-?$/.test(mark)) {
                    const name = next(/\s*(['"]?)([^\s'";&|<>()]+)\1/y)
                    at += name?.[0].length ?? 0
                    heredocs.push({
                        mark: name?.[2] ?? "",
                        isIndented: mark === "<<-",
                    })
                } else isFile = true
            } else {
                const mark = next(/&&|\|\||\|&|[;&|)]/y)?.[0]
                if (mark !== undefined) endCommand(mark)
                else {
                    add(letter)
                    at += 1
                }
            }
        }
        endCommand("")
    }

    const skipHeredoc = (heredoc: { mark: string; isIndented: boolean }) => {
        while (at < text.length) {
            const end = text.indexOf("\n", at)
            const line = text.slice(at, end < 0 ? undefined : end)
            at = end < 0 ? text.length : end + 1
            const mark = heredoc.isIndented ? line.replace(/^\t+/, "") : line
            if (mark.replace(/\r$/, "") === heredoc.mark) return
        }
    }

    /** Whether a command inside a word starts here. */
    const isInner = () => text[at] === "`" || text.startsWith("$(", at)

    /** Reads it, and gives something in its place: what it prints is not known. */
    const readInner = () => {
        const isSum = text.startsWith("$((", at)
        const close = text[at] === "`" ? "`" : ")"
        at += text[at] === "`" ? 1 : 2
        if (isSum) {
            const end = text.indexOf("))", at)
            at = end < 0 ? text.length : end + 2
        } else readList(close)
        return "$()"
    }

    const readQuoted = () => {
        let quoted = ""
        for (at += 1; at < text.length && text[at] !== '"';) {
            if (isInner()) quoted += readInner()
            else {
                const isEscaped = /^\\["$`\\]/.test(text.slice(at, at + 2))
                quoted += text[at + (isEscaped ? 1 : 0)] ?? ""
                at += isEscaped ? 2 : 1
            }
        }
        at += 1
        return quoted
    }

    readList("")
    return found
}

/** What may stand before a program's name. */
const BEFORE = new Set(
    "if then elif else while until do ! { time env exec command".split(" ")
)

/** A program with its arguments, without the words that may stand before it. */
function programOf(words: string[]): string[] {
    const at = words.findIndex(
        (word) => !BEFORE.has(word) && !/^\w+=/.test(word)
    )
    return at < 0 ? [] : words.slice(at)
}

/**
 * A folder's name in one form, to compare it. On Windows capitals make no difference, and
 * Git Bash writes `C:\w` as `/c/w`.
 */
function plain(folder: string, isWindows: boolean): string {
    const name = folder.replace(/\\/g, "/").replace(/(?!^)\/+$/, "")
    return isWindows
        ? name.toLowerCase().replace(/^\/([a-z])(?=\/|$)/, "$1:")
        : name
}

/**
 * The commands of `tcw` in a shell command that name an item: a move, or a stage's text. The
 * name must stand where a command starts, so the same words in a commit message do not
 * count. `own` is the session's folder, and `cwd` the one that an earlier `cd` left the shell in.
 */
export function stageCommands(
    text: string,
    own: string,
    cwd = own
): StageCommand[] {
    const found: StageCommand[] = []
    const programs = programsIn(text)
    const isWindows = /^[A-Za-z]:/.test(own)
    const isAway = (folder: string | undefined, before: boolean) =>
        folder === "."
            ? before
            : plain(folder ?? "", isWindows) !== plain(own, isWindows)
    let isElsewhere = isAway(cwd, false)

    for (const [at, { words }] of programs.entries()) {
        const [program = "", ...args] = programOf(words)
        if (/^(?:cd|pushd|Set-Location)$/.test(program))
            isElsewhere = isAway(
                args.find((word) => !word.startsWith("-")),
                isElsewhere
            )
        if (!/(?:^|[\\/])tcw(?:\.exe)?$/i.test(program)) continue
        let isOther = isElsewhere
        while (args[0]?.startsWith("-")) {
            const option = args.shift() ?? ""
            if (option.startsWith("-C"))
                isOther = isAway(
                    option.slice(2).replace(/^=/, "") || args.shift(),
                    isOther
                )
        }
        const command = commandOf(args)
        if (command !== null)
            found.push({
                ...command,
                isElsewhere: isOther,
                isBackground: isLeftRunning(programs, at),
            })
    }
    return found
}

/** Reads the words after `tcw` and its own options. */
function commandOf(
    args: string[]
): Omit<StageCommand, "isElsewhere" | "isBackground"> | null {
    const [axis, verb, ...rest] = args
    const isPrompt = verb === "stage" && rest.shift() === "prompt"
    if (axis !== "work") return null
    if (!isPrompt && verb !== "advance" && verb !== "discard") return null
    const names: string[] = []
    let isDryRun = false
    let to: string | null = null
    while (rest.length > 0) {
        const word = rest.shift() ?? ""
        if (word === "--") names.push(...rest.splice(0))
        else if (!word.startsWith("-")) names.push(word)
        else if (/^(?:-h|--h\w*)$/.test(word)) return null
        // `tcw` accepts the first letters of an option for the whole.
        else if (/^--d[\w-]*$/.test(word)) isDryRun = true
        else if (/^--to?(?:=|$)/.test(word))
            to = /=(.*)/.exec(word)?.[1] ?? rest.shift() ?? null
        else if (/^--(?:t|r)\w*$/.test(word)) rest.shift()
    }
    const stage = isPrompt ? names.shift() : null
    const [name] = names
    if (stage === undefined || name === undefined) return null
    return {
        verb: isPrompt ? "prompt" : (verb as "advance" | "discard"),
        name,
        stage,
        to,
        isDryRun,
    }
}

/** Whether the program at `at` is started with `&`, alone or with those it is joined to. */
function isLeftRunning(programs: Simple[], at: number): boolean {
    let last = at
    while (/^(?:&&|\|\||\|&?)$/.test(programs[last]?.end ?? "")) last += 1
    return programs[last]?.end === "&"
}

/** What one of the two skills that load a stage's text is asked for. */
export function stageSkill(name: string, args: string): StageCommand | null {
    if (!/^(?:tcw:)?stage-(?:prompt|subagent)$/.test(name)) return null
    const [stage = "", item = ""] = args
        .trim()
        .split(/\s+/)
        .map((word) => word.replace(/^(['"])(.*)\1$/, "$2"))
    if (item === "") return null
    return {
        verb: "prompt",
        name: item,
        stage,
        to: null,
        isDryRun: false,
        isElsewhere: false,
        isBackground: false,
    }
}
