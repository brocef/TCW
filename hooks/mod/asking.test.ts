import type { On } from "claude-code"
import type { Engine } from "claude-code/testing"
import { describe, expect, test } from "claude-code/testing"

import { ASK_TOOL, CLOSE_TOOL, SECTION } from "./guidance"
import { TERMINAL, json, machine } from "./testing"

const FULL_ASK = "mcp__tcw__ask_questions"
const FULL_CLOSE = "mcp__tcw__close_questions"

const texts = (...all: string[]) => all.map((text) => ({ text }))

/** A session in which agents ask and close questions. */
function session(on: On, root?: string) {
    const beneath = machine(on, () => json({ items: [] }), root)
    const start = async ($: Engine) => {
        await $.session.start(TERMINAL)
        await beneath.clock.settle()
    }
    const call = async (
        $: Engine,
        tool: string,
        input: Record<string, unknown>,
        agentId?: string
    ) => {
        const { result, isError } = (await $.tool.call({
            tool,
            ...input,
            ...(agentId === undefined ? {} : { agentId }),
        } as never)) as { result: string; isError?: boolean }
        return { result, isError }
    }
    const ask = ($: Engine, input: Record<string, unknown>, agentId?: string) =>
        call($, FULL_ASK, input, agentId)
    const close = ($: Engine, ...questions: Record<string, unknown>[]) =>
        call($, FULL_CLOSE, { questions })
    return { ...beneath, start, ask, close }
}

test("both tools are there from the start of a session", async ($, on) => {
    const { start, tools } = session(on)
    await start($)
    expect(tools).toEqual([
        { ...ASK_TOOL, isDeferred: false },
        { ...CLOSE_TOOL, isDeferred: false },
    ])
})

test("where a tool cannot be registered, the rest of the mod starts", async ($, on) => {
    const { start, registered, runs, broken } = session(on)
    broken.add("tools")
    await start($)
    expect(registered.map(({ name }) => name)).toContain("tcw-work-item")
    expect(runs).toHaveLength(1)
})

const OFF: Record<string, boolean>[] = [
    { questions: false },
    { interface: false },
]
for (const options of OFF)
    test(
        `no tool is there with ${JSON.stringify(options)}`,
        { options },
        async ($, on) => {
            const { start, tools } = session(on)
            await start($)
            expect(tools).toEqual([])
        }
    )

const ending = (reason: "clear" | "resume") => ({
    reason,
    sessionId: "s1",
    resume: { id: "s1" },
})

// Claude Code keeps the tools when a setting is turned off in a running session.
for (const options of OFF)
    describe(`turned off in a running session with ${JSON.stringify(options)}`, () => {
        test(
            "a call to either tool is told so, and to ask in the reply",
            { options },
            async ($, on) => {
                const { start, ask, close } = session(on)
                await start($)
                const answers = [
                    await ask($, { questions: texts("A?") }),
                    await close($, { number: "1.1", as: "answered" }),
                ]
                for (const { result, isError } of answers) {
                    expect(isError).toBe(true)
                    expect(result).toContain("turned the question list off")
                    expect(result).toContain("Ask in your reply")
                }
            }
        )

        test(
            "the tools go when the conversation is cleared, and not before",
            { options },
            async ($, on) => {
                const { start, tools, listed } = session(on)
                on("session.end", (_, e) => ({ sessionId: e.sessionId }))
                listed.push("Bash", FULL_ASK, FULL_CLOSE)
                await start($)
                await $.session.end(ending("resume"))
                expect(tools).toEqual([])
                await $.session.end(ending("clear"))
                // Each is registered again to be removed. No event tells of the removal.
                expect(tools.map(({ name }) => name)).toEqual([
                    "ask_questions",
                    "close_questions",
                ])
            }
        )

        test(
            "nothing is registered where the tools were never there",
            { options },
            async ($, on) => {
                const { start, tools, listed } = session(on)
                on("session.end", (_, e) => ({ sessionId: e.sessionId }))
                listed.push("Bash")
                await start($)
                await $.session.end(ending("clear"))
                expect(tools).toEqual([])
            }
        )
    })

