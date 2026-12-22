import type { On } from "claude-code"
import type { Engine } from "claude-code/testing"
import { describe, expect, test } from "claude-code/testing"

import type { Reply } from "./testing"
import { TERMINAL, json, machine, record } from "./testing"

const NUMBERS = Array.from({ length: 30 }, (_, n) => n + 1)
const LIST = json({
    items: NUMBERS.map((n) =>
        record(`APP-${n}`, `Item ${n}`, {
            stage: n === 20 ? "completed" : "spec",
        })
    ),
})

type Row = {
    door?: "prompt" | "response" | "tool-result" | "command" | "note"
    origin?: Record<string, unknown>
    agentId?: string
    isMeta?: true
}

/** A session that hears a conversation, and draws the picker. */
function session(
    on: On,
    list: () => Reply | Promise<Reply> = () => LIST,
    root?: string
) {
    const beneath = machine(on, list, root)
    let rows = 0
    on("ui.open", () => ({ value: { isPlaced: true } }))
    on("session.surfaces", () => ({ value: ["terminal"] }))
    const start = async ($: Engine) => {
        await $.session.start(TERMINAL)
        await beneath.clock.settle()
    }
    const say = async (
        $: Engine,
        text: string,
        { door = "response", origin, agentId, isMeta }: Row = {}
    ) => {
        const role = door === "response" ? "assistant" : "user"
        await $.session.append({
            door,
            origin:
                origin ??
                (door === "response"
                    ? { kind: "model", model: "m" }
                    : { kind: "composer" }),
            uuid: `row-${(rows += 1)}`,
            message: {
                type: role,
                role,
                content: [{ type: "text", text }],
                ...(isMeta ? { isMeta } : {}),
            },
            ...(agentId === undefined ? {} : { agentId }),
        } as never)
        await beneath.clock.settle()
    }
    const pick = async ($: Engine) => {
        await $.command.run({
            command: "tcw-work-item",
            args: "",
            origin: { kind: "composer" },
            presentation: { isFullscreen: true, columns: 80 },
        })
        const ui = await $.ui.mount({
            plugin: "tcw",
            surface: "terminal",
            component: "Pane",
            requestId: "tcw",
            props: {
                title: "TCW",
                isFocused: true,
                bodyColumns: 80,
                placement: "full",
                scroll: { offset: 0, bodyRows: 22 },
                view: {},
            },
        })
        const select = await ui.find({ type: "Select" })
        const options = (select?.props.options ?? []) as {
            value: string
            label: string
        }[]
        const words = (await ui.findAll({ type: "Text" }))
            .map((one) => one.text)
            .join("\n")
        return {
            ui,
            options,
            words,
            keys: options.map(({ label }) => label.split(" ")[0]),
        }
    }
    return { ...beneath, start, say, pick }
}

const named = (from: number, to: number) =>
    NUMBERS.filter((n) => n >= from && n <= to).map((n) => `APP-${n}`)

