import { describe, expect, test } from "claude-code/testing"

import { choiceCommand, stageCommands, stageSkill } from "./commands"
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

const pick = (...items: string[]) => ["work", "choice", "pick-items", ...items]
const TWO = "tcw work choice pick-items APP-1 APP-2"
const FORTY = Array.from({ length: 40 }, (_, at) => `APP-${at}=Note ${at}`)

/** What a shell command says of a choice; "unreadable" where its items are not certain. */
const CHOICES: [string, ReturnType<typeof choiceCommand>][] = [
    [TWO, pick("APP-1", "APP-2")],
    [
        "tcw -C ../x work choice pick-items APP-1 APP-2",
        ["-C", "../x", ...pick("APP-1", "APP-2")],
    ],
    ["/v/bin/tcw work choice pick-items APP-1 APP-2", pick("APP-1", "APP-2")],
    [`${TWO} | tail -1`, pick("APP-1", "APP-2")],
    [`time ${TWO} 2>&1`, pick("APP-1", "APP-2")],
    [`{ ${TWO}; }`, pick("APP-1", "APP-2")],
    // The items as they are written, with their notes.
    [
        "tcw work choice pick-items 'APP-1=It'\\''s $5 `now` *' APP-2",
        pick("APP-1=It's $5 `now` *", "APP-2"),
    ],
    [
        'tcw work choice pick-items APP-1 "APP-2=A note, 5 $" "APP-3=$ 5, * and {a,b} ~"',
        pick("APP-1", "APP-2=A note, 5 $", "APP-3=$ 5, * and {a,b} ~"),
    ],
    [
        'tcw work choice pick-items APP-1=two\\ words "APP-2=\\$HOME \\`x\\`"',
        pick("APP-1=two words", "APP-2=$HOME `x`"),
    ],
    [
        "tcw work choice pick-items APP-1=costs\\ \\$5 APP-2=5\\ $ APP-3=a~b",
        pick("APP-1=costs $5", "APP-2=5 $", "APP-3=a~b"),
    ],
    [
        `tcw work choice pick-items \\\n${FORTY.map((one) => `    '${one}'`).join(" \\\n")}`,
        pick(...FORTY),
    ],
    // The shell takes a backslash at the end of a line away, and the line break with it.
    [
        'tcw work choice pick-items "APP-1=A long \\\nnote" "APP-2=x\\\\\n"',
        pick("APP-1=A long note", "APP-2=x\\\n"),
    ],
    // Before a carriage return the backslash stays, as in bash.
    [
        'tcw work choice pick-items "APP-1=A long \\\r\nnote" APP-2',
        pick("APP-1=A long \\\r\nnote", "APP-2"),
    ],
    // The last one counts, and one about fewer than two items does not.
    [
        `${TWO}; tcw work choice settle-audit APP-3 APP-4`,
        ["work", "choice", "settle-audit", "APP-3", "APP-4"],
    ],
    [`${TWO}; tcw work choice run-stages "$ITEM"`, pick("APP-1", "APP-2")],
    // What another program's words are makes no difference, nor does the name of a file.
    [`APP_X=$HOME; ${TWO}`, pick("APP-1", "APP-2")],
    [`echo * $X; ${TWO} > "$FILE"`, pick("APP-1", "APP-2")],
    [`${TWO}; cd sub`, pick("APP-1", "APP-2")],
    // Words that the shell changes.
    ["tcw work choice pick-items $ITEMS APP-2", "unreadable"],
    ["tcw work choice pick-items APP-1=${NOTE} APP-2", "unreadable"],
    ['tcw work choice pick-items "$ITEMS" APP-2 APP-3', "unreadable"],
    ['tcw work choice pick-items "APP-1=$(date)" APP-2', "unreadable"],
    ["tcw work choice pick-items APP-1=`date` APP-2", "unreadable"],
    ['tcw work choice pick-items "APP-1=`date`" APP-2', "unreadable"],
    ["tcw work choice pick-items APP-*", "unreadable"],
    ["tcw work choice pick-items APP-1 APP-?", "unreadable"],
    ["tcw work choice pick-items APP-1 APP-[23]", "unreadable"],
    ["tcw work choice pick-items APP-{1,2}", "unreadable"],
    ["tcw work choice pick-items ~/x APP-2", "unreadable"],
    ["tcw work choice pick-items $'APP-1=a\\tb' APP-2", "unreadable"],
    ['tcw -C "$DIR" work choice pick-items APP-1 APP-2', "unreadable"],
    // Another folder, and items after `--`.
    [`cd sub && ${TWO}`, "unreadable"],
    [`chdir sub; ${TWO}`, "unreadable"],
    [`pushd ../x; ${TWO}`, "unreadable"],
    [`popd; ${TWO}`, "unreadable"],
    [`Set-Location x; ${TWO}`, "unreadable"],
    [`sl x; ${TWO}`, "unreadable"],
    [`Push-Location x; ${TWO}`, "unreadable"],
    ["tcw work choice pick-items -- APP-1 APP-2", "unreadable"],
    // PowerShell goes on in the next line after a backquote.
    ["tcw work choice pick-items APP-1 `\n    APP-2", "unreadable"],
    // Whether these are one item or several cannot be told.
    ['tcw work choice pick-items "$@"', "unreadable"],
    ['tcw work choice pick-items "${X[@]}"', "unreadable"],
    ["tcw work choice pick-items $ITEM", "unreadable"],
    // Surely one item, or none.
    ['tcw work choice run-stages "$ITEM"', null],
    ['tcw work choice run-stages "${ITEM}" --json', null],
    ['tcw work choice pick-items "APP-1=$(date)"', null],
    ['cd sub && tcw work choice run-stages "$ITEM"', null],
    ["tcw -C $DIR work choice run-stages APP-1", null],
    ["tcw work choice pick-items APP-1", null],
    ["tcw work choice pick-items --json", null],
    ["tcw work choice", null],
    [`${TWO} --help`, null],
    ["tcw work choice -h", null],
    // No choice.
    [`echo "${TWO}"`, null],
    [`cat <<EOF\n${TWO}\nEOF`, null],
    [`ls # ${TWO}`, null],
    ["tcw work advance APP-1 APP-2", null],
    ["tcw taxonomy choice pick-items APP-1 APP-2", null],
    ["mytcw work choice pick-items APP-1 APP-2", null],
]

describe("the choice that a shell command asks", () => {
    for (const [command, asked] of CHOICES)
        test(JSON.stringify(command), () =>
            expect(choiceCommand(command)).toEqual(asked)
        )
})

test("words that are not certain change nothing in what moves an item", () => {
    expect(of("cd $X && tcw work advance APP-1")).toEqual([
        advance({ isElsewhere: true }),
    ])
    expect(of('tcw work stage prompt spec "$ITEM"')).toEqual([
        prompt("spec", { name: "$ITEM" }),
    ])
})