describe("asking", () => {
    test("answers with the new numbers and every question that waits", async ($, on) => {
        const { start, ask } = session(on)
        await start($)
        await ask($, { title: "One", questions: texts("A?") })
        const { result, isError } = await ask($, {
            title: "Two",
            questions: [{ text: "B?", assumption: "Yes" }],
        })
        expect(isError).toBeFalsy()
        expect(result).toBe(
            "Listed as 2.1.\nOpen or assumed, as agents wrote them:\n> 1.1 (open): A?\n> 2.1 (assumed: Yes): B?"
        )
    })

    test("with no questions only reads the list, and makes no group", async ($, on) => {
        const { start, ask } = session(on)
        await start($)
        expect((await ask($, { title: "One", questions: [] })).result).toBe(
            "No question is open or assumed."
        )
        expect((await ask($, { questions: texts("A?") })).result).toContain(
            "Listed as 1.1."
        )
    })

    test("says what was cut", async ($, on) => {
        const { start, ask } = session(on)
        await start($)
        const { result } = await ask($, { questions: texts("q".repeat(400)) })
        expect(result).toContain("Too long, so cut: the text of 1.1 to 300")
    })

    test("in a group that is not there is an error", async ($, on) => {
        const { start, ask } = session(on)
        await start($)
        const { result, isError } = await ask($, {
            group: "4",
            questions: texts("A?"),
        })
        expect(isError).toBe(true)
        expect(result).toContain("There is no group 4.")
    })

    test("takes a group's number given as a number, or with a point after it", async ($, on) => {
        const { start, ask } = session(on)
        await start($)
        await ask($, { questions: texts("A?") })
        expect(
            (await ask($, { group: 1, questions: texts("B?") })).result
        ).toContain("Listed as 1.2.")
        expect(
            (await ask($, { group: "1.", questions: texts("C?") })).result
        ).toContain("Listed as 1.3.")
    })

    test("in a group given as a JSON number with a point is refused, as closing by one is", async ($, on) => {
        const { start, ask, close } = session(on)
        await start($)
        await ask($, { questions: texts("A?") })
        const before = (await ask($, {})).result
        for (const { result, isError } of [
            await ask($, { group: 1.1, questions: texts("B?") }),
            await ask($, { group: { number: "1" }, questions: texts("B?") }),
            await close($, { number: 1.1, as: "answered" }),
        ]) {
            expect(isError).toBe(true)
            expect(result).toContain('Give numbers as text, such as "1.3".')
        }
        expect((await ask($, {})).result).toBe(before)
        // A model that leaves a value empty means that there is none.
        for (const group of ["", null])
            expect(
                (await ask($, { group, questions: texts("C?") })).isError
            ).toBeFalsy()
    })

    test("with something that is no list of questions is an error, and lists nothing", async ($, on) => {
        const { start, ask } = session(on)
        await start($)
        for (const questions of ["A?", [3], [{ background: "x" }]]) {
            const { result, isError } = await ask($, { questions })
            expect(isError).toBe(true)
            expect(result).toContain("needs its text")
        }
        expect((await ask($, {})).result).toBe(
            "No question is open or assumed."
        )
    })

    test("by six agents' questions at the same time gives six numbers", async ($, on) => {
        const { start, ask } = session(on)
        await start($)
        await ask($, { title: "All", questions: texts("First?") })
        const answers = await Promise.all(
            ["a1", "a2", undefined].map((agentId) =>
                ask($, { group: "1", questions: texts("X?", "Y?") }, agentId)
            )
        )
        const numbers = answers.flatMap(
            ({ result }) =>
                /Listed as ([\d., ]+)\.\n/.exec(result)?.[1]?.split(", ") ?? []
        )
        expect(new Set(numbers).size).toBe(6)
    })
})

