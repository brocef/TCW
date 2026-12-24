import type { EngineInterface } from "claude-code"
import { describe, expect, test } from "claude-code/testing"

import { readChoice, readProject } from "./tcw"
import type { Reply } from "./testing"
import { CHOICE, TERMINAL, json, machine } from "./testing"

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

describe("a choice that is read again", () => {
    /** A Claude Code in which `tcw` ends like this. */
    const ending = (exitCode: number, stdout: string, stderr = "") => {
        const runs: unknown[] = []
        const run = async (argv: string[], init: { cwd: string }) => {
            runs.push([argv, init.cwd])
            return { exitCode, stdout, stderr, isStdoutTruncated: false }
        }
        const root = async () => "/w/app"
        const $ = { process: { run }, session: { root } }
        return { $: $ as unknown as EngineInterface, runs }
    }
    const ARGS = ["-C", "../b", "work", "choice", "settle-audit", "APP-1"]

    test("comes from the same command, in its folder, with --json at the end", async () => {
        const { $, runs } = ending(0, JSON.stringify(CHOICE))
        const answer = await readChoice($, ARGS, "/w/app/sub")
        expect(runs).toEqual([[["tcw", ...ARGS, "--json"], "/w/app/sub"]])
        expect(answer).toEqual({
            isAnswered: true,
            value: {
                choice: "settle-audit",
                question: "What should be done about the audit's advice?",
                items: [
                    {
                        given: "APP-1",
                        id: "app.work/APP-1-orders",
                        note: "Discard: done in APP-3",
                    },
                    {
                        given: "APP-2",
                        id: "app.work/APP-2-sort-orders",
                        note: null,
                    },
                ],
                options: CHOICE.options,
            },
        })
    })
    test("has an own option only where tcw says so", async () => {
        const [first] = CHOICE.options
        const options = [
            { ...first, own: "yes" },
            { ...first, own: undefined },
        ]
        const { $ } = ending(0, JSON.stringify({ ...CHOICE, options }))
        const answer = await readChoice($, ARGS, "/w/app")
        expect(answer).toMatchObject({
            value: { options: [{ own: false }, { own: false }] },
        })
    })
    for (const missing of ["items", "options"] as const)
        test(`needs a newer tcw without ${missing}`, async () => {
            const { $ } = ending(
                0,
                JSON.stringify({ ...CHOICE, [missing]: undefined })
            )
            expect(await readChoice($, ARGS, "/w/app")).toMatchObject({
                isAnswered: false,
                exitCode: null,
                problem: expect.stringContaining(UPDATE),
            })
        })
    for (const exitCode of [2, 4])
        test(`fails with exit code ${exitCode}, as tcw did`, async () => {
            const { $ } = ending(exitCode, "", "no such item\n")
            expect(await readChoice($, ARGS, "/w/app")).toEqual({
                isAnswered: false,
                exitCode,
                problem: "no such item",
            })
        })
})
