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
    }
    const beneath = machine(on, (args) =>
        args[0] === "project" ? { stdout: "id: app\n" } : all.list()
    )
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
        ["tcw work advance APP-1", "APP-1 plan"],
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
        expect(runs.filter(([axis]) => axis === "work")).toHaveLength(1)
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
        await run($, "tcw work advance 2026-10-01-refund-a-payment")
        expect(await label($)).toBe("refund-a-payment spec")
        await run(
            $,
            "tcw work advance 2026-10-01-refund-a-payment-in-parts-of-it"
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
                const { start, run, skill, type, label, runs } = session(on)
                await start($)
                await run($, "tcw work advance APP-1")
                await skill($, "tcw:stage-prompt", "spec APP-1")
                await type($, "tcw:stage-prompt", "spec APP-1")
                expect(await label($)).toBe("")
                expect(runs).not.toContainEqual(["project", "config"])
            }
        )

    test("without a screen, as under claude -p", async ($, on) => {
        const { run, label } = session(on)
        await $.session.start({ ...TERMINAL, surface: null } as never)
        await run($, "tcw work advance APP-1")
        expect(await label($)).toBe("")
    })
})
