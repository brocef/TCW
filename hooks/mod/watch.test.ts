import { describe, expect, test } from "claude-code/testing"

import { viewing } from "./testing-view"

const STAGE = "tcw work stage prompt spec APP-2"
const TEN_MINUTES = 600_000

describe("while the view is on screen, the subagents are read", () => {
    test("when it opens and every 10 seconds after that", async ($, on) => {
        const { start, type, text, spawn, agents, counts, clock } = viewing(on)
        await start($)
        await clock.advance(TEN_MINUTES)
        expect(counts.agentLists).toBe(0)
        await type($)
        expect(counts.agentLists).toBe(1)
        await spawn($, "a1", "Look around")
        await clock.advance(9_999)
        expect(await text($)).not.toContain("Look around")
        await clock.advance(1)
        expect(await text($)).toContain("Look around · running")
        agents.length = 0
        await clock.advance(10_000)
        expect(await text($)).not.toContain("Look around")
        await clock.advance(TEN_MINUTES)
        expect(counts.agentLists).toBe(63)
    })

    test("with one timer, however often it is opened", async ($, on) => {
        const { start, type, counts, clock } = viewing(on)
        await start($)
        await type($)
        await type($)
        const before = counts.agentLists
        await clock.advance(100_000)
        expect(counts.agentLists).toBe(before + 10)
    })

    test("until it is closed", async ($, on) => {
        const { start, type, counts, panes, clock } = viewing(on)
        await start($)
        await type($)
        panes.length = 0
        await clock.advance(TEN_MINUTES)
        expect(counts.agentLists).toBe(1)
        await type($)
        expect(counts.agentLists).toBe(2)
        await clock.advance(10_000)
        expect(counts.agentLists).toBe(3)
    })

    test("and not while it shows something else, but again after b", async ($, on) => {
        const { start, run, type, press, counts, clock } = viewing(on)
        await start($)
        await run($, STAGE)
        await type($)
        await press($, "spec")
        await clock.advance(TEN_MINUTES)
        expect(counts.agentLists).toBe(1)
        await press($, "back")
        expect(counts.agentLists).toBe(2)
        await clock.advance(10_000)
        expect(counts.agentLists).toBe(3)
        await type($, "tcw-work-item")
        await clock.advance(TEN_MINUTES)
        expect(counts.agentLists).toBe(3)
    })

    test("and not while another pane stands in front, but again after that", async ($, on) => {
        const { start, type, panes, counts, clock } = viewing(on)
        await start($)
        await type($)
        const [pane] = panes
        if (pane === undefined) throw new Error("no pane")
        pane.isShown = false
        await clock.advance(TEN_MINUTES)
        expect(counts.agentLists).toBe(1)
        pane.isShown = true
        await clock.advance(10_000)
        expect(counts.agentLists).toBe(2)
    })

    test("also on r", async ($, on) => {
        const { start, type, press, spawn, text, counts } = viewing(on)
        await start($)
        await type($)
        await spawn($, "a1", "Look around")
        await press($, "read again")
        expect(counts.agentLists).toBe(2)
        expect(await text($)).toContain("Look around")
    })

    test("also after a reload of the mod, which leaves the view open", async ($, on) => {
        const { start, panes, counts, clock } = viewing(on)
        panes.push({
            id: "tcw",
            title: "TCW",
            isShown: true,
            isFocused: true,
            isPlaced: true,
        })
        const kept = {
            shape: "pane-2",
            value: { trail: [{ kind: "progress", id: null }], copies: [] },
        }
        on("state.get", { plugin: "tcw", key: "pane" }, async (_, e, next) => {
            const read = await next(e)
            return read.deny === undefined && read.value.version === 0
                ? { value: { ...read.value, value: kept as never } }
                : read
        })
        await start($)
        expect(counts.agentLists).toBe(1)
        await clock.advance(10_000)
        expect(counts.agentLists).toBe(2)
    })
})
