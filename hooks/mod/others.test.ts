import { describe, expect, test } from "claude-code/testing"

import { rowsOf } from "./others"
import type { Session } from "./sessions"
import type { Reply } from "./testing"
import { json } from "./testing"
import type { Printed } from "./testing-view"
import { entryOf, viewing } from "./testing-view"
import type { Entry } from "./types"

const HOUR = 3_600_000
const DAY = 24 * HOUR
const GONE = "ended without closing"

const open = (id: string, more: Partial<Session> = {}): Session => ({
    id,
    status: null,
    waitingFor: null,
    state: null,
    ...more,
})

describe("what a row says of a session", () => {
    const row = (...sessions: Session[]) =>
        rowsOf(new Map([["s2", entryOf() as Entry]]), sessions)[0]

    const TABLE: [string, Partial<Session>, string | null, string | null][] = [
        [
            "one that waits",
            { status: "waiting", waitingFor: "permission prompt" },
            "waiting",
            "permission prompt",
        ],
        [
            "one that waits for no reason",
            { status: "waiting" },
            "waiting",
            null,
        ],
        [
            "one in the background that asks",
            { status: "idle", state: "blocked" },
            "waiting",
            null,
        ],
        ["an idle one", { status: "idle", state: "working" }, "idle", null],
        ["a busy one", { status: "busy" }, "busy", null],
        [
            "one in the background whose process stopped",
            { state: "working" },
            null,
            null,
        ],
        ["a word the mod does not know", { status: "dreaming" }, null, null],
    ]
    for (const [name, words, state, waitingFor] of TABLE)
        test(name, () =>
            expect(row(open("s2", words))).toMatchObject({ state, waitingFor })
        )

    test("one that is not listed", () => {
        expect(row(open("s3"))).toMatchObject({ state: "gone" })
    })

    test("one open in two terminals, by the first of waiting, busy and idle", () => {
        const is = (...words: string[]) =>
            row(...words.map((status) => open("s2", { status })))?.state
        expect(is("idle", "busy")).toBe("busy")
        expect(is("busy", "idle")).toBe("busy")
        expect(is("busy", "waiting")).toBe("waiting")
        expect(is("dreaming", "idle")).toBe("idle")
    })
})

test("the rows are in the order of who needs the person, the last written first", () => {
    const entries = new Map<string, Entry>()
    const sessions: Session[] = []
    const add = (
        id: string,
        status: string | null,
        at: number,
        openQuestions?: number
    ) => {
        const { openQuestions: _, ...entry } = entryOf({ at }) as Entry
        entries.set(id, {
            ...entry,
            ...(openQuestions === undefined ? {} : { openQuestions }),
        })
        if (status !== null) sessions.push(open(id, { status }))
    }
    add("gone new", null, 99)
    add("gone old", null, 1)
    add("odd", "dreaming", 98)
    add("busy", "busy", 97, 5)
    add("idle old", "idle", 2, 0)
    add("idle new", "idle", 96)
    add("asks", "idle", 3, 1)
    add("waits old", "waiting", 4)
    add("waits new", "waiting", 5)
    const ids = rowsOf(entries, sessions).map(({ id }) => id)
    expect(ids).toEqual([
        "waits new",
        "waits old",
        "asks",
        "idle new",
        "idle old",
        "busy",
        "odd",
        "gone new",
        "gone old",
    ])
    expect(rowsOf(entries, null).map(({ state }) => state)).toEqual(
        Array(9).fill(null)
    )
    expect(rowsOf(entries, null)[0]?.id).toBe("gone new")
})

/** The rows on screen: each session's line and the one under it. */
const lines = (text: string) => text.split("\n").map((line) => line.trim())

