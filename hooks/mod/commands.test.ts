import { describe, expect, test } from "claude-code/testing"

import { stageCommands, stageSkill } from "./commands"
import type { StageCommand } from "./commands"

const OWN = "/w/app"
const of = (command: string) => stageCommands(command, OWN)

const advance = (more: Partial<StageCommand> = {}): StageCommand => ({
    verb: "advance",
    name: "APP-1",
    stage: null,
    isDryRun: false,
    to: null,
    isElsewhere: false,
    isBackground: false,
    ...more,
})
const prompt = (stage: string, more: Partial<StageCommand> = {}) =>
    advance({ verb: "prompt", stage, ...more })

/** What a shell command holds, in order. */
const HOLDS: [string, StageCommand[]][] = [
    ["tcw work advance APP-1", [advance()]],
    ["tcw work advance APP-1 --to qa", [advance({ to: "qa" })]],
    ["tcw work advance --to qa APP-1", [advance({ to: "qa" })]],
    ["tcw work advance --to=qa APP-1", [advance({ to: "qa" })]],
    ["tcw work advance --force --reason 'agreed in person' APP-1", [advance()]],
    ["tcw work advance -- APP-1", [advance()]],
    [
        "tcw work discard --reason duplicate APP-1",
        [advance({ verb: "discard" })],
    ],
    ["tcw work stage prompt spec APP-1", [prompt("spec")]],
    ["tcw work stage prompt --no-exec spec APP-1", [prompt("spec")]],
    ["tcw work advance --t=spec APP-1", [advance({ to: "spec" })]],
    ["tcw work advance APP-1 --dry-run", [advance({ isDryRun: true })]],
    ["tcw work advance APP-1 --dry", [advance({ isDryRun: true })]],
    // Another folder, and the session's own.
    ["tcw -C /w/other work advance APP-1", [advance({ isElsewhere: true })]],
    ["tcw -C=/w/other work advance APP-1", [advance({ isElsewhere: true })]],
    ["tcw -C '/w/my app' work advance APP-1", [advance({ isElsewhere: true })]],
    [
        "tcw -C tcw://other.path/ work stage prompt spec APP-1",
        [prompt("spec", { isElsewhere: true })],
    ],
    ["tcw -C /w/app/ work advance APP-1", [advance()]],
    ["tcw -C . work advance APP-1", [advance()]],
    ["cd /w/app && tcw work advance APP-1", [advance()]],
    ["cd /w/other && tcw work advance APP-1", [advance({ isElsewhere: true })]],
    [
        "cd /w/other && tcw -C . work advance APP-1",
        [advance({ isElsewhere: true })],
    ],
    ["cd && tcw work advance APP-1", [advance({ isElsewhere: true })]],
    ["pushd ../x; tcw work advance APP-1", [advance({ isElsewhere: true })]],
    [
        "Set-Location C:\\w; tcw work advance APP-1",
        [advance({ isElsewhere: true })],
    ],
    ["tcw work advance APP-1; cd /w/other", [advance()]],
    ["cd /w/other; make; cd /w/app; tcw work advance APP-1", [advance()]],
    // Where a command starts.
    ["git status; tcw work advance APP-1", [advance()]],
    ["false || tcw work advance APP-1", [advance()]],
    ["git pull\nsource ~/.bashrc\ntcw work advance APP-1", [advance()]],
    ["echo x | tcw work advance APP-1", [advance()]],
    ["(tcw work advance APP-1)", [advance()]],
    ["{ tcw work advance APP-1; }", [advance()]],
    ["echo $(tcw work advance APP-1)", [advance()]],
    ["echo `tcw work advance APP-1`", [advance()]],
    ['now="$(tcw work advance APP-1)"', [advance()]],
    ["TCW_X=1 OTHER='a b' tcw work advance APP-1", [advance()]],
    [
        "if tcw work advance APP-1; then echo; else tcw work advance APP-1; fi",
        [advance(), advance()],
    ],
    ["for x in 1; do tcw work advance APP-1; done", [advance()]],
    ["! tcw work advance APP-1", [advance()]],
    ["time env A=1 tcw work advance APP-1", [advance()]],
    ["exec command tcw work advance APP-1", [advance()]],
    // The program's name, and what may stand around the rest.
    ["/opt/bin/tcw work advance APP-1", [advance()]],
    ['"/my programs/tcw" work advance APP-1', [advance()]],
    ["tcw.exe work advance APP-1", [advance()]],
    ["& tcw work advance APP-1", [advance()]],
    ["& C:\\bin\\tcw.exe work advance APP-1", [advance()]],
    ["tcw work advance 'APP-1'", [advance()]],
    ["tcw work advance APP-1 2>&1 | tail -1", [advance()]],
    ["tcw work advance APP-1 > /tmp/out 2> /tmp/err", [advance()]],
    ["tcw work advance APP-1 &> /tmp/out", [advance()]],
    ["tcw work \\\n    advance APP-1", [advance()]],
    ["tcw work advance APP-1 # then tcw work advance APP-2", [advance()]],
    ['tcw work advance "$item"', [advance({ name: "$item" })]],
    // In the background.
    ["tcw work advance APP-1 &", [advance({ isBackground: true })]],
    [
        "tcw work advance APP-1 && echo done &",
        [advance({ isBackground: true })],
    ],
    ["(tcw work advance APP-1) &", [advance({ isBackground: true })]],
    ["make & tcw work advance APP-1", [advance()]],
    // Several, in order.
    [
        "tcw work advance APP-1 && tcw work stage prompt plan APP-2",
        [advance(), prompt("plan", { name: "APP-2" })],
    ],
]

