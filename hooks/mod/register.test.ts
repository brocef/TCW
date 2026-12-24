import type { On } from "claude-code"
import { describe, expect, mock, test } from "claude-code/testing"

import { asWritten } from "./testing"

/** A machine holding these files, a session in `root`, and what the mod looked at. */
function machine(on: On, root: string, files: string[], saysSystem = true) {
    const looked: string[] = []
    // The commands the mod registered, and the programs it started.
    const did: string[] = []
    const clock = mock.clock(on)
    on("process.run", (_, e) => {
        did.push(e.argv.join(" "))
        return { deny: "there is no tcw here" }
    })
    on("command.register", (_, e) => {
        did.push(`/${e.name}`)
        return { value: { command: e.name } }
    })
    on("tool.register", (_, e) => {
        did.push(e.name)
        return { value: { tool: `mcp__tcw__${e.name}` } }
    })
    mock.env(on, {})
    on("session.info", () =>
        saysSystem
            ? { value: { transcriptPath: "/t.jsonl" } }
            : { deny: "there is no such call" }
    )
    on("session.root", () => ({ value: root }))
    on("session.id", () => ({ value: "s1" }))
    mock.store(on)
    on("fs.exists", (_, e) => {
        looked.push(asWritten(e.path))
        return { value: files.includes(asWritten(e.path)) }
    })
    on("session.start", (_, e) => ({ cwd: e.cwd }))
    on("session.attach", (_, e) => ({ clientId: e.clientId }))
    return { looked, did, clock }
}

const TERMINAL = {
    cwd: "/w/app",
    surface: "terminal",
    isInteractive: true,
} as const
const HEADLESS = { cwd: "/w/app", surface: null, isInteractive: false } as const
const DESKTOP = { surface: "desktop", clientId: "desktop:default" } as const

const PROJECT = ["/w/app/.tcw/tcw-config.yaml"]
const STARTED = [
    "/tcw-work-item",
    "/tcw-browse",
    "/tcw-questions",
    "ask_questions",
    "close_questions",
    "/tcw-choices",
    "/tcw-progress",
    "tcw project config",
    "tcw work list --all --json",
]

describe("in a TCW project the mod starts", () => {
    test("having found the first folder that is one", async ($, on) => {
        const { looked, did, clock } = machine(on, "/w/app/src", PROJECT)
        await $.session.start(TERMINAL)
        await clock.settle()
        expect(looked).toEqual(["/w/app/src/.tcw/tcw-config.yaml", ...PROJECT])
        expect(did).toEqual(STARTED)
    })

    test("when a screen joins a session that started without one", async ($, on) => {
        const { did, clock } = machine(on, "/w/app", PROJECT)
        await $.session.start(HEADLESS)
        await $.session.attach(DESKTOP)
        await clock.settle()
        expect(did).toEqual(STARTED)
    })

    test("once, however many screens join", async ($, on) => {
        const { looked, did, clock } = machine(on, "/w/app", PROJECT)
        await $.session.start(TERMINAL)
        await $.session.attach(DESKTOP)
        await clock.settle()
        expect(looked).toHaveLength(1)
        expect(did).toEqual(STARTED)
    })
})

test("in a Claude Code that does not say which system it runs on, the mod starts all the same", async ($, on) => {
    on("session.info", { plugin: "tcw" } as never, () => ({
        deny: "no such call",
    }))
    const { did, clock } = machine(on, "/w/app", PROJECT, false)
    await $.session.start(TERMINAL)
    await clock.settle()
    expect(did).toEqual(STARTED)
})

test(
    "with the questions setting off, the mod starts without that part",
    { options: { questions: false } },
    async ($, on) => {
        const { did, clock } = machine(on, "/w/app", PROJECT)
        await $.session.start(TERMINAL)
        await clock.settle()
        expect(did).toEqual([
            "/tcw-work-item",
            "/tcw-browse",
            "/tcw-choices",
            "/tcw-progress",
            "tcw project config",
            "tcw work list --all --json",
        ])
    }
)

describe("the mod registers no command or tool and starts no program", () => {
    test("outside a TCW project, having looked up to the top of the disk", async ($, on) => {
        const { looked, did, clock } = machine(on, "/w", [])
        await $.session.start(TERMINAL)
        await clock.settle()
        expect(looked).toEqual([
            "/w/.tcw/tcw-config.yaml",
            "/.tcw/tcw-config.yaml",
        ])
        expect(did).toEqual([])
    })

    test("outside a TCW project on Windows", async ($, on) => {
        const { looked, did, clock } = machine(on, "C:\\w", [])
        await $.session.start(TERMINAL)
        await clock.settle()
        // The paths arrive made absolute for the machine the test runs on.
        expect(looked).toHaveLength(2)
        expect(looked[0]).toEndWith("/w/.tcw/tcw-config.yaml")
        expect(looked[1]).toEndWith("/.tcw/tcw-config.yaml")
        expect(looked[1]).not.toEndWith("/w/.tcw/tcw-config.yaml")
        expect(did).toEqual([])
    })

    test(
        "with the interface setting off",
        { options: { interface: false } },
        async ($, on) => {
            const { looked, did, clock } = machine(on, "/w/app", PROJECT)
            await $.session.start(TERMINAL)
            await $.session.attach(DESKTOP)
            await clock.settle()
            expect(looked).toEqual([])
            expect(did).toEqual([])
        }
    )

    test("without a screen, as under claude -p", async ($, on) => {
        const { looked, did, clock } = machine(on, "/w/app", PROJECT)
        await $.session.start(HEADLESS)
        await clock.settle()
        expect(looked).toEqual([])
        expect(did).toEqual([])
    })
})
