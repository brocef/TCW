import type { EngineInterface } from "claude-code"
import { describe, expect, test } from "claude-code/testing"

import { readProject } from "./tcw"
import type { Reply } from "./testing"
import { TERMINAL, json, machine } from "./testing"

const UPDATE = "pipx install --force tcw-cli"

/** What can go wrong, what `tcw` then does, and what the person is told. */
const FAILURES: [string, Reply | string, string][] = [
    [
        "tcw is missing",
        'failed to start: ENOENT: Executable not found in $PATH: "tcw"',
        UPDATE,
    ],
    [
        "tcw is slow",
        "aborted: still running after 30000ms",
        "tcw did not answer within 30 seconds.",
    ],
    [
        "tcw cannot start for another reason",
        "EACCES",
        "tcw could not be started: ",
    ],
    [
        "tcw reports a problem",
        { exitCode: 5, stderr: "Jira cannot be reached\n" },
        "Jira cannot be reached",
    ],
    [
        "tcw fails without a word",
        { exitCode: 3 },
        "tcw failed, with exit code 3.",
    ],
    ["tcw prints something else", { stdout: "full-id: x" }, UPDATE],
    ["tcw prints other JSON", json([]), UPDATE],
    [
        "tcw prints too much",
        { stdout: "{", isTruncated: true },
        "tcw printed more than",
    ],
]

describe("a failure becomes a sentence", () => {
    for (const [name, reply, sentence] of FAILURES)
        test(name, async ($, on) => {
            const { clock, lists } = machine(on, () => reply)
            await $.session.start(TERMINAL)
            await clock.settle()
            expect(lists[0]?.problem).toContain(sentence)
        })
})

describe("the project", () => {
    /** A Claude Code in which `tcw project config` prints these texts, one after another. */
    const printing = (...texts: (string | null)[]) => {
        const runs: string[][] = []
        const run = async (argv: string[]) => {
            runs.push(argv)
            const stdout = texts.shift() ?? null
            if (stdout === null) throw new Error("EACCES")
            return { exitCode: 0, stdout, stderr: "", isStdoutTruncated: false }
        }
        const root = async () => "/w/app"
        const $ = { process: { run }, session: { root } }
        return { $: $ as unknown as EngineInterface, runs }
    }

    // One test, since what was read once is kept for the rest of this file.
    test("is asked for until tcw answers, and then never again", async () => {
        const { $, runs } = printing(
            null,
            [
                "work:",
                "  jira:",
                "    site: https://jira.example/",
                "  stages:",
                "    spec:",
                "      id: wrong",
                "id: 'app'",
                "parents: []",
            ].join("\n")
        )
        expect(await readProject($)).toMatchObject({ isAnswered: false })
        const [one, other] = await Promise.all([readProject($), readProject($)])
        const project = { id: "app", site: "https://jira.example" }
        expect(one).toEqual({ isAnswered: true, value: project })
        expect(other).toEqual(one)
        expect(await readProject($)).toEqual(one)
        expect(runs).toEqual(Array(2).fill(["tcw", "project", "config"]))
    })
})