describe("the other sessions in the view", () => {
    test("are those of this project, and all of them with a", async ($, on) => {
        const { start, type, text, press, put, areOpen } = viewing(on)
        await start($)
        put("s2", { isBlocked: true, openQuestions: 2 })
        put("s3", { folder: "/w/app-3", item: null, stage: null })
        put("s4", {
            project: "lib",
            folder: "/w/lib",
            item: "lib.work/2026-01-02-read-files",
            openQuestions: 1,
        })
        areOpen(
            {
                sessionId: "s2",
                status: "waiting",
                waitingFor: "permission prompt",
            },
            { sessionId: "s3", status: "busy" },
            { sessionId: "s4", status: "idle" },
            { sessionId: "s5", status: "idle" }
        )
        await type($)
        const shown = await text($)
        const time = new Date(entryOf().at).toLocaleTimeString([], {
            hour: "2-digit",
            minute: "2-digit",
        })
        for (const line of [
            "Other sessions of this project",
            "APP-1 spec, blocked · waiting: permission prompt · 2 open questions",
            `as of ${time} · /w/app-2`,
            "no work item · busy",
            `as of ${time} · /w/app-3`,
        ])
            expect(lines(shown), line).toContain(line)
        expect(shown).not.toContain("/w/lib")
        await press($, "show all projects")
        const all = await text($)
        expect(lines(all)).toContain("Other sessions of all projects")
        expect(lines(all)).toContain("read-files spec · idle · 1 open question")
        expect(all).toContain("/w/lib")
        await press($, "show this project only")
        expect(await text($)).not.toContain("/w/lib")
    })

    test("say the day too when their entry is not of today", async ($, on) => {
        const { start, type, text, put, clock } = viewing(on)
        await start($)
        const at = clock.now() - 3 * DAY
        put("s2", { at })
        put("s3", { at: clock.now() - 1000, folder: "/w/app-3" })
        await type($)
        const time = (one: number) =>
            new Date(one).toLocaleTimeString([], {
                hour: "2-digit",
                minute: "2-digit",
            })
        const day = new Date(at).toLocaleDateString([], {
            month: "short",
            day: "numeric",
        })
        const shown = lines(await text($))
        expect(shown).toContain(`as of ${day}, ${time(at)} · /w/app-2`)
        expect(shown).toContain(`as of ${time(clock.now() - 1000)} · /w/app-3`)
    })

    test("have no number of questions when that part is off in them", async ($, on) => {
        const { start, type, text, store, areOpen } = viewing(on)
        await start($)
        const { openQuestions: _, ...entry } = entryOf()
        store.set("session:s2", entry)
        areOpen({ sessionId: "s2", status: "idle" })
        await type($)
        expect(lines(await text($))).toContain("APP-1 spec · idle")
    })

    test("leave out this one, unknown shapes and other keys, which stay", async ($, on) => {
        const { start, type, text, store } = viewing(on)
        await start($)
        store.set("session:s7", { ...entryOf(), version: 2 })
        store.set("counts:s8", entryOf())
        await type($)
        const shown = await text($)
        expect(shown).toContain("\n  No other session is known.")
        expect(store.get("session:s7")).toEqual({ ...entryOf(), version: 2 })
        expect(store.get("counts:s8")).toEqual(entryOf())
    })

    test("open their item, when they have one", async ($, on) => {
        const { start, type, text, press, put, areOpen, shows } = viewing(on)
        await start($)
        put("s2")
        put("s3", { folder: "/w/app-3" })
        areOpen(
            { sessionId: "s2", status: "idle" },
            { sessionId: "s3", status: "busy" }
        )
        await type($)
        await press($, "APP-1 spec · idle")
        expect(shows()).toEqual(["app.work/APP-1-orders"])
        await press($, "back")
        expect(await text($)).toContain("/w/app-3")
    })

    test("cannot be chosen without an item", async ($, on) => {
        const { start, type, text, press, put, areOpen } = viewing(on)
        await start($)
        put("s2", { item: null, stage: null })
        areOpen({ sessionId: "s2", status: "idle" })
        await type($)
        expect(lines(await text($))).toContain("no work item · idle")
        await expect(press($, "no work item · idle")).rejects.toThrow(
            "no button"
        )
    })

    test("show a folder's end where the pane has no room for all of it", async ($, on) => {
        const { start, type, text, put } = viewing(on)
        await start($)
        put("s2", { folder: `/w/${"long/".repeat(40)}end` })
        await type($)
        const line = lines(await text($)).find((one) => one.endsWith("end"))
        expect(line).toMatch(/^as of .* · ….*long\/end$/)
        // Four spaces before it, and three columns that 2.1.357 keeps of the 80.
        expect(line).toHaveLength(80 - 4 - 3)
    })
})

