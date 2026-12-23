import type { On } from "claude-code"
import type { Engine } from "claude-code/testing"
import { describe, expect, test } from "claude-code/testing"

import type { Reply } from "./testing"
import { TERMINAL, json, machine, record } from "./testing"

const CHILD = "app.work/APP-1-orders/APP-5-export"
const ITEMS = [
    record("APP-1", "Orders", { stage: "plan" }),
    record("APP-2", "Sort orders", {
        "blocked-by": ["app.work/APP-3-number-orders", "lib.work/LIB-1-x"],
    }),
    record("APP-3", "Number orders", { stage: "completed" }),
    { ...record("APP-5", "Export", { stage: "review" }), "full-id": CHILD },
]

/** A session whose footer has one label of Claude Code's own. */
function session(on: On, items: object[] = ITEMS) {
    const all = {
        items,
        list: (): Reply | Promise<Reply> => json({ items: all.items }),
        /** The item itself, which the list agrees with unless a test says otherwise. */
        show: (name: string): Reply | Promise<Reply> => {
            const item = all.items.find(
                (one) => (one as { "full-id": string })["full-id"] === name
            )
            return item === undefined
                ? { exitCode: 1, stderr: "no such item" }
                : json({ item, comments: [], documents: [] })
        },
    }
    const beneath = machine(on, (args) =>
        args[1] === "show" ? all.show(args.at(-1) ?? "") : all.list()
    )
    beneath.project.answer = { stdout: "id: app\n" }
    const { clock } = beneath
    on("ui.render", { component: "SessionMode" }, ($, e) => {
        const { Text } = $.ui.resolve(e)
        return Text({ children: e.props.modes.join(" & ") })
    })
    const commands: string[] = []
    on("command.run", (_, e) => {
        commands.push(`${e.command} ${e.args}`)
        return {}
    })
    on("session.end", (_, e) => ({ sessionId: e.sessionId }))
    const start = async ($: Engine) => {
        await $.session.start(TERMINAL)
        await clock.settle()
    }
    /** Runs a shell command as Claude does, or as the subagent `agentId` does. */
    const run = async ($: Engine, command: string, more: object = {}) => {
        await $.tool.call({ tool: "Bash", command, ...more } as never)
        await clock.settle()
    }
    const skill = async ($: Engine, name: string, args: string, more = {}) => {
        const input = { tool: "Skill", skill: name, args, ...more }
        await $.tool.call(input as never)
        await clock.settle()
    }
    const type = async ($: Engine, command: string, args: string) => {
        await $.command.run({
            command,
            args,
            origin: { kind: "composer" },
            presentation: { isFullscreen: true, columns: 80 },
        } as never)
        await clock.settle()
    }
    /** What the footer shows, without Claude Code's own label. */
    const label = async ($: Engine) => {
        const ui = await $.ui.mount({
            plugin: "tcw",
            surface: "terminal",
            component: "SessionMode",
            requestId: "session-mode",
            props: { modes: ["focus"] },
        } as never)
        const text = (await ui.findAll({ type: "Text" }))[0]?.text ?? ""
        await ui.unmount()
        expect(text).toStartWith("focus")
        return text.replace(/^focus(?: & )?/, "")
    }
    return { ...beneath, all, commands, start, run, skill, type, label }
}

