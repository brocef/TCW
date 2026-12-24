import type { On } from "claude-code"
import type { Engine } from "claude-code/testing"
import { describe, expect, test } from "claude-code/testing"

import { NOTHING_ASKED } from "./choices"
import { CHOICE, json } from "./testing"
import type { Reply } from "./testing"
import { viewing } from "./testing-view"
import type { AskedChoice, Choosing } from "./types"

const ASK = "tcw work choice settle-audit APP-1 APP-2"
const ARGS = ["work", "choice", "settle-audit", "APP-1", "APP-2"]

/** `CHOICE` as the mod keeps it, with these differences. */
const kept = (more: Partial<AskedChoice> = {}): AskedChoice => ({
    choice: CHOICE.choice,
    question: CHOICE.question,
    items: CHOICE.items.map(({ given, "full-id": id, note }) => ({
        given,
        id,
        note,
    })),
    options: CHOICE.options,
    ...more,
})
const EARLIER = kept({ choice: "pick-items" })

/** A session in which a choice was asked before; `ran` holds each second run of `tcw`. */
function noticing(on: On) {
    const beneath = viewing(on)
    const { runs, dirs, start, give } = beneath
    const ran = () =>
        runs
            .map((args, at) => ({ args, folder: dirs[at] }))
            .filter(({ args }) => args.includes("choice"))
    const begin = async ($: Engine, more: Partial<Choosing> = {}) => {
        await start($)
        give("choosing", { ...NOTHING_ASKED, next: EARLIER, ...more })
    }
    return { ...beneath, ran, begin }
}

describe("a choice that Claude asks", () => {
    const FORTY = Array.from(
        { length: 40 },
        (_, at) => `orders-${at}=It's ${at}`
    )
    const FORMS: [string, string, string[]][] = [
        ["plain", ASK, ARGS],
        [
            "with notes in quotes",
            `tcw work choice settle-audit 'APP-1=Discard: done' "APP-2=Tag: a bug"`,
            [...ARGS.slice(0, 3), "APP-1=Discard: done", "APP-2=Tag: a bug"],
        ],
        [
            "in another folder",
            `tcw -C ../b ${ASK.slice(4)}`,
            ["-C", "../b", ...ARGS],
        ],
        ["with its output cut", `${ASK} | tail -1`, ARGS],
        [
            "about 40 items over 40 lines",
            `tcw work choice settle-audit \\\n${FORTY.map((one) => `'${one.replace("'", "'\\''")}'`).join(" \\\n")}`,
            [...ARGS.slice(0, 3), ...FORTY],
        ],
    ]
    for (const [name, command, args] of FORMS)
        test(`is read again and kept: ${name}`, async ($, on) => {
            const { begin, run, ran, choiceNow } = noticing(on)
            await begin($)
            await run($, command)
            expect(ran()).toEqual([
                { args: [...args, "--json"], folder: "/w/app" },
            ])
            expect(choiceNow()).toEqual({ ...NOTHING_ASKED, next: kept() })
        })
    test("is read again in the folder that the shell was in before it", async ($, on) => {
        const { begin, run, ran, shell, tool } = noticing(on)
        await begin($)
        shell.cwd = "/w/app/sub"
        tool.answer = () => {
            shell.cwd = "/w/other"
            return { result: {} }
        }
        await run($, ASK)
        expect(ran()).toMatchObject([{ folder: "/w/app/sub" }])
    })
    test("waits until the person asks for it, with the rows on screen as they were", async ($, on) => {
        const { begin, run, choiceNow } = noticing(on)
        const before = {
            shown: EARLIER,
            next: null,
            answers: ["x", null],
            at: 1,
        }
        await begin($, before)
        await run($, ASK)
        expect(choiceNow()).toEqual({
            ...NOTHING_ASKED,
            ...before,
            next: kept(),
        })
    })
    test("is no newer one when it is the one on screen", async ($, on) => {
        const { begin, run, choiceNow } = noticing(on)
        const before = { shown: kept(), answers: ["keep", null], at: 1 }
        await begin($, { ...before, next: "unreadable" })
        await run($, ASK)
        expect(choiceNow()).toEqual({ ...NOTHING_ASKED, ...before })
    })
    test("is a newer one when a note has changed", async ($, on) => {
        const { begin, run, choiceNow } = noticing(on)
        const [one, two] = kept().items
        const items = [
            { ...one, note: "Tag: a bug" },
            two,
        ] as AskedChoice["items"]
        await begin($, { shown: kept({ items }), next: null })
        await run($, ASK)
        expect(choiceNow()?.next).toEqual(kept())
    })
})

