import type { Engine } from "claude-code/testing"
import { describe, expect, test } from "claude-code/testing"

import { isEntry } from "./entries"
import { FULL_ITEM, LISTED, json, record } from "./testing"
import { viewing } from "./testing-view"

const STAGE = "tcw work stage prompt spec APP-2"
const KEY = "session:s1"

const ask = ($: Engine, ...texts: string[]) =>
    $.tool.call({
        tool: "mcp__tcw__ask_questions",
        title: "MARKTITLE",
        questions: texts.map((text) => ({ text })),
    } as never)
const close = ($: Engine, number: string, as = "answered") =>
    $.tool.call({
        tool: "mcp__tcw__close_questions",
        questions: [{ number, as, assumption: "x" }],
    } as never)
const end = ($: Engine, reason: string, sessionId = "s1") =>
    $.session.end({ reason, sessionId, resume: { id: sessionId } } as never)

/** The entry as it is after the start, before there is an item or a question. */
const FIRST = {
    project: "app",
    folder: "/w/app",
    item: null,
    stage: null,
    isBlocked: false,
    openQuestions: 0,
}

describe("the session's entry", () => {
    test("has exactly these fields, and nothing an item or a question says", async ($, on) => {
        const { start, run, type, store, all, clock } = viewing(on)
        const item = record("APP-2", "Sort orders", {
            title: "MARKTITLE",
            "blocked-by": ["app.work/APP-1-orders"],
        })
        all.list = () => json({ items: [LISTED.items[0], item] })
        all.show = () => json({ ...FULL_ITEM, item, request: "MARKREQUEST" })
        await start($)
        expect(store.get(KEY)).toEqual({ ...FIRST, at: clock.now() })
        await run($, STAGE)
        await type($)
        await ask($, "MARKQUESTION?", "Two?", "Three?")
        await close($, "1.2", "assumed")
        await close($, "1.3")
        await clock.settle()
        expect(store.get(KEY)).toEqual({
            project: "app",
            folder: "/w/app",
            item: "app.work/APP-2-sort-orders",
            stage: "spec",
            isBlocked: true,
            openQuestions: 1,
            at: clock.now(),
        })
        const entries = [...store].filter(([key]) => key.startsWith("session:"))
        expect(JSON.stringify(entries)).not.toMatch(/MARK/)
        expect(isEntry(store.get(KEY))).toBe(true)
    })

    test(
        "has no number of questions with the list turned off",
        { options: { questions: false } },
        async ($, on) => {
            const { start, store, clock } = viewing(on)
            await start($)
            const { openQuestions: _, ...rest } = FIRST
            expect(store.get(KEY)).toEqual({ ...rest, at: clock.now() })
        }
    )

    test("is written before each message, and at each change of what it holds", async ($, on) => {
        const { start, run, say, store, clock, all, tool } = viewing(on)
        await start($)
        const at = () => (store.get(KEY) as { at: number }).at
        const changesIt = async (act: () => Promise<unknown>) => {
            await clock.advance(1000)
            await act()
            await clock.settle()
            return at() === clock.now()
        }
        expect(await changesIt(() => say($))).toBe(true)
        expect(await changesIt(() => run($, STAGE))).toBe(true)
        expect(await changesIt(() => run($, STAGE))).toBe(false)
        // A move that was refused is in the footer, and not in the entry.
        tool.answer = () => ({ result: "", isError: true, text: "Exit code 3" })
        expect(await changesIt(() => run($, "tcw work advance APP-2"))).toBe(
            false
        )
        tool.answer = () => ({ result: {} })
        expect(await changesIt(() => ask($, "One?"))).toBe(true)
        expect(await changesIt(() => ask($))).toBe(false)
        expect(await changesIt(() => close($, "1.1"))).toBe(true)
        all.list = () =>
            json({
                items: LISTED.items.map((one) =>
                    one.key === "APP-3" ? { ...one, stage: "qa" } : one
                ),
            })
        const edit = () => run($, "tcw work edit APP-3 --title x")
        expect(await changesIt(edit)).toBe(true)
        expect(store.get(KEY)).toMatchObject({ isBlocked: true })
        expect(await changesIt(edit)).toBe(false)
        expect(await changesIt(() => say($, { isMeta: true }))).toBe(false)
        const byPlugin = { origin: { kind: "plugin", name: "x" } }
        expect(await changesIt(() => say($, byPlugin))).toBe(false)
        const before = at()
        await clock.advance(3_600_000)
        expect(at()).toBe(before)
    })

    test("has no item once that is finished", async ($, on) => {
        const { start, run, store, all } = viewing(on)
        await start($)
        await run($, STAGE)
        expect(store.get(KEY)).toMatchObject({ stage: "spec" })
        all.list = () =>
            json({ items: [{ ...FULL_ITEM.item, stage: "completed" }] })
        await run($, "tcw work advance APP-2")
        expect(store.get(KEY)).toMatchObject(FIRST)
    })
})