describe("the picker", () => {
    test("lists the 20 items mentioned last, finished ones and code included", async ($, on) => {
        const { start, say, pick } = session(on)
        await start($)
        await say($, `Look at ${named(1, 10).join(", ")}.`, { door: "prompt" })
        await say($, named(11, 24).join(" "))
        await say($, "and `APP-25`, not UTF-8")
        const { keys, options } = await pick($)
        expect(keys).toEqual(named(6, 25).reverse())
        expect(options[5]?.label).toBe("APP-20  Item 20 (completed)")
    })

    test("moves an item mentioned again to the top", async ($, on) => {
        const { start, say, pick } = session(on)
        await start($)
        await say($, "APP-1 APP-2 APP-3")
        await say($, "app.work/APP-1-item-1 again")
        expect((await pick($)).keys).toEqual(["APP-1", "APP-3", "APP-2"])
    })

    test("opens what is picked, and back returns to it", async ($, on) => {
        const { start, say, pick, runs } = session(on)
        await start($)
        await say($, "APP-1 APP-2")
        const { ui, options } = await pick($)
        await ui.select({ key: "pick", value: options[1]?.value ?? "" })
        expect(runs.at(-2)).toEqual([
            "work",
            "show",
            "--json",
            "--",
            "app.work/APP-1-item-1",
        ])
        await ui.press({ key: "back" })
        expect(await ui.find({ type: "Select" })).toBeDefined()
    })

    test("counts only what the person typed and Claude replied", async ($, on) => {
        const { start, say, pick } = session(on)
        await start($)
        await say($, "APP-1", {
            door: "tool-result",
            origin: { kind: "tool", tool: "Bash" },
        })
        await say($, "APP-2", { door: "prompt", isMeta: true })
        await say($, "APP-3", { agentId: "a1" })
        await say($, "APP-4", {
            door: "prompt",
            origin: { kind: "task-notification" },
        })
        await say(
            $,
            "<command-name>/APP-5</command-name>\n<command-args>on APP-6</command-args>",
            { door: "command" }
        )
        expect((await pick($)).keys).toEqual(["APP-6"])
    })

    test("says how to open an item when none was mentioned", async ($, on) => {
        const { start, pick } = session(on)
        await start($)
        const { options, words } = await pick($)
        expect(options).toEqual([])
        expect(words).toContain("type /tcw-work-item and its ID")
    })

    test("counts what was said before the list had been read", async ($, on) => {
        let finish = () => {}
        const read = new Promise<Reply>(
            (resolve) => (finish = () => resolve(LIST))
        )
        const { start, say, pick, clock } = session(on, () => read)
        await start($)
        await say($, "APP-7")
        const early = await pick($)
        expect(early.words).toContain("Reading the project's items")
        await early.ui.unmount()
        finish()
        await clock.settle()
        expect((await pick($)).keys).toEqual(["APP-7"])
    })

    test("says why the items could not be read", async ($, on) => {
        const { start, pick } = session(on, () => ({
            exitCode: 5,
            stderr: "Jira cannot be reached",
        }))
        await start($)
        expect((await pick($)).words).toContain("Jira cannot be reached")
    })

    test("r reads the items again", async ($, on) => {
        const { start, pick, runs } = session(on)
        await start($)
        const { ui } = await pick($)
        await ui.press({ key: "read again" })
        expect(runs).toEqual(Array(2).fill(["work", "list", "--all", "--json"]))
    })

    test("keeps the list with the conversation, and takes one a session was resumed with", async ($, on) => {
        // Stands in for the value Claude Code brings back when it resumes.
        const kept = {
            shape: "mentioned-1",
            value: ["app.work/APP-8-item-8", "app.work/GONE-1-x"],
        }
        const writes: { value: unknown; lasts?: string }[] = []
        on("state.get", { plugin: "tcw", key: "mentioned" }, () => ({
            value: {
                value: (writes.at(-1)?.value ?? kept) as typeof kept,
                version: 1 + writes.length,
            },
        }))
        on("state.set", { plugin: "tcw", key: "mentioned" }, (_, e) => {
            writes.push({ value: e.value, lasts: e.lasts })
            return { value: { isSet: true, version: 1 + writes.length } }
        })
        const { start, say, pick } = session(on)
        await start($)
        await say($, "APP-9")
        expect((await pick($)).keys).toEqual(["APP-9", "APP-8"])
        expect(writes).toHaveLength(1)
        expect(writes[0]?.lasts).toBe("transcript")
    })
})

describe("after /clear, which leaves the mod without its list", () => {
    /** Empties the list, as Claude Code does for a new conversation. */
    const emptied = (on: On) => {
        const LIST_KEPT = { plugin: "tcw", key: "items" } as const
        let isEmpty = false
        on("state.get", LIST_KEPT, async (_, e, next) => {
            const read = await next(e)
            return isEmpty && read.deny === undefined
                ? { value: { ...read.value, value: undefined } }
                : read
        })
        on("state.set", LIST_KEPT, (_, e, next) => {
            isEmpty = false
            return next(e)
        })
        return () => (isEmpty = true)
    }

    test("the next message has it read again, once", async ($, on) => {
        const { start, say, runs } = session(on)
        const empty = emptied(on)
        await start($)
        await say($, "Hello")
        expect(runs).toHaveLength(1)
        empty()
        await say($, "Hello again", { door: "prompt" })
        await say($, "APP-1 is next.")
        expect(runs).toHaveLength(2)
    })

    test("the command has it read again", async ($, on) => {
        const { start, pick, runs, clock } = session(on)
        const empty = emptied(on)
        await start($)
        empty()
        await pick($)
        await clock.settle()
        expect(runs).toHaveLength(2)
    })

    test("a list that could not be read is not asked for at each message", async ($, on) => {
        const { start, say, runs } = session(on, () => ({
            exitCode: 5,
            stderr: "Jira cannot be reached",
        }))
        await start($)
        await say($, "One")
        await say($, "Two")
        expect(runs).toHaveLength(1)
    })
})

test("a message during a read of the list does not ask for another", async ($, on) => {
    let finish = () => {}
    const slow = new Promise<void>((resolve) => (finish = resolve))
    const { start, say, runs, clock } = session(on, async () => {
        await slow
        return LIST
    })
    await start($)
    await say($, "APP-1 comes first.")
    finish()
    await clock.settle()
    expect(runs).toHaveLength(1)
})

test("a message outside a TCW project starts nothing", async ($, on) => {
    const { start, say, runs } = session(on, () => LIST, "/elsewhere")
    await start($)
    await say($, "APP-1 comes first.")
    expect(runs).toEqual([])
})

test("what was said before /clear is not listed after it", async ($, on) => {
    let finish = () => {}
    const slow = new Promise<void>((resolve) => (finish = resolve))
    const { start, say, pick, clock } = session(on, async () => {
        await slow
        return LIST
    })
    on("session.end", (_, e) => ({ sessionId: e.sessionId }))
    await start($)
    await say($, "APP-1 comes first.")
    await $.session.end({
        reason: "clear",
        sessionId: "s",
        resume: "s",
    } as never)
    await say($, "APP-2 comes next.")
    finish()
    await clock.settle()
    expect((await pick($)).keys).toEqual(["APP-2"])
})