describe("a session that is gone", () => {
    const key = "session:s2"

    test("is shown for 24 hours after a view first missed it, however old its entry is", async ($, on) => {
        const { start, type, text, put, store, panes, clock } = viewing(on)
        await start($)
        put("s2", { at: clock.now() - 3 * DAY })
        await type($)
        const goneAt = clock.now()
        expect(await text($)).toContain(GONE)
        expect(store.get(key)).toMatchObject({ goneAt })
        panes.length = 0
        await clock.advance(DAY - 60_000)
        await type($)
        expect(await text($)).toContain(GONE)
        expect(store.get(key)).toMatchObject({ goneAt })
        panes.length = 0
        await clock.advance(60_000)
        await type($)
        expect(await text($)).not.toContain(GONE)
        expect(store.has(key)).toBe(false)
    })

    test("is shown for 24 hours anew when it was resumed in between", async ($, on) => {
        const { start, type, text, put, areOpen, store, panes, clock } =
            viewing(on)
        await start($)
        put("s2", { at: clock.now() - 3 * DAY })
        await type($)
        // It is in the list again, and wrote nothing yet.
        panes.length = 0
        await clock.advance(20 * HOUR)
        areOpen({ sessionId: "s2", status: "idle" })
        await type($)
        expect(await text($)).toContain("idle")
        expect(store.get(key)).not.toHaveProperty("goneAt")
        areOpen()
        await clock.advance(10_000)
        expect(store.get(key)).toMatchObject({ goneAt: clock.now() })
        panes.length = 0
        await clock.advance(23 * HOUR)
        await type($)
        expect(await text($)).toContain(GONE)
    })

    test("is kept and shown at any age while it is in the list", async ($, on) => {
        const { start, type, text, put, areOpen, store, clock } = viewing(on)
        await start($)
        put("s2", { at: clock.now() - 300 * DAY })
        const before = store.get(key)
        areOpen({ sessionId: "s2", status: "idle" })
        await type($)
        expect(await text($)).toContain("idle")
        expect(store.get(key)).toEqual(before)
    })
})

describe("when Claude Code's list cannot be used", () => {
    const listed = (...sessions: Printed[]) => json(sessions)
    const FAILURES: [string, Reply | string, string][] = [
        ["claude is missing", "ENOENT", "was not found on the PATH"],
        ["claude is slow", "still running", "did not answer within 5 seconds"],
        [
            "claude fails",
            { exitCode: 1, stderr: "disableAgentView is on" },
            "disableAgentView is on",
        ],
        ["claude prints something else", { stdout: "x" }, "something other"],
        [
            "this session is missing",
            listed({ sessionId: "s2" }),
            "does not hold this session",
        ],
        [
            "a session has no ID",
            listed({ sessionId: "s1" }, {}),
            "a session without an ID",
        ],
    ]
    for (const [name, reply, reason] of FAILURES)
        test(`as when ${name}, the sessions have no state, and none is taken away`, async ($, on) => {
            const all = viewing(on)
            const { start, type, text, put, store, claude, clock } = all
            await start($)
            put("s2")
            put("s3", { goneAt: clock.now() - 2 * DAY })
            const before = [...store]
            claude.answer = () => reply
            await type($)
            const shown = await text($)
            expect(shown).toContain(
                "What these sessions are doing is not known: "
            )
            expect(shown).toContain(reason)
            expect(
                lines(shown).filter((line) => line === "APP-1 spec")
            ).toHaveLength(2)
            expect(shown).not.toContain(GONE)
            expect([...store]).toEqual(before)
        })
})