describe("the item in hand", () => {
    /** How a session comes to work on an item, and what the footer then shows. */
    const TAKEN: [string, string][] = [
        ["tcw work advance APP-1", "APP-1 plan, not moved"],
        ["tcw work discard APP-1 --reason x", "APP-1 plan"],
        ["tcw -C /w/other work stage prompt spec APP-1", "APP-1 plan"],
        ["tcw work stage prompt spec APP-1-orders", "APP-1 plan"],
        ["tcw work stage prompt spec app.work/APP-1-orders", "APP-1 plan"],
        [
            "tcw work stage prompt spec APP-1-orders/APP-5-export",
            "APP-5 review",
        ],
        [
            "tcw work advance APP-1; tcw work stage prompt spec APP-5",
            "APP-5 review",
        ],
    ]
    for (const [command, shown] of TAKEN)
        test(`is that of ${command}`, async ($, on) => {
            const { start, run, label } = session(on)
            await start($)
            expect(await label($)).toBe("")
            await run($, command)
            expect(await label($)).toBe(shown)
        })

    for (const name of ["tcw:stage-prompt", "tcw:stage-subagent"]) {
        test(`is that of the ${name} skill when Claude loads it`, async ($, on) => {
            const { start, skill, label } = session(on)
            await start($)
            await skill($, name, "spec APP-1 and some notes")
            expect(await label($)).toBe("APP-1 plan")
        })

        test(`is that of /${name}, which goes on unchanged`, async ($, on) => {
            const { start, type, label, commands } = session(on)
            await start($)
            await type($, name, "spec APP-1")
            expect(await label($)).toBe("APP-1 plan")
            expect(commands).toEqual([`${name} spec APP-1`])
        })
    }

    test("is that of PowerShell's commands too", async ($, on) => {
        const { start, label, clock } = session(on)
        await start($)
        const command = "& tcw.exe work stage prompt spec APP-1"
        await $.tool.call({ tool: "PowerShell", command } as never)
        await clock.settle()
        expect(await label($)).toBe("APP-1 plan")
    })

    test("is not changed by anything else", async ($, on) => {
        const { start, run, skill, type, label } = session(on)
        await start($)
        await run($, "tcw work stage prompt spec APP-1")
        for (const command of [
            "tcw work advance APP-5 --dry-run",
            'git commit -m "then run tcw work advance APP-5"',
            "tcw work advance APP-9",
            'tcw work advance "$item"',
            "tcw work advance app.work/APP-9-none",
            "tcw work show APP-5",
        ])
            await run($, command)
        await run($, "tcw work advance APP-5", { agentId: "a1" })
        await skill($, "tcw:stage-prompt", "spec APP-5", { agentId: "a1" })
        await skill($, "tcw:work", "spec APP-5")
        await skill($, "tcw:stage-prompt", "spec")
        await type($, "tcw:stage-prompt", "spec APP-9")
        expect(await label($)).toBe("APP-1 plan")
    })

    test("is found once the list has been read, when the command came first", async ($, on) => {
        const { start, run, label, all, clock, runs } = session(on)
        all.list = async () => {
            await clock.sleep(3000)
            return json({ items: ITEMS })
        }
        await start($)
        await run($, "tcw work stage prompt spec APP-1")
        expect(await label($)).toBe("")
        await clock.advance(3000)
        expect(await label($)).toBe("APP-1 plan")
        expect(runs).toHaveLength(1)
    })

    test("is one that the command itself brought into the list", async ($, on) => {
        const { start, run, label, all } = session(on)
        await start($)
        all.items = [...ITEMS, record("APP-7", "New")]
        await run($, "tcw work advance APP-7")
        expect(await label($)).toBe("APP-7 spec")
    })

    test("is that of the last command, though the one before is found later", async ($, on) => {
        const { start, run, label, all, clock } = session(on)
        await start($)
        all.list = async () => {
            await clock.sleep(3000)
            return json({ items: [...ITEMS, record("APP-7", "New")] })
        }
        await run($, "tcw work advance APP-7")
        await run($, "tcw work stage prompt spec APP-5")
        expect(await label($)).toBe("APP-5 review")
        await clock.advance(6000)
        expect(await label($)).toBe("APP-5 review")
    })

    test("goes with the conversation at /clear, and a lookup under way finds none in the next", async ($, on) => {
        const { start, run, label, forget, setId, all, clock } = session(on)
        await start($)
        await run($, "tcw work stage prompt spec APP-1")
        all.list = async () => {
            await clock.sleep(3000)
            return json({ items: [...ITEMS, record("APP-7", "New")] })
        }
        await run($, "tcw work advance APP-7")
        forget()
        setId("s2")
        expect(await label($)).toBe("")
        await clock.advance(3000)
        expect(await label($)).toBe("")
    })

    test("follows the list", async ($, on) => {
        const { start, run, label, all } = session(on)
        await start($)
        await run($, "tcw work stage prompt spec APP-1")
        all.items = [record("APP-1", "Orders", { stage: "qa" })]
        await run($, "tcw work edit APP-1 --title x")
        expect(await label($)).toBe("APP-1 qa")
    })

    test("is still known when the conversation is resumed and the list is not read yet", async ($, on) => {
        const { start, run, label, forget } = session(on, [
            record("APP-1", "Orders", {
                "blocked-by": ["app.work/APP-2-sort"],
            }),
            record("APP-2", "Sort"),
        ])
        await start($)
        await run($, "tcw work stage prompt spec APP-1")
        forget("items")
        expect(await label($)).toBe("APP-1 spec, blocked")
    })
})