describe("the entry is removed", () => {
    for (const reason of ["clear", "resume", "prompt_input_exit", "other"])
        test(`at the end of a session by ${reason}, and no other key`, async ($, on) => {
            const { start, store } = viewing(on)
            store.set("session:s7", { some: "thing" })
            store.set("other", 1)
            await start($)
            await end($, reason)
            expect([...store.keys()]).toEqual(["session:s7", "other"])
        })

    test("also when a write is under way, and one that comes later is dropped", async ($, on) => {
        const { start, say, run, store, slowStore, clock } = viewing(on)
        await start($)
        slowStore.push(100, 100)
        await say($)
        await say($)
        const ended = end($, "clear")
        await clock.advance(1000)
        await ended
        expect(store.has(KEY)).toBe(false)
        await run($, STAGE)
        await clock.advance(1000)
        expect(store.has(KEY)).toBe(false)
    })

    test("at /clear, and the new conversation has one from its next message", async ($, on) => {
        const { start, say, store, setId, forget, clock } = viewing(on)
        await start($)
        await end($, "clear")
        setId("s2")
        forget()
        await clock.settle()
        expect([...store.keys()]).toEqual([])
        await say($)
        await clock.settle()
        expect([...store.keys()]).toEqual(["session:s2"])
        // Then `/resume` of the first conversation.
        await end($, "resume", "s2")
        setId("s1")
        forget()
        expect([...store.keys()]).toEqual([])
        await say($)
        await clock.settle()
        expect([...store.keys()]).toEqual([KEY])
    })

    test("and is back with the next message after /resume of the conversation that is open", async ($, on) => {
        const { start, say, store, clock } = viewing(on)
        await start($)
        await end($, "resume")
        expect(store.has(KEY)).toBe(false)
        await say($)
        await clock.settle()
        expect(store.has(KEY)).toBe(true)
    })
})

describe("when the store does not answer", () => {
    test("a call is tried three times", async ($, on) => {
        const { start, store, locks, say, clock } = viewing(on)
        locks.left = 2
        await start($)
        await clock.advance(100)
        expect(store.has(KEY)).toBe(true)
        store.clear()
        locks.left = 3
        await say($)
        await clock.advance(1000)
        expect(store.has(KEY)).toBe(false)
        // The next write tries again.
        await say($)
        await clock.settle()
        expect(store.has(KEY)).toBe(true)
        locks.left = 2
        const ended = end($, "clear")
        await clock.advance(100)
        await ended
        expect(store.has(KEY)).toBe(false)
    })

    test("a change that was not written is written with the next one, though that is not in it", async ($, on) => {
        const { start, run, store, locks, clock, tool } = viewing(on)
        await start($)
        locks.left = 3
        await run($, STAGE)
        await clock.advance(1000)
        expect(store.get(KEY)).toMatchObject({ item: null })
        // The entry does not say that a move was refused.
        tool.answer = () => ({ result: "", isError: true, text: "Exit code 3" })
        await run($, "tcw work advance APP-2")
        expect(store.get(KEY)).toMatchObject({ stage: "spec" })
    })

    test("a message and a tool call go on, without waiting", async ($, on) => {
        const { start, broken, say, run, clock } = viewing(on)
        broken.add("store")
        await start($)
        const before = clock.now()
        await say($)
        await run($, STAGE)
        await ask($, "One?")
        expect(clock.now()).toBe(before)
    })
})