describe("a shell command holds", () => {
    for (const [command, held] of HOLDS)
        test(command, () => expect(of(command)).toEqual(held))
})

const HOLD_NONE = [
    'git commit -m "then run tcw work advance APP-1"',
    "git commit -m 'one\ntcw work advance APP-1\ntwo'",
    'git commit -m "say \\"\ntcw work advance APP-1\n\\" there"',
    'git commit -m "$(cat <<\'EOF\'\nA "quoted" word\ntcw work advance APP-1\nEOF\n)"',
    "cat > notes.md <<EOF\ntcw work advance APP-1\nEOF",
    "cat <<-'END' > notes.md\n\ttcw work advance APP-1\n\tEND",
    "echo tcw work advance APP-1",
    "# tcw work advance APP-1",
    "grep 'x' a.md # ; tcw work advance APP-1",
    "tcw work advance",
    "tcw work advance --help",
    "tcw work advance APP-1 --help",
    "tcw work stage prompt request",
    "tcw work show APP-1",
    "tcw work stage APP-1",
    "tcw taxonomy advance APP-1",
    "mytcw work advance APP-1",
    "tcw-old work advance APP-1",
    "tcw",
    "",
    "echo $((1 + 2)) 'unfinished",
    'echo "unfinished $(tcw',
]

describe("a shell command holds nothing of the kind", () => {
    for (const command of HOLD_NONE)
        test(JSON.stringify(command), () => expect(of(command)).toEqual([]))
})

test("what follows a heredoc is read again", () => {
    expect(
        of("cat > a <<EOF && echo\nit's\nEOF\ntcw work advance APP-1")
    ).toEqual([advance()])
})

test("a long command is read quickly", () => {
    const before = Date.now()
    // About 60,000 letters: some 25 milliseconds, where time that grows with the square
    // of the length would take minutes. The limit leaves room for a busy computer.
    of(`echo ${"tcw work $(echo \"a 'b' `c`\") ".repeat(2000)}`)
    expect(Date.now() - before).toBeLessThan(2000)
})

test("the two skills name an item and a stage", () => {
    const held = prompt("spec")
    for (const name of [
        "tcw:stage-prompt",
        "tcw:stage-subagent",
        "stage-prompt",
    ])
        expect(stageSkill(name, "spec APP-1"), name).toEqual(held)
    expect(
        stageSkill(
            "tcw:stage-subagent",
            "  spec 'APP-1' it's in tcw work advance APP-2"
        )
    ).toEqual(held)
    expect(stageSkill("tcw:stage-prompt", "inbox")).toBe(null)
    expect(stageSkill("tcw:stage-prompt", "")).toBe(null)
    expect(stageSkill("tcw:work", "spec APP-1")).toBe(null)
})

/** The folder that Git Bash, PowerShell and Command Prompt each write in their own way. */
for (const [folder, isElsewhere] of [
    ["C:/w/app", false],
    ["/c/w/app", false],
    ["c:/w/app/", false],
    ["C:/W/App", false],
    ["'C:\\w\\app'", false],
    ["/c/w/app-2", true],
    ["/d/w/app", true],
] as const)
    test(`on Windows, ${folder} is ${isElsewhere ? "another" : "the session's"} folder`, () => {
        const own = "C:\\w\\app"
        const found = [advance({ isElsewhere })]
        const move = "tcw work advance APP-1"
        expect(stageCommands(`cd ${folder} && ${move}`, own)).toEqual(found)
        expect(
            stageCommands(`tcw -C ${folder} work advance APP-1`, own)
        ).toEqual(found)
        const cwd = folder.replace(/'/g, "")
        expect(stageCommands(move, own, cwd)).toEqual(found)
    })

test("elsewhere than on Windows, capitals tell folders apart, and /c is no disk", () => {
    const away = [advance({ isElsewhere: true })]
    const move = "tcw work advance APP-1"
    expect(stageCommands(`cd /W/app && ${move}`, "/w/app")).toEqual(away)
    expect(stageCommands(`cd c:/x && ${move}`, "/c/x")).toEqual(away)
})

test("on Windows, tcw may be written with its ending, in capitals or not", () => {
    for (const program of ["tcw.exe", "tcw.EXE", "C:/venv/Scripts/TCW.exe"])
        expect(of(`${program} work advance APP-1`)).toEqual([advance()])
})
