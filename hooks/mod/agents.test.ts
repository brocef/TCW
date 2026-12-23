import { describe, expect, test } from "claude-code/testing"

import { viewing } from "./testing-view"

const NONE = "\n  No subagent is at work."
const STAGE = "tcw work stage prompt"

describe("the subagents in the view", () => {
    test("are listed with how each is and how long ago it started", async ($, on) => {
        const { start, type, text, spawn, clock } = viewing(on)
        await start($)
        await spawn($, "a1", "Look around")
        await clock.advance(200_000)
        const second = await spawn($, "a2", "Write tests")
        second.status = "waiting"
        await clock.advance(7_000)
        await type($)
        const words = await text($)
        expect(words).toContain("Look around · running · started 3 min ago")
        expect(words).toContain("Write tests · waiting · started 7 s ago")
        expect(words).not.toContain(NONE)
    })

    test("have the item and stage of their own last command, and no other's", async ($, on) => {
        const { start, type, text, run, spawn } = viewing(on)
        await start($)
        await spawn($, "a1", "One")
        await spawn($, "a2", "Two")
        await run($, `${STAGE} plan APP-1`, { agentId: "a1" })
        await run($, `${STAGE} spec APP-2`, { agentId: "a1" })
        await run($, `${STAGE} spec "$item"`, { agentId: "a1" })
        await run($, "tcw work show APP-4", { agentId: "a1" })
        await run($, `${STAGE} qa APP-1`)
        await type($)
        const words = await text($)
        expect(words).toMatch(
            /One · running · started \d+ s ago · APP-2 spec$/m
        )
        expect(words).toMatch(/Two · running · started \d+ s ago$/m)
    })

    test("have no stage of an item they moved, if the last stage was another item's", async ($, on) => {
        const { start, type, text, run, spawn } = viewing(on)
        await start($)
        await spawn($, "a1", "One")
        await spawn($, "a2", "Two")
        await run($, `${STAGE} spec APP-2`, { agentId: "a1" })
        await run($, "tcw work advance APP-4", { agentId: "a1" })
        await run($, `${STAGE} spec APP-2`, { agentId: "a2" })
        // The same item by another of its names.
        await run($, "tcw work advance APP-2-sort-orders", { agentId: "a2" })
        await type($)
        const words = await text($)
        expect(words).toMatch(/One · .* ago · APP-4$/m)
        expect(words).toMatch(/Two · .* ago · APP-2 spec$/m)
    })

    test("have no shell variable for an item, also before the list was read", async ($, on) => {
        const { start, type, text, run, spawn, all } = viewing(on)
        all.list = () => ({ exitCode: 5, stderr: "Jira cannot be reached" })
        await start($)
        await spawn($, "a1", "One")
        await run($, `${STAGE} spec APP-2`, { agentId: "a1" })
        await run($, `${STAGE} qa "$item"`, { agentId: "a1" })
        await run($, `${STAGE} qa "$(head -1 items)"`, { agentId: "a1" })
        await type($)
        expect(await text($)).toMatch(/One · .* ago · APP-2 spec$/m)
    })

    test("have the item of the stage-prompt skill they loaded", async ($, on) => {
        const { start, type, text, spawn } = viewing(on)
        await start($)
        await spawn($, "a1", "One")
        await $.tool.call({
            tool: "Skill",
            skill: "tcw:stage-prompt",
            args: "review APP-4",
            agentId: "a1",
        } as never)
        await type($)
        expect(await text($)).toContain("· APP-4 review")
    })

    for (const [status, shown] of [
        ["pending", "running"],
        ["idle", "idle"],
        ["completed", null],
        ["failed", null],
        ["killed", null],
    ] as const)
        test(`one that is ${status} is ${shown ?? "not listed"}`, async ($, on) => {
            const { start, type, text, spawn } = viewing(on)
            await start($)
            ;(await spawn($, "a1", "One")).status = status
            await type($)
            const words = await text($)
            if (shown === null) expect(words).toContain(NONE)
            else expect(words).toContain(`One · ${shown} · started`)
        })

    test("whose start was not seen are listed without it", async ($, on) => {
        const { start, type, text, agents } = viewing(on)
        await start($)
        agents.push({ id: "a9", description: "Old one", status: "running" })
        agents.push({ id: "a8", name: "checker", description: "x" })
        await type($)
        const lines = (await text($)).split("\n").map((line) => line.trim())
        expect(lines).toContain("Old one · running")
        expect(lines).toContain("checker · running")
    })
})

describe("a subagent of the stage-subagent skill", () => {
    const skill = (args: string) =>
        ({ tool: "Skill", skill: "tcw:stage-subagent", args }) as never

    test("has the item, stage and start of the one call that runs", async ($, on) => {
        const { start, type, text, agents, clock, tool } = viewing(on)
        await start($)
        const ends: (() => void)[] = []
        tool.answer = async (e) => {
            if ((e as { args?: string }).args !== "plan APP-1")
                await new Promise<void>((resolve) => ends.push(resolve))
            return { result: {} }
        }
        const call = $.tool.call(skill("review APP-4 look well"))
        const agent = {
            id: "a1",
            description: "/tcw:stage-subagent",
            status: "running",
        }
        agents.push(agent)
        await clock.advance(20_000)
        await type($)
        const shown = "/tcw:stage-subagent · running · started 20 s ago"
        expect(await text($)).toContain(`${shown} · APP-4 review`)
        // With two at once nothing says which is which.
        const other = $.tool.call(skill("qa APP-1"))
        await clock.advance(10_000)
        const both = await text($)
        expect(both).toContain("/tcw:stage-subagent · running")
        expect(both).not.toContain("APP-4 review")
        expect(both).not.toContain("APP-1 qa")
        // What one of them loads itself is its own.
        await $.tool
            .call({
                tool: "Skill",
                skill: "tcw:stage-prompt",
                args: "plan APP-1",
                agentId: "a1",
            } as never)
            .catch(() => undefined)
        for (const end of ends) end()
        await Promise.all([call, other])
    })

    test("loses them when the call is over", async ($, on) => {
        const { start, type, text, agents } = viewing(on)
        await start($)
        await $.tool.call(skill("review APP-4"))
        agents.push({ id: "a1", description: "/tcw:stage-subagent" })
        await type($)
        expect(await text($)).not.toContain("APP-4 review")
    })
})