describe("who asked", () => {
    const AGENTS = [
        { id: "a1", name: "mate", description: "Check it" },
        { id: "a2", description: "Read files" },
    ]
    const asker = async (
        $: Engine,
        on: On,
        input: Record<string, unknown>,
        agentId?: string
    ) => {
        const { start, ask, agents } = session(on)
        agents.push(...AGENTS)
        await start($)
        return (await ask($, { ...input, questions: texts("A?") }, agentId))
            .result
    }

    test("is not said for the main agent", async ($, on) => {
        expect(await asker($, on, {})).toContain("1.1 (open): A?")
    })
    test("is the name of a subagent", async ($, on) => {
        expect(await asker($, on, {}, "a1")).toContain(
            "1.1 (open, asked by mate): A?"
        )
    })
    test("is what a subagent without a name was started with", async ($, on) => {
        expect(await asker($, on, {}, "a2")).toContain("asked by Read files")
    })
    test("is what the main agent says of a report", async ($, on) => {
        expect(await asker($, on, { asked_by: "checker" })).toContain(
            "asked by checker"
        )
    })
    test("is what a subagent says itself, before its own name", async ($, on) => {
        expect(await asker($, on, { asked_by: "checker" }, "a1")).toContain(
            "asked by checker"
        )
    })
    test("is a subagent, where Claude Code does not know which", async ($, on) => {
        expect(await asker($, on, {}, "gone")).toContain("asked by a subagent")
    })
})

describe("closing", () => {
    test("answers with the questions that are left", async ($, on) => {
        const { start, ask, close } = session(on)
        await start($)
        await ask($, { questions: texts("A?", "B?") })
        const { result, isError } = await close($, {
            number: "1.1",
            as: "answered",
        })
        expect(isError).toBeFalsy()
        expect(result).toBe(
            "Open or assumed, as agents wrote them:\n> 1.2 (open): B?"
        )
    })

    test("says what was cut", async ($, on) => {
        const { start, ask, close } = session(on)
        await start($)
        await ask($, { questions: texts("A?") })
        const { result, isError } = await close($, {
            number: "1.1",
            as: "assumed",
            assumption: "y".repeat(600),
        })
        expect(isError).toBeFalsy()
        expect(result).toContain(
            "Too long, so cut: the assumption of 1.1 to 500 characters."
        )
    })

    test("does what is right, and says why the rest was refused", async ($, on) => {
        const { start, ask, close } = session(on)
        await start($)
        await ask($, { questions: texts("A?", "B?") })
        const { result, isError } = await close(
            $,
            { number: "1.1.", as: "answered" },
            { number: "1.2", as: "assumed" },
            { as: "answered" }
        )
        expect(isError).toBe(true)
        expect(result).toBe(
            '1.2 is still open: say what you assume.\nEach closing needs a number. Give numbers as text, such as "1.3".\nOpen or assumed, as agents wrote them:\n> 1.2 (open): B?'
        )
    })
})