describe("the label", () => {
    test("on the filesystem is the folder's name without its date, cut", async ($, on) => {
        const at = (folder: string) => ({
            "full-id": `app.work/${folder}`,
            title: "x",
            stage: "spec",
        })
        const { start, run, label } = session(on, [
            at("2026-10-01-refund-a-payment"),
            at("2026-10-01-refund-a-payment-in-parts-of-it"),
        ])
        await start($)
        await run($, "tcw work stage prompt x 2026-10-01-refund-a-payment")
        expect(await label($)).toBe("refund-a-payment spec")
        await run(
            $,
            "tcw work stage prompt x 2026-10-01-refund-a-payment-in-parts-of-it"
        )
        expect(await label($)).toBe("refund-a-payment-in-par… spec")
        expect("refund-a-payment-in-par…").toHaveLength(24)
    })

    test("says blocked while a blocker in the list is not finished", async ($, on) => {
        const { start, run, label, all } = session(on)
        await start($)
        // One of its blockers is completed, and the other is another project's.
        await run($, "tcw work stage prompt spec APP-2")
        expect(await label($)).toBe("APP-2 spec")
        for (const [stage, shown] of [
            ["qa", "APP-2 spec, blocked"],
            ["discarded", "APP-2 spec"],
        ]) {
            all.items = [
                ...ITEMS.filter(({ key }) => key !== "APP-3"),
                record("APP-3", "Number orders", { stage }),
            ]
            await run($, "tcw work edit APP-3 --title x")
            expect(await label($)).toBe(shown ?? "")
        }
    })

    for (const stage of ["completed", "discarded"])
        test(`is gone once the item is ${stage}`, async ($, on) => {
            const { start, run, label, all } = session(on)
            await start($)
            await run($, "tcw work stage prompt spec APP-1")
            all.items = [record("APP-1", "Orders", { stage })]
            await run($, "tcw work advance APP-1")
            expect(await label($)).toBe("")
        })

    test("of another project's item is its folder's name, without a stage", async ($, on) => {
        const { start, run, label } = session(on)
        await start($)
        await run(
            $,
            "tcw work stage prompt spec lib.work/2026-01-02-a/LIB-4-read-files"
        )
        expect(await label($)).toBe("LIB-4-read-files")
    })
})

describe("there is no label", () => {
    for (const setting of ["progress", "interface"])
        test(
            `with the ${setting} setting off`,
            { options: { [setting]: false } },
            async ($, on) => {
                const { start, run, skill, type, label, configs } = session(on)
                await start($)
                await run($, "tcw work advance APP-1")
                await skill($, "tcw:stage-prompt", "spec APP-1")
                await type($, "tcw:stage-prompt", "spec APP-1")
                expect(await label($)).toBe("")
                expect(configs).toEqual([])
            }
        )

    test("without a screen, as under claude -p", async ($, on) => {
        const { run, label } = session(on)
        await $.session.start({ ...TERMINAL, surface: null } as never)
        await run($, "tcw work advance APP-1")
        expect(await label($)).toBe("")
    })
})

