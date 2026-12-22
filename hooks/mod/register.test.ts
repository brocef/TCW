import type { On } from "claude-code"
import { describe, expect, mock, test } from "claude-code/testing"

/** A machine holding these files, a session in `root`, and what the mod looked at. */
function machine(on: On, root: string, files: string[]) {
    const looked: string[] = []
    const clock = mock.clock(on)
    on("process.run", () => ({ deny: "there is no tcw here" }))
    on("session.root", () => ({ value: root }))
    on("fs.exists", (_, e) => {
        looked.push(e.path)
        return { value: files.includes(e.path) }
    })
    on("session.start", (_, e) => ({ cwd: e.cwd }))
    on("session.attach", (_, e) => ({ clientId: e.clientId }))
    return { looked, clock }
}

const TERMINAL = {
    cwd: "/w/app",
    surface: "terminal",
    isInteractive: true,
} as const
const HEADLESS = { cwd: "/w/app", surface: null, isInteractive: false } as const
const DESKTOP = { surface: "desktop", clientId: "desktop:default" } as const

describe("looking for a TCW project", () => {
    test("stops at the first folder that is one", async ($, on) => {
        const { looked, clock } = machine(on, "/w/app/src", [
            "/w/app/.tcw/tcw-config.yaml",
        ])
        await $.session.start(TERMINAL)
        await clock.settle()
        expect(looked).toEqual([
            "/w/app/src/.tcw/tcw-config.yaml",
            "/w/app/.tcw/tcw-config.yaml",
        ])
    })

    test("ends at the top of the disk", async ($, on) => {
        const { looked, clock } = machine(on, "/w", [])
        await $.session.start(TERMINAL)
        await clock.settle()
        expect(looked).toEqual([
            "/w/.tcw/tcw-config.yaml",
            "/.tcw/tcw-config.yaml",
        ])
    })

    test("ends at the top of a Windows disk", async ($, on) => {
        const { looked, clock } = machine(on, "C:\\w", [])
        await $.session.start(TERMINAL)
        await clock.settle()
        // The paths arrive made absolute for the machine the test runs on.
        expect(looked).toHaveLength(2)
        expect(looked[0]).toEndWith("C:\\w/.tcw/tcw-config.yaml")
        expect(looked[1]).toEndWith("C:/.tcw/tcw-config.yaml")
    })

    test(
        "does not happen with the interface setting off",
        { options: { interface: false } },
        async ($, on) => {
            const { looked, clock } = machine(on, "/w/app", [
                "/w/app/.tcw/tcw-config.yaml",
            ])
            await $.session.start(TERMINAL)
            await clock.settle()
            await $.session.attach(DESKTOP)
            await clock.settle()
            expect(looked).toEqual([])
        }
    )

    test("does not happen without a screen", async ($, on) => {
        const { looked, clock } = machine(on, "/w/app", [
            "/w/app/.tcw/tcw-config.yaml",
        ])
        await $.session.start(HEADLESS)
        await clock.settle()
        expect(looked).toEqual([])
    })

    test("happens when a screen joins a session that started without one", async ($, on) => {
        const { looked, clock } = machine(on, "/w/app", [
            "/w/app/.tcw/tcw-config.yaml",
        ])
        await $.session.start(HEADLESS)
        await $.session.attach(DESKTOP)
        await clock.settle()
        expect(looked).toEqual(["/w/app/.tcw/tcw-config.yaml"])
    })

    test("happens once, however many screens join", async ($, on) => {
        const { looked, clock } = machine(on, "/w/app", [
            "/w/app/.tcw/tcw-config.yaml",
        ])
        await $.session.start(TERMINAL)
        await $.session.attach(DESKTOP)
        await clock.settle()
        expect(looked).toHaveLength(1)
    })
})
