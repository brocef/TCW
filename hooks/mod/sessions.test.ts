import type { EngineInterface } from "claude-code"
import { describe, expect, test } from "claude-code/testing"

import { listSessions, openSessions } from "./sessions"
import type { Reply } from "./testing"
import { json } from "./testing"

/** What `claude agents --json` prints for this session, with other fields as well. */
const OWN = { pid: 4, sessionId: "s1", kind: "interactive", status: "busy" }

type Answer = () => Reply | string | Promise<Reply | string>

/** A Claude Code in which `claude` gives these answers one after another. */
function answering(...replies: (Reply | string | Answer)[]) {
    const asked: [readonly string[], { timeoutMs?: number }][] = []
    const run = async (argv: readonly string[], init = {}) => {
        asked.push([argv, init])
        const next = replies.shift() ?? json([OWN])
        const reply = typeof next === "function" ? await next() : next
        if (typeof reply === "string") throw new Error(reply)
        return { exitCode: 0, stdout: "", stderr: "", ...reply }
    }
    const $ = { process: { run } } as unknown as EngineInterface
    return { $, asked, list: () => listSessions($, "s1") }
}

test("the list gives each session its ID and Claude Code's own words", async () => {
    const { asked, list } = answering(
        json([
            OWN,
            { sessionId: "s2", status: "waiting", waitingFor: "dialog open" },
            { sessionId: "s3", kind: "background", state: "blocked" },
            { sessionId: "s4", status: "dreaming", waitingFor: 7 },
        ])
    )
    expect(await list()).toEqual({
        isKnown: true,
        sessions: [
            { id: "s1", status: "busy", waitingFor: null, state: null },
            {
                id: "s2",
                status: "waiting",
                waitingFor: "dialog open",
                state: null,
            },
            { id: "s3", status: null, waitingFor: null, state: "blocked" },
            { id: "s4", status: "dreaming", waitingFor: null, state: null },
        ],
    })
    expect(asked).toEqual([
        [["claude", "agents", "--json"], { timeoutMs: 5000 }],
    ])
})

test("one ID listed twice stays twice", async () => {
    const { list } = answering(json([OWN, { ...OWN, status: "idle" }]))
    const listed = await list()
    expect(
        listed.isKnown && listed.sessions.map(({ status }) => status)
    ).toEqual(["busy", "idle"])
})

/** What can go wrong, what `claude` then does, and what the person is told. */
const FAILURES: [string, Reply | string, string][] = [
    [
        "claude is missing",
        'failed to start: ENOENT: Executable not found in $PATH: "claude"',
        "The claude command was not found on the PATH.",
    ],
    [
        "claude is slow",
        "aborted: still running after 5000ms",
        "claude did not answer within 5 seconds.",
    ],
    [
        "claude cannot start for another reason",
        "EACCES",
        "claude could not be started: ",
    ],
    [
        "claude reports a problem",
        { exitCode: 1, stderr: "Agent view is off (disableAgentView).\n" },
        "Agent view is off (disableAgentView).",
    ],
    [
        "claude reports a problem where it prints its answers",
        { exitCode: 1, stdout: "Not here.\n" },
        "Not here.",
    ],
    [
        "claude fails without a word",
        { exitCode: 3 },
        "claude failed, with exit code 3.",
    ],
    [
        "claude fails with a list all the same",
        { exitCode: 3, ...json([OWN]) },
        "claude failed, with exit code 3.",
    ],
    [
        "claude prints something else",
        { stdout: "hello" },
        "claude printed something other than a list of sessions.",
    ],
    [
        "claude prints other JSON",
        json({ sessions: [] }),
        "claude printed something other than a list of sessions.",
    ],
    [
        "the list holds something else",
        json([OWN, null]),
        "claude listed a session without an ID.",
    ],
    [
        "a session has no ID",
        json([OWN, { pid: 5 }]),
        "claude listed a session without an ID.",
    ],
    [
        "this session is missing",
        json([{ ...OWN, sessionId: "s2" }]),
        "claude's list does not hold this session.",
    ],
]

describe("a list that cannot be used gives its reason", () => {
    for (const [name, reply, sentence] of FAILURES)
        test(name, async () => {
            const { $, list } = answering(reply, reply)
            const listed = await list()
            expect(listed.isKnown ? "a list" : listed.problem).toStartWith(
                sentence
            )
            expect(await openSessions($, "s1")).toBe(null)
        })

    test("in at most 300 characters, none of them a control character", async () => {
        const { list } = answering({
            exitCode: 1,
            stderr: `\u001b[31m${"long ".repeat(200)}`,
        })
        const listed = await list()
        const problem = listed.isKnown ? "" : listed.problem
        expect(problem).toHaveLength(300)
        expect(problem).toStartWith("[31mlong long")
    })
})

describe("calls beside each other", () => {
    /** A `claude` that answers when it is told to, and what was asked of it so far. */
    const held = () => {
        const waiting: (() => void)[] = []
        const answer = async () => {
            await new Promise<void>((resolve) => waiting.push(resolve))
            return json([OWN])
        }
        const all = answering(answer, answer, answer, answer)
        const settle = async () => {
            for (let i = 0; i < 20; i += 1) await Promise.resolve()
        }
        const finish = async () => {
            waiting.shift()?.()
            await settle()
        }
        return { ...all, settle, finish, open: () => openSessions(all.$, "s1") }
    }

    test("the view's run beside no other, and start after they were asked for", async () => {
        const { list, open, asked, settle, finish } = held()
        const all = [list(), open(), list(), list()]
        for (const count of [1, 2, 3, 4]) {
            await settle()
            expect(asked).toHaveLength(count)
            await finish()
        }
        expect((await Promise.all(all))[1]).toEqual(new Set(["s1"]))
    })

    test("two of the question list's do not wait for each other", async () => {
        const { open, asked, settle, finish } = held()
        const both = [open(), open()]
        await settle()
        expect(asked).toHaveLength(2)
        await finish()
        await finish()
        await Promise.all(both)
    })
})

test("a call that fails does not hold up the next", async () => {
    const { list } = answering("EACCES")
    expect((await list()).isKnown).toBe(false)
    expect((await list()).isKnown).toBe(true)
})
