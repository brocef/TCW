import { describe, expect, test } from "claude-code/testing"

import { stageCommands } from "./commands"
import { judge, saidBy } from "./moves"
import type { Outcome } from "./moves"

const MOVE = "tcw work advance APP-1"
const MOVED: Outcome = { isMoved: true, stage: null }
const REFUSED: Outcome = { isMoved: false }
/** Only the item itself can tell. */
const UNCLEAR: Outcome = { isMoved: null }
const to = (stage: string): Outcome => ({ isMoved: true, stage })

type Case = {
    command?: string
    text?: string
    /** The item's stage before the command, and by the list read after it. */
    before?: string | null
    after?: string | null
}
const outcome = ({
    command = MOVE,
    text = "",
    before = "plan",
    after = "plan",
}: Case) => judge(stageCommands(command, "/w/app"), text, { before, after })

const EXIT_3 = "Exit code 3\nadvance: refused, no plan is written"

const CASES: [string, Case, Outcome | null][] = [
    ["exit code 3 is a refusal", { text: EXIT_3 }, REFUSED],
    [
        "a reason cut out by a pipe is not clear, since the list may be late",
        { command: `${MOVE} 2>&1 | tail -1`, text: "no plan is written" },
        UNCLEAR,
    ],
    [
        "nor is a call the person turned down",
        { text: "The user doesn't want to proceed with this tool use." },
        UNCLEAR,
    ],
    [
        "nor output that was thrown away",
        { command: `${MOVE} > /dev/null` },
        UNCLEAR,
    ],
    [
        "nor Claude Code's own sentence for no output",
        { text: "(Bash completed with no output)" },
        UNCLEAR,
    ],
    [
        "nor one that only names the stage it was at",
        { text: "still at:\nplan\n" },
        UNCLEAR,
    ],
    [
        "nor a stage within a sentence",
        { text: "cannot go to implement" },
        UNCLEAR,
    ],
    ["a list with another stage is a move", { after: "implement" }, MOVED],
    [
        "a stage on a line of its own is a move, though the list is late",
        { text: "warning: x\n  implement\r\ncommitted" },
        to("implement"),
    ],
    [
        "one move that printed its stage worked, though the line ended with 3",
        { command: `${MOVE}; exit 3`, text: "Exit code 3\nimplement" },
        to("implement"),
    ],
    [
        "of two moves with exit code 3, the last is taken for refused",
        {
            command: `${MOVE} && ${MOVE}`,
            text: `Exit code 3\nimplement\nno round`,
        },
        REFUSED,
    ],
    [
        "of two moves that worked, the last stage printed counts",
        { command: `${MOVE} && ${MOVE}`, text: "implement\nreview" },
        to("review"),
    ],
    [
        "a dry run beside it does not make it two",
        {
            command: `${MOVE} --dry-run; ${MOVE}; exit 3`,
            text: "Exit code 3\nimplement",
        },
        to("implement"),
    ],
    [
        "another exit code says nothing by itself",
        { text: "Exit code 5\nx", after: "implement" },
        MOVED,
    ],
    // Stages that something else printed.
    [
        "nor the stage of another item's move",
        {
            command: `tcw work advance APP-2 | tail -1; ${MOVE} | tail -1`,
            text: "spec\nno accepted review",
            before: "review",
            after: "review",
        },
        UNCLEAR,
    ],
    [
        "nor that, where this one could have come there",
        {
            command: `tcw work advance APP-2 | tail -1; ${MOVE} | tail -1`,
            text: "review\nno plan is written",
        },
        UNCLEAR,
    ],
    [
        "nor the folders of an item",
        {
            command: `${MOVE} | tail -2; ls docs/x`,
            text: "no accepted review\nimplement\nplan\nspec",
            before: "review",
            after: "review",
        },
        UNCLEAR,
    ],
    [
        "nor its only folder, of a stage it was at before",
        {
            command: `${MOVE} | tail -2; ls docs/x`,
            text: "no plan is written\nspec",
        },
        UNCLEAR,
    ],
    [
        "nor two stages after one move",
        {
            text: "no plan is written\nimplement\nplan",
            before: "spec",
            after: "spec",
        },
        UNCLEAR,
    ],
    [
        "nor another stage than the one asked for",
        { command: `${MOVE} --to spec | tail -1; ls`, text: "review" },
        UNCLEAR,
    ],
    [
        "nor the stage it was at, though that was asked for",
        { command: `${MOVE} --to plan | tail -1; ls`, text: "no\nplan" },
        UNCLEAR,
    ],
    [
        "a move back that was asked for prints that stage, also elsewhere",
        {
            command: `tcw -C /w/b work advance APP-1 --to spec --reason x`,
            text: "spec",
        },
        to("spec"),
    ],
    [
        "of a second try, one of the two printed a stage, also elsewhere",
        {
            command: `cd /w/b; ${MOVE} || ${MOVE} --force`,
            text: "no\nimplement",
        },
        to("implement"),
    ],
    [
        "with exit code 3 it is a refusal, whatever folders are named",
        {
            command: `${MOVE} || (ls docs/x; exit 3)`,
            text: "Exit code 3\nno plan is written\nspec",
        },
        REFUSED,
    ],
    [
        "a move back to implement is one that tcw makes by itself",
        { text: "implement", before: "review", after: "review" },
        to("implement"),
    ],
    [
        "of two moves, one from the stage of the other still counts",
        {
            command: `tcw work advance APP-2 && ${MOVE}`,
            text: "plan\nimplement",
        },
        to("implement"),
    ],
    // Where only exit code 3 counts.
    ["a list that cannot be read says nothing", { after: null }, null],
    ["nor one without an earlier stage", { before: null }, null],
    [
        "nor this folder's list of a move elsewhere",
        { command: `tcw -C /w/b work advance APP-1` },
        null,
    ],
    [
        "nor after going to another folder",
        { command: `cd /w/b && ${MOVE}`, after: "implement" },
        null,
    ],
    [
        "exit code 3 counts there too",
        {
            command: `tcw -C /w/b work advance APP-1`,
            text: EXIT_3,
            before: null,
            after: null,
        },
        REFUSED,
    ],
    [
        "and so does a stage printed there",
        { command: `tcw -C /w/b work advance APP-1`, text: "implement" },
        to("implement"),
    ],
    // Not judged at all.
    [
        "a dry run is no move",
        { command: `${MOVE} --dry-run`, text: EXIT_3 },
        null,
    ],
    [
        "nor is one in the background",
        { command: `${MOVE} &`, text: EXIT_3 },
        null,
    ],
    [
        "nor is a stage's text",
        { command: "tcw work stage prompt plan APP-1", text: EXIT_3 },
        null,
    ],
    [
        "a refused discard is not said",
        { command: "tcw work discard APP-1", text: EXIT_3 },
        null,
    ],
    [
        "a discard that worked is a move",
        { command: "tcw work discard APP-1 --reason x", text: "discarded" },
        to("discarded"),
    ],
]

describe("whether a move happened", () => {
    for (const [name, given, expected] of CASES)
        test(name, () => expect(outcome(given)).toEqual(expected))
})

test("what a command printed is its last 2,000 characters, without control characters", () => {
    expect(saidBy("Exit code 3\n\u001b[31mno plan\u0007\r\n")).toBe(
        "[31mno plan"
    )
    const long = `start${"x".repeat(3000)}reason`
    expect(saidBy(long)).toBe(long.slice(-2000))
    expect(saidBy("Exit code 3")).toBe("")
})
