import type { Engine } from "claude-code/testing"
import { describe, expect, test } from "claude-code/testing"

import { changesItems, itemNamed } from "./items"
import { FULL_ITEM, TERMINAL, json, machine, record } from "./testing"
import { viewing } from "./testing-view"

const LIST = ["work", "list", "--all", "--json"]

const run = ($: Engine, command: string) =>
    $.tool.call({ tool: "Bash", command })

describe("the list of items", () => {
    test("is read once when the session starts, without holding it up", async ($, on) => {
        let finish = () => {}
        const slow = new Promise<void>((resolve) => (finish = resolve))
        const { runs, clock, lists } = machine(on, async () => {
            await slow
            return json({
                items: [
                    record("APP-1", "First", {
                        priority: "high",
                        tags: ["cli", "work"],
                        "blocked-by": ["app.work/APP-2-done"],
                    }),
                    record("APP-2", "Done", { stage: "completed" }),
                ],
            })
        })
        await $.session.start(TERMINAL)
        expect(lists).toEqual([])
        finish()
        await clock.settle()
        expect(runs).toEqual([LIST])
        expect(lists[0]).toEqual({
            items: [
                {
                    id: "app.work/APP-1-first",
                    key: "APP-1",
                    title: "First",
                    stage: "spec",
                    address: null,
                    priority: "high",
                    tags: ["cli", "work"],
                    blockedBy: ["app.work/APP-2-done"],
                },
                {
                    id: "app.work/APP-2-done",
                    key: "APP-2",
                    title: "Done",
                    stage: "completed",
                    address: null,
                    priority: null,
                    tags: [],
                    blockedBy: [],
                },
            ],
            readAt: clock.now(),
            problem: null,
        })
    })

    test("is not read again while the session is idle", async ($, on) => {
        const { runs, clock } = machine(on, () => json({ items: [] }))
        await $.session.start(TERMINAL)
        await clock.advance(60 * 60 * 1000)
        expect(runs).toHaveLength(1)
    })

    test("is read again after a command that changes an item, and no other", async ($, on) => {
        const { runs, clock } = machine(on, () => json({ items: [] }))
        await $.session.start(TERMINAL)
        await clock.settle()
        await run($, "tcw work show APP-1 && git status")
        await clock.settle()
        expect(runs).toHaveLength(1)
        await run($, "tcw work advance APP-1")
        await clock.settle()
        expect(runs).toHaveLength(2)
    })

    test("takes over the priority and the tags of an item that was read alone", async ($, on) => {
        const beneath = viewing(on)
        const { lists } = beneath
        beneath.all.show = () =>
            json({
                ...FULL_ITEM,
                item: { ...FULL_ITEM.item, priority: "low", tags: ["web"] },
            })
        await beneath.start($)
        await beneath.type($, "tcw-work-item", "APP-2")
        const item = beneath.kept.at(-1)?.items[1]
        expect(lists()).toBe(1)
        expect(item?.priority).toBe("low")
        expect(item?.tags).toEqual(["web"])
    })

    test("is read once more, not twice, when two changes come during a read", async ($, on) => {
        const waiting: (() => void)[] = []
        const { runs, clock } = machine(on, async () => {
            await new Promise<void>((resolve) => waiting.push(resolve))
            return json({ items: [] })
        })
        await $.session.start(TERMINAL)
        await run($, "tcw work edit APP-1 --title x")
        await run($, "tcw work edit APP-1 --title y")
        await clock.settle()
        expect(runs).toHaveLength(1)
        waiting.shift()?.()
        await clock.settle()
        expect(runs).toHaveLength(2)
        waiting.shift()?.()
        await clock.settle()
        expect(runs).toHaveLength(2)
    })

    test("stays, with its time, when a later read fails", async ($, on) => {
        let isDown = false
        const { clock, lists } = machine(on, () =>
            isDown
                ? { exitCode: 5, stderr: "Jira cannot be reached\n" }
                : json({ items: [record("APP-1", "First")] })
        )
        await $.session.start(TERMINAL)
        await clock.settle()
        const before = lists[0]
        isDown = true
        await clock.advance(1000)
        await run($, "tcw work new x")
        await clock.settle()
        expect(lists[1]).toEqual({
            ...before,
            problem: "Jira cannot be reached",
        })
    })

    test(
        "is not read with the interface off",
        { options: { interface: false } },
        async ($, on) => {
            const { runs, clock } = machine(on, () => json({ items: [] }))
            await $.session.start(TERMINAL)
            await run($, "tcw work new x")
            await clock.settle()
            expect(runs).toEqual([])
        }
    )

    test("is not read outside a TCW project", async ($, on) => {
        const { runs, clock } = machine(
            on,
            () => json({ items: [] }),
            "/elsewhere"
        )
        await $.session.start(TERMINAL)
        await run($, "tcw work new x")
        await clock.settle()
        expect(runs).toEqual([])
    })
})

test("an item goes by its key, folder, full identifier and its folder under its parent's", () => {
    const item = {
        id: "app.work/2026-01-02-orders/2026-01-03-sort",
        key: "APP-2",
        title: "Sort",
        stage: "spec",
        address: null,
        priority: null,
        tags: [],
        blockedBy: [],
    }
    const list = { items: [item], readAt: 1, problem: null }
    for (const name of [
        "APP-2",
        "2026-01-03-sort",
        "app.work/2026-01-02-orders/2026-01-03-sort",
        "2026-01-02-orders/2026-01-03-sort",
    ])
        expect(itemNamed(list, name), name).toBe(item)
    for (const name of ["", "APP-3", "2026-01-02-orders", "sort", "app.work"])
        expect(itemNamed(list, name), name).toBe(undefined)
})

test("which commands change the list", () => {
    for (const command of [
        'tcw work new "A title"',
        "tcw work edit APP-1 --title x",
        "tcw work advance APP-1 --to qa",
        "cd /w && tcw work discard APP-1",
        "tcw work move APP-1 APP-2",
        "tcw work rename APP-1 other",
        "tcw work tickets adopt APP-9",
        "tcw -C ../other work new x",
        'tcw -C "/a folder/other" work new x',
        "git pull\nsource ~/.bashrc; tcw work new x",
        "tcw.exe work new x",
    ])
        expect(changesItems(command), command).toBe(true)
    for (const command of [
        "tcw work list",
        "tcw work show APP-1",
        "tcw work path APP-1 spec",
        "tcw work comment APP-1",
        "tcw work tickets list",
        "tcw work stage prompt implement APP-1",
        "tcw work newest",
        "tcw taxonomy edit x",
        "git work new",
    ])
        expect(changesItems(command), command).toBe(false)
})

test("a command with many options is judged quickly", () => {
    const before = Date.now()
    expect(
        changesItems(
            `run --name tcw${" --an-option value".repeat(25)} && git work new`
        )
    ).toBe(false)
    expect(Date.now() - before).toBeLessThan(500)
})