describe("between the reading of the entries and that of the list", () => {
    const key = "session:s2"
    /** What happens while `claude` runs, and what the view shows of it. */
    const during = async (all: ReturnType<typeof viewing>, act: () => void) => {
        const { claude } = all
        const { answer } = claude
        claude.answer = () => {
            act()
            claude.answer = answer
            return answer()
        }
    }

    test("one that starts is not said to be gone", async ($, on) => {
        const all = viewing(on)
        await all.start($)
        await during(all, () => {
            all.put("s2")
            all.areOpen({ sessionId: "s2", status: "idle" })
        })
        await all.type($)
        expect(await all.text($)).not.toContain(GONE)
        expect(all.store.get(key)).toEqual(entryOf())
    })

    test("one that closes has no row", async ($, on) => {
        const all = viewing(on)
        await all.start($)
        all.put("s2")
        await during(all, () => all.store.delete(key))
        await all.type($)
        expect(await all.text($)).toContain("No other session is known.")
        expect(all.store.has(key)).toBe(false)
    })

    test("one that was gone and is resumed is left as it wrote itself", async ($, on) => {
        const all = viewing(on)
        await all.start($)
        all.put("s2", { goneAt: all.clock.now() - 2 * DAY })
        // Too late for this list, and in the next one.
        await during(all, () => all.put("s2", { at: 7, stage: "qa" }))
        await all.type($)
        expect(all.store.get(key)).toEqual(entryOf({ at: 7, stage: "qa" }))
        const shown = await all.text($)
        expect(shown).not.toContain(GONE)
        expect(lines(shown)).toContain("APP-1 qa")
    })

    test("one listed again whose note goes is not brought back once it closed", async ($, on) => {
        const all = viewing(on)
        await all.start($)
        all.put("s2", { goneAt: all.clock.now() - HOUR })
        all.areOpen({ sessionId: "s2", status: "idle" })
        await during(all, () => all.store.delete(key))
        await all.type($)
        expect(all.store.has(key)).toBe(false)
        expect(await all.text($)).toContain("No other session is known.")
    })
})

describe("the view says", () => {
    test("that the store cannot be read, and is right again once it can", async ($, on) => {
        const { start, type, text, press, put, broken, clock } = viewing(on)
        await start($)
        put("s2")
        broken.add("store")
        await type($)
        // Each call is tried again after a short wait.
        await clock.advance(1000)
        expect(await text($)).toContain("could not be read or written: no disk")
        broken.delete("store")
        await press($, "read again")
        const shown = await text($)
        expect(shown).not.toContain("could not be read or written")
        expect(shown).toContain("/w/app-2")
    })

    test("that the store cannot be written, though it can be read", async ($, on) => {
        on("store.set", { key: /^session:/ }, () => ({ deny: "read-only" }))
        const { start, say, type, text, put, areOpen, clock } = viewing(on)
        await start($)
        put("s2")
        areOpen({ sessionId: "s2", status: "idle" })
        await say($)
        await clock.advance(1000)
        await type($)
        const shown = await text($)
        expect(shown).toContain("could not be read or written: read-only")
        expect(shown).toContain("/w/app-2")
    })

    test("whose sessions it lists while this project is not known", async ($, on) => {
        const { start, type, text, press, put, project } = viewing(on)
        project.answer = { exitCode: 1, stderr: "no such project\n" }
        await start($)
        put("s2", { project: "lib" })
        await type($)
        const shown = await text($)
        expect(shown).toContain("/w/app-2")
        expect(shown).toContain("Other sessions of all projects")
        // The key would change nothing.
        expect(shown).not.toContain("show ")
        project.answer = { stdout: "id: app\n" }
        await press($, "read again")
        expect(await text($)).toContain("Other sessions of this project")
        expect(await text($)).toContain("show all projects")
        expect(await text($)).not.toContain("/w/app-2")
    })

    test("why this session has no entry, and r tries again", async ($, on) => {
        const { start, type, text, press, project, store, configs, clock } =
            viewing(on)
        project.answer = { exitCode: 1, stderr: "no such project\n" }
        await start($)
        await type($)
        await clock.advance(60_000)
        expect(configs).toHaveLength(1)
        expect(await text($)).toContain(
            "Your other sessions cannot see this one: no such project"
        )
        project.answer = { stdout: "id: app\n" }
        await press($, "read again")
        expect(await text($)).not.toContain("cannot see this one")
        expect(store.has("session:s1")).toBe(true)
    })
})