describe("no entry is written", () => {
    test("while tcw does not say which project this is, which each message asks again", async ($, on) => {
        const { start, project, say, store, clock, configs } = viewing(on)
        project.answer = { exitCode: 1, stderr: "no" }
        await start($)
        await say($)
        await clock.settle()
        expect([...store.keys()]).toEqual([])
        expect(configs).toHaveLength(2)
        project.answer = { stdout: "id: app\n" }
        await say($)
        await say($)
        await clock.settle()
        expect(store.has(KEY)).toBe(true)
        expect(configs).toHaveLength(3)
    })

    for (const setting of ["progress", "interface"])
        test(
            `with the ${setting} setting off, and one from before goes`,
            { options: { [setting]: false } },
            async ($, on) => {
                const { start, say, run, store, clock, configs } = viewing(on)
                store.set(KEY, { ...FIRST, at: 1 })
                store.set("session:s2", { ...FIRST, at: 1 })
                await start($)
                await say($)
                await run($, STAGE)
                await clock.settle()
                expect([...store.keys()]).toEqual(["session:s2"])
                expect(configs).toEqual([])
            }
        )

    for (const setting of ["progress", "interface"])
        test(
            `and one from before goes when a screen joins later, with the ${setting} setting off`,
            { options: { [setting]: false } },
            async ($, on) => {
                const { store, clock } = viewing(on, ["desktop"])
                on("session.attach", (_, e) => ({ clientId: e.clientId }))
                store.set(KEY, { ...FIRST, at: 1 })
                const headless = { cwd: "/w/app", surface: null }
                await $.session.start({
                    ...headless,
                    isInteractive: false,
                } as never)
                expect(store.has(KEY)).toBe(true)
                await $.session.attach({
                    surface: "desktop",
                    clientId: "desktop:default",
                })
                await clock.settle()
                expect(store.has(KEY)).toBe(false)
            }
        )

    test("outside a TCW project", async ($, on) => {
        const { start, say, store, clock } = viewing(on, ["terminal"], "/else")
        await start($)
        await say($)
        await clock.settle()
        expect([...store.keys()]).toEqual([])
    })

    test("without a screen, as under claude -p", async ($, on) => {
        const { say, store, clock, configs } = viewing(on)
        const headless = { cwd: "/w/app", surface: null, isInteractive: false }
        await $.session.start(headless as never)
        await say($)
        await end($, "other")
        await clock.settle()
        expect([...store.keys()]).toEqual([])
        expect(configs).toEqual([])
    })
})

test("an entry of another shape is not one", () => {
    const entry = { ...FIRST, at: 1 }
    expect(isEntry(entry)).toBe(true)
    expect(isEntry({ ...entry, goneAt: 2 })).toBe(true)
    expect(isEntry({ ...entry, item: "a", stage: null })).toBe(true)
    const { openQuestions: _, ...without } = entry
    expect(isEntry(without)).toBe(true)
    for (const other of [
        null,
        "text",
        [],
        { ...entry, more: 1 },
        { ...entry, project: undefined },
        { ...entry, folder: 1 },
        { ...entry, item: 1 },
        { ...entry, stage: 1 },
        { ...entry, isBlocked: "no" },
        { ...entry, openQuestions: "1" },
        { ...entry, openQuestions: -1 },
        { ...entry, at: "now" },
        { ...entry, goneAt: "now" },
    ])
        expect(isEntry(other), JSON.stringify(other)).toBe(false)
    const { at: _at, ...untimed } = entry
    expect(isEntry(untimed)).toBe(false)
})