describe("the highest numbers", () => {
    test("are kept under the session's ID, and nothing else is", async ($, on) => {
        const { start, ask, store } = session(on)
        await start($)
        await ask($, { title: "Secret", questions: texts("Secret?") })
        expect([...store]).toEqual([["counts:s1", { "": 1, 1: 1 }]])
    })

    test("are not given again in a list that went back", async ($, on) => {
        const { start, ask, store, forget } = session(on)
        store.set("counts:s1", { "": 2, 1: 5, 2: 1 })
        await start($)
        forget()
        const { result } = await ask($, { questions: texts("A?") })
        expect(result).toContain("Listed as 3.1.")
    })

    test("belong to one conversation: another starts at 1.1, and the first goes on", async ($, on) => {
        const { start, ask, setId, forget } = session(on)
        await start($)
        await ask($, { questions: texts("A?") })
        setId("s2")
        forget()
        expect((await ask($, { questions: texts("B?") })).result).toContain(
            "Listed as 1.1."
        )
        setId("s1")
        forget()
        expect((await ask($, { questions: texts("C?") })).result).toContain(
            "Listed as 2.1."
        )
    })

    test("last until Claude Code exits when they cannot be saved", async ($, on) => {
        const { start, ask, forget, broken } = session(on)
        broken.add("store")
        await start($)
        expect((await ask($, { questions: texts("A?") })).result).toContain(
            "Listed as 1.1."
        )
        forget()
        expect((await ask($, { questions: texts("B?") })).result).toContain(
            "Listed as 2.1."
        )
    })

    test("are saved in order when two agents ask at once and saving is slow", async ($, on) => {
        let saves = 0
        let finish = () => {}
        const slow = new Promise<void>((resolve) => (finish = resolve))
        on("store.set", { key: /^counts:/ }, async (_, e, next) => {
            saves += 1
            if (saves === 2) await slow
            return next(e)
        })
        const { start, ask, store, clock } = session(on)
        await start($)
        await ask($, { questions: texts("A?") })
        const asking = ["B?", "C?"].map((text) =>
            ask($, { group: "1", questions: texts(text) })
        )
        await clock.settle()
        finish()
        await Promise.all(asking)
        expect(store.get("counts:s1")).toEqual({ "": 1, 1: 3 })
    })

    test("are not lowered by an agent whose question was listed first and answered last", async ($, on) => {
        let writes = 0
        let finish = () => {}
        const slow = new Promise<void>((resolve) => (finish = resolve))
        // A pattern, since the machine beneath has hooked the plain name already.
        on(
            "state.set",
            { plugin: "tcw", key: /^questions$/ },
            async (_, e, next) => {
                const written = await next(e)
                writes += 1
                if (writes === 2) await slow
                return written
            }
        )
        const { start, ask, store, forget, clock } = session(on)
        await start($)
        await ask($, { questions: texts("A?") })
        const first = ask($, { group: "1", questions: texts("B?") })
        await clock.settle()
        const second = await ask($, { group: "1", questions: texts("C?") })
        expect(second.result).toContain("Listed as 1.3.")
        finish()
        await first
        expect(store.get("counts:s1")).toEqual({ "": 1, 1: 3 })
        // Without the store too, no number is given again in a list that went back.
        store.clear()
        forget()
        await ask($, { questions: texts("D?") })
        expect(store.get("counts:s1")).toEqual({ "": 2, 1: 3, 2: 1 })
    })

    test("are not lowered by what another program left in the store", async ($, on) => {
        const { start, ask, store } = session(on)
        store.set("counts:s1", "nonsense")
        await start($)
        await ask($, { questions: texts("A?") })
        store.set("counts:s1", { "": 7, 1: "x" })
        expect((await ask($, { questions: texts("B?") })).result).toContain(
            "Listed as 8.1."
        )
        expect(store.get("counts:s1")).toEqual({ "": 8, 1: 1, 8: 1 })
    })
})

test("the list is kept with the conversation", async ($, on) => {
    const writes: (string | undefined)[] = []
    // A pattern, since the machine beneath has hooked the plain name already.
    on("state.set", { plugin: "tcw", key: /^questions$/ }, (_, e, next) => {
        writes.push(e.lasts)
        return next(e)
    })
    const { start, ask, close } = session(on)
    await start($)
    await ask($, { questions: texts("A?") })
    await close($, { number: "1.1", as: "answered" })
    expect(writes).toEqual(["transcript", "transcript"])
})

describe("the system prompt", () => {
    const compose = async (
        $: Engine,
        on: On,
        { traits = [] as string[], tools = ["Bash", FULL_ASK], root = "/w/app" }
    ) => {
        on("prompt.compose", () => ({
            sections: [{ id: "intro", text: "Hello.", scope: "shared" }],
        }))
        const { start } = session(on, root)
        await start($)
        const { sections } = await $.prompt.compose({
            model: "m",
            promptModel: "m",
            surfaces: ["terminal"],
            tools,
            outputStyle: null,
            traits,
        } as never)
        return sections
    }

    test("ends with the section", async ($, on) => {
        expect(await compose($, on, {})).toEqual([
            { id: "intro", text: "Hello.", scope: "shared" },
            { id: "tcw:questions", text: SECTION, scope: "session" },
        ])
    })
    test(
        "has none with the setting off, which leaves no tool either",
        { options: { questions: false } },
        async ($, on) => {
            expect(await compose($, on, {})).toHaveLength(1)
        }
    )
    test("has none for a teammate", async ($, on) => {
        expect(await compose($, on, { traits: ["teammate"] })).toHaveLength(1)
    })
    test("has none where the tool is not offered", async ($, on) => {
        expect(await compose($, on, { tools: ["Bash"] })).toHaveLength(1)
    })
    test("has none outside a TCW project", async ($, on) => {
        expect(await compose($, on, { root: "/elsewhere" })).toHaveLength(1)
    })
})