describe("a move that did not happen", () => {
    const MOVE = "tcw work advance APP-1"
    const REFUSED = {
        result: "",
        text: "Exit code 3\nno plan",
        isError: true,
    } as const
    const printing = (text: string) => ({ result: {}, text })

    test("is said until the next move that works", async ($, on) => {
        const { start, run, label, tool, all } = session(on)
        await start($)
        tool.answer = () => REFUSED
        await run($, MOVE)
        expect(await label($)).toBe("APP-1 plan, not moved")
        tool.answer = () => printing("text of the stage")
        await run($, "tcw work stage prompt plan APP-1")
        expect(await label($)).toBe("APP-1 plan, not moved")
        tool.answer = () => printing("implement")
        all.items = [record("APP-1", "Orders", { stage: "implement" })]
        await run($, MOVE)
        expect(await label($)).toBe("APP-1 implement")
    })

    test("is said when a pipe hid the exit code, and when the person turned it down", async ($, on) => {
        const { start, run, label, tool, all } = session(on)
        await start($)
        for (const [text, stage, next] of [
            ["no plan is written", "plan", "implement"],
            ["The user doesn't want to", "implement", "review"],
        ] as const) {
            tool.answer = () => printing(text)
            await run($, `${MOVE} 2>&1 | tail -1`)
            expect(await label($)).toBe(`APP-1 ${stage}, not moved`)
            all.show = () =>
                json({
                    item: record("APP-1", "Orders", { stage: next }),
                    comments: [],
                    documents: [],
                })
            tool.answer = () => printing(next)
            await run($, MOVE)
            expect(await label($)).toBe(`APP-1 ${next}`)
        }
    })

    test("is not said any more when another item is in hand", async ($, on) => {
        const { start, run, label, tool } = session(on)
        await start($)
        tool.answer = () => REFUSED
        await run($, MOVE)
        await run($, "tcw work stage prompt spec APP-5")
        expect(await label($)).toBe("APP-5 review")
        await run($, "tcw work stage prompt spec APP-1")
        expect(await label($)).toBe("APP-1 plan")
    })

    test("is not said any more once the item is at another stage, as after a subagent's move", async ($, on) => {
        const { start, run, label, tool, all } = session(on)
        await start($)
        tool.answer = () => REFUSED
        await run($, MOVE)
        await run($, "tcw work edit APP-1 --title x", { agentId: "a1" })
        expect(await label($)).toBe("APP-1 plan, not moved")
        tool.answer = () => printing("implement")
        all.items = [record("APP-1", "Orders", { stage: "implement" })]
        await run($, MOVE, { agentId: "a1" })
        expect(await label($)).toBe("APP-1 implement")
    })

    test("is not judged in the background, by a subagent or as a dry run", async ($, on) => {
        const { start, run, label, tool } = session(on)
        await start($)
        await run($, "tcw work stage prompt spec APP-1")
        tool.answer = () => REFUSED
        await run($, MOVE, { run_in_background: true })
        await run($, `${MOVE} &`)
        await run($, `${MOVE} --dry-run`)
        await run($, MOVE, { agentId: "a1" })
        tool.answer = () => ({ result: { backgroundTaskId: "b1" }, text: "" })
        await run($, MOVE)
        expect(await label($)).toBe("APP-1 plan")
    })

    test("is judged by a call that was refused as well", async ($, on) => {
        const { start, run, label, tool } = session(on)
        await start($)
        tool.answer = () => ({ deny: "a rule forbids it" })
        await run($, MOVE)
        expect(await label($)).toBe("APP-1 plan, not moved")
    })

    test("a list that is late does not take back the stage printed", async ($, on) => {
        const { start, run, label, tool, all } = session(on)
        const at = (stage: string) => {
            all.items = [record("APP-1", "Orders", { stage })]
        }
        await start($)
        tool.answer = () => printing("implement")
        await run($, MOVE)
        expect(await label($)).toBe("APP-1 implement")
        // The next one is refused, and the list catches up with the first meanwhile.
        at("implement")
        tool.answer = () => printing("no round is written")
        await run($, `${MOVE} | tail -1`)
        expect(await label($)).toBe("APP-1 implement, not moved")
        // Two moves, of which the list knows neither, and then only the first.
        at("implement")
        tool.answer = () => printing("review")
        await run($, MOVE)
        tool.answer = () => printing("qa")
        await run($, MOVE)
        expect(await label($)).toBe("APP-1 qa")
        at("review")
        await run($, "tcw work edit APP-1 --title x")
        expect(await label($)).toBe("APP-1 qa")
        // Somebody else moved it on.
        at("completed")
        await run($, "tcw work edit APP-1 --title x")
        expect(await label($)).toBe("")
    })

    // Jira's list still gives the old stage, but the item itself is right.
    for (const [name, command, text, stage] of [
        ["sent back", `${MOVE} --to spec --reason x`, "spec", "spec"],
        [
            "tried again",
            `${MOVE} || ${MOVE} --force`,
            "no\nimplement",
            "implement",
        ],
        ["made without output", `${MOVE} > /dev/null`, "", "implement"],
    ] as const)
        test(`is not said of one ${name}, though the list is late`, async ($, on) => {
            const { start, run, label, tool, all, runs } = session(on)
            await start($)
            tool.answer = () => REFUSED
            await run($, MOVE)
            expect(await label($)).toBe("APP-1 plan, not moved")
            expect(runs.filter((args) => args[1] === "show")).toHaveLength(0)
            all.show = () =>
                json({
                    item: record("APP-1", "Orders", { stage }),
                    comments: [],
                    documents: [],
                })
            tool.answer = () => printing(text)
            await run($, command)
            expect(await label($)).toBe(`APP-1 ${stage}`)
            expect(
                runs.filter((args) => args[1] === "show").length
            ).toBeLessThanOrEqual(1)
            await run($, "tcw work edit APP-1 --title x")
            expect(await label($)).toBe(`APP-1 ${stage}`)
        })

    test("is not said of one that moved the item back in another folder", async ($, on) => {
        const { start, run, label, tool, clock } = session(on)
        await start($)
        tool.answer = () => REFUSED
        await run($, MOVE)
        tool.answer = () => printing("spec")
        await run($, `cd /w/b && ${MOVE} --to spec --reason x`)
        expect(await label($)).toBe("APP-1 spec")
        // This folder's list never learns of it.
        await clock.advance(3_600_000)
        await run($, "tcw work edit APP-1 --title x")
        expect(await label($)).toBe("APP-1 spec")
    })

    test("nor after a cd in an earlier command, whose folder the shell is still in", async ($, on) => {
        const { start, run, label, tool, clock, shell } = session(on)
        await start($)
        // A worktree is often below the project's own folder.
        shell.cwd = "/w/app/.worktrees/b"
        tool.answer = () => printing("implement")
        await run($, MOVE)
        expect(await label($)).toBe("APP-1 implement")
        await clock.advance(3_600_000)
        await run($, "tcw work edit APP-1 --title x")
        expect(await label($)).toBe("APP-1 implement")
        // Back here, this folder's list counts again after a minute.
        tool.answer = () => printing("implement\nreview")
        await run($, `${MOVE}; cd /w/app && ${MOVE}`)
        expect(await label($)).toBe("APP-1 review")
        await clock.advance(61_000)
        await run($, "tcw work edit APP-1 --title x")
        expect(await label($)).toBe("APP-1 plan")
    })

    test("a list is not taken for late once a minute has passed", async ($, on) => {
        const { start, run, label, tool, clock } = session(on)
        await start($)
        tool.answer = () => printing("implement")
        await run($, MOVE)
        await clock.advance(50_000)
        await run($, "tcw work edit APP-1 --title x")
        expect(await label($)).toBe("APP-1 implement")
        // Somebody else sent it back.
        await clock.advance(11_000)
        await run($, "tcw work edit APP-1 --title x")
        expect(await label($)).toBe("APP-1 plan")
    })

    // The list, or the item, comes three seconds after the move.
    for (const [name, text, next, shown] of [
        [
            "is not said of the item taken in hand meanwhile",
            "Exit code 3\nno plan",
            "tcw work stage prompt spec APP-5",
            "APP-5 review",
        ],
        [
            "is said though the stage's text was asked for meanwhile",
            "no plan is written",
            "tcw work stage prompt plan APP-1",
            "APP-1 plan, not moved",
        ],
        [
            "is said by exit code 3 though a move was started meanwhile",
            "Exit code 3\nno plan",
            `${MOVE} &`,
            "APP-1 plan, not moved",
        ],
    ] as const)
        test(name, async ($, on) => {
            const { start, run, label, tool, all, clock } = session(on)
            await start($)
            const { list, show } = all
            all.list = async () => {
                await clock.sleep(3000)
                return list()
            }
            all.show = async (item) => {
                await clock.sleep(3000)
                return show(item)
            }
            tool.answer = () => printing(text)
            await run($, MOVE)
            await run($, next)
            await clock.advance(12_000)
            expect(await label($)).toBe(shown)
        })

    test("is not said where the item itself cannot be read, unless by exit code 3", async ($, on) => {
        const { start, run, label, tool, all } = session(on)
        await start($)
        all.show = () => ({ exitCode: 5, stderr: "Jira cannot be reached" })
        tool.answer = () => printing("no plan is written")
        await run($, `${MOVE} | tail -1`)
        expect(await label($)).toBe("APP-1 plan")
    })

    test("is not said of a move, once a later one worked while the item was read", async ($, on) => {
        const { start, run, label, tool, all, clock } = session(on)
        await start($)
        const show = all.show
        all.show = async (name) => {
            await clock.sleep(3000)
            return show(name)
        }
        tool.answer = () => printing("no plan is written")
        await run($, `${MOVE} | tail -1`)
        tool.answer = () => printing("implement")
        await run($, MOVE)
        await clock.advance(6000)
        expect(await label($)).toBe("APP-1 implement")
    })

    test("one after which the list cannot be read is judged by exit code 3 alone", async ($, on) => {
        const { start, run, label, tool, all } = session(on)
        await start($)
        all.list = () => ({ exitCode: 5, stderr: "Jira cannot be reached" })
        tool.answer = () => printing("done")
        await run($, MOVE)
        expect(await label($)).toBe("APP-1 plan")
        tool.answer = () => REFUSED
        await run($, MOVE)
        expect(await label($)).toBe("APP-1 plan, not moved")
    })

    test("one of another project's item shows the stage it printed", async ($, on) => {
        const { start, run, label, tool } = session(on)
        await start($)
        tool.answer = () => printing("qa")
        await run($, "tcw work advance lib.work/LIB-4-read")
        expect(await label($)).toBe("LIB-4-read qa")
        tool.answer = () => printing("nothing")
        await run($, "tcw work advance lib.work/LIB-4-read")
        expect(await label($)).toBe("LIB-4-read qa")
    })

    test("an outcome that comes after /clear is not taken for the same item there", async ($, on) => {
        const { start, run, label, tool, all, clock, forget, setId } =
            session(on)
        await start($)
        const items = all.items
        all.list = async () => {
            await clock.sleep(3000)
            return json({ items })
        }
        tool.answer = () => REFUSED
        await run($, MOVE)
        forget()
        setId("s2")
        await run($, "tcw work stage prompt spec APP-1")
        await clock.advance(6000)
        expect(await label($)).toBe("APP-1 plan")
    })

    test("an outcome that comes after a later move is not taken", async ($, on) => {
        const { start, run, label, tool, all, clock } = session(on)
        await start($)
        const items = all.items
        let wait = 3000
        all.list = async () => {
            await clock.sleep(wait)
            wait = 0
            return json({ items })
        }
        tool.answer = () => printing("no plan")
        await run($, MOVE)
        tool.answer = () => printing("implement")
        await run($, MOVE)
        await clock.advance(6000)
        expect(await label($)).toBe("APP-1 implement")
    })
})