describe("the last choice stays as it was", () => {
    const leaves = (
        name: string,
        act: (
            all: ReturnType<typeof noticing>,
            $: Engine
        ) => Promise<unknown> | unknown,
        runs: number
    ) =>
        test(name, async ($, on) => {
            const all = noticing(on)
            await all.begin($)
            await act(all, $)
            expect(all.ran().length).toBe(runs)
            expect(all.choiceNow()).toBe(undefined)
        })

    leaves(
        "when a subagent asks",
        ({ run }, $) => run($, ASK, { agentId: "a1" }),
        0
    )
    leaves(
        "when the command failed",
        ({ run, tool }, $) => {
            tool.answer = () => ({ result: {}, isError: true })
            return run($, ASK)
        },
        0
    )
    leaves(
        "when the command was not allowed",
        ({ run, tool }, $) => {
            tool.answer = () => ({ deny: "no" })
            return run($, ASK)
        },
        0
    )
    leaves(
        "when the words are only a text",
        ({ run }, $) => run($, `echo "${ASK}"`),
        0
    )
    leaves(
        "when it is about one item",
        ({ run }, $) => run($, 'tcw work choice run-stages "$ITEM"'),
        0
    )
    leaves(
        "when tcw says that it is wrong",
        ({ run, all }, $) => {
            all.choice = () => ({ exitCode: 4, stderr: "no such item" })
            return run($, ASK)
        },
        1
    )
    leaves(
        "when tcw prints one item",
        ({ run, all }, $) => {
            all.choice = () =>
                json({ ...CHOICE, items: CHOICE.items.slice(0, 1) })
            return run($, ASK)
        },
        1
    )
    leaves(
        "when it has no options",
        ({ run, all }, $) => {
            all.choice = () => json({ ...CHOICE, options: [] })
            return run($, ASK)
        },
        1
    )
    leaves(
        "when the conversation is another one before tcw answered",
        async ({ run, all, setId, clock }, $) => {
            all.choice = async () => {
                await clock.sleep(500)
                return json(CHOICE)
            }
            await run($, ASK)
            setId("s2")
            await clock.advance(1000)
        },
        1
    )
})

describe("a choice cannot be shown", () => {
    const FAILS: [string, string, Reply | string, number][] = [
        [
            "whose items are not certain",
            'tcw work choice pick-items "$@"',
            {},
            0,
        ],
        ["asked in another folder", `cd sub && ${ASK}`, {}, 0],
        ["when tcw is slow", ASK, "aborted: still running after 30000ms", 1],
        ["when tcw cannot be started", ASK, "ENOENT", 1],
        ["when tcw prints something else", ASK, { stdout: "x" }, 1],
        [
            "when it is too long",
            ASK,
            json({ ...CHOICE, question: "x".repeat(25_000) }),
            1,
        ],
    ]
    for (const [name, command, reply, runs] of FAILS)
        test(name, async ($, on) => {
            const { begin, run, ran, all, choiceNow } = noticing(on)
            await begin($)
            all.choice = () => reply
            await run($, command)
            expect(ran().length).toBe(runs)
            expect(choiceNow()).toEqual({
                ...NOTHING_ASKED,
                next: "unreadable",
            })
        })
})

test("of two choices the one asked last is kept, also when it is read first", async ($, on) => {
    const { begin, run, all, clock, choiceNow } = noticing(on)
    await begin($)
    const waits = [2000, 0]
    all.choice = async (args) => {
        await clock.sleep(waits.shift() ?? 0)
        return json({ ...CHOICE, question: args.join(" ") })
    }
    await run($, "tcw work choice settle-audit APP-1 APP-2")
    await run($, "tcw work choice pick-items APP-1 APP-2")
    await clock.advance(5000)
    expect(choiceNow()?.next).toMatchObject({
        question: "work choice pick-items APP-1 APP-2 --json",
    })
})

test(
    "a choice is noticed also with the view of the work turned off",
    {
        options: { progress: false },
    },
    async ($, on) => {
        const { begin, run, choiceNow } = noticing(on)
        await begin($)
        await run($, ASK)
        expect(choiceNow()?.next).toEqual(kept())
    }
)

for (const setting of ["choices", "interface"])
    test(
        `tcw is not run again with the setting ${setting} off`,
        {
            options: { [setting]: false },
        },
        async ($, on) => {
            const { start, run, ran, choiceNow } = noticing(on)
            await start($)
            await run($, ASK)
            expect(ran()).toEqual([])
            expect(choiceNow()).toBe(undefined)
        }
    )

test("tcw is not run again outside a TCW project", async ($, on) => {
    const { start, run, runs } = viewing(on, ["terminal"], "/elsewhere")
    await start($)
    await run($, ASK)
    expect(runs).toEqual([])
})
