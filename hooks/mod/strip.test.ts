import type { On } from "claude-code"
import type { Engine } from "claude-code/testing"
import { describe, expect, test } from "claude-code/testing"

import { rowsOf } from "./strip"
import { TERMINAL, json, machine } from "./testing"

describe("the strip takes at most", () => {
    // Rows allowed, the window's height, and the rows taken.
    const sizes: [string, number, number, number][] = [
        ["3 rows at 80x24", 7, 24, 3],
        ["6 rows at 160x50", 20, 50, 6],
        ["1 row at 40x12", 1, 12, 1],
        ["3 rows at 80x24 outside fullscreen display mode", 24, 24, 3],
        ["6 rows at 160x50 outside it", 50, 50, 6],
        ["1 row at 40x12 outside it", 12, 12, 1],
        ["6 rows in a very high window", 60, 200, 6],
        ["half of what is allowed", 5, 50, 2],
        ["1 row where none is allowed", 0, 50, 1],
    ]
    for (const [name, allowed, height, rows] of sizes)
        test(name, () => {
            expect(rowsOf(allowed, height)).toBe(rows)
        })
})

function session(on: On, root?: string) {
    const beneath = machine(on, () => json({ items: [] }), root)
    const start = async ($: Engine) => {
        await $.session.start(TERMINAL)
        await beneath.clock.settle()
    }
    const ask = ($: Engine, input: Record<string, unknown>) =>
        $.tool.call({ tool: "mcp__tcw__ask_questions", ...input } as never)
    const strip = async (
        $: Engine,
        {
            maxRows = 20,
            columns = 160,
            rows = 50,
            hasSurvey = false,
        }: Partial<{
            maxRows: number
            columns: number
            rows: number
            hasSurvey: boolean
        }> = {}
    ) => {
        const ui = await $.ui.mount({
            plugin: "tcw",
            surface: "terminal",
            viewport: { columns, rows, isFullscreen: true },
            component: "AbovePrompt",
            props: {
                hasSurvey,
                isCollapsed: false,
                isWorking: false,
                maxRows,
                bodyColumns: columns - 5,
                scroll: { offset: 0, bodyRows: maxRows },
                view: {},
            },
        } as never)
        const lines = async () =>
            (await ui.findAll({ type: "Text" })).map(({ text }) => text)
        return { ui, lines }
    }
    return { ...beneath, start, ask, strip }
}

const many = (count: number, assumption?: string) =>
    Array.from({ length: count }, (_, n) => ({
        text: `Q${n + 1}?`,
        ...(assumption === undefined ? {} : { assumption }),
    }))

describe("the strip", () => {
    test("shows the first questions, and says how many it does not", async ($, on) => {
        const { start, ask, strip } = session(on)
        await start($)
        await ask($, { questions: many(12) })
        const { lines } = await strip($, { maxRows: 7, columns: 80, rows: 24 })
        expect(await lines()).toEqual([
            "12 open, 0 assumed · /tcw-questions · 10 not shown",
            "1.1 Q1?",
            "1.2 Q2?",
        ])
    })

    test("shows the open ones first, then the assumed ones, marked", async ($, on) => {
        const { start, ask, strip } = session(on)
        await start($)
        await ask($, { questions: many(5, "Yes") })
        await ask($, { questions: many(2), asked_by: "checker" })
        const { lines } = await strip($)
        expect(await lines()).toEqual([
            "2 open, 5 assumed · /tcw-questions · 2 not shown",
            "2.1 checker: Q1?",
            "2.2 checker: Q2?",
            "1.1 assumed · Q1?",
            "1.2 assumed · Q2?",
            "1.3 assumed · Q3?",
        ])
    })

    test("holds the counts and the command in 35 columns", async ($, on) => {
        const { start, ask, strip } = session(on)
        await start($)
        await ask($, { questions: many(12) })
        const { lines } = await strip($, { maxRows: 1, columns: 40, rows: 12 })
        // Anything after it would have Claude Code cut the command's last letters.
        expect(await lines()).toEqual(["12 open, 0 assumed · /tcw-questions"])
    })

    test("cuts each row at the window's edge", async ($, on) => {
        const { start, ask, strip } = session(on)
        await start($)
        await ask($, { questions: many(2) })
        const { ui } = await strip($)
        const rows = await ui.findAll({ type: "Text" })
        expect(rows.map(({ props }) => props.wrap)).toEqual(
            Array(3).fill("truncate-end")
        )
    })

    test("does not say that any are not shown when all are", async ($, on) => {
        const { start, ask, strip } = session(on)
        await start($)
        await ask($, { questions: many(1) })
        expect(await (await strip($)).lines()).toEqual([
            "1 open, 0 assumed · /tcw-questions",
            "1.1 Q1?",
        ])
    })

    test("is not there with nothing open or assumed", async ($, on) => {
        const { start, strip } = session(on)
        await start($)
        expect(await (await strip($)).lines()).toEqual([])
    })

    test("is there from the start of a session that resumes a list, though it was first drawn before", async ($, on) => {
        const { start, ask, strip } = session(on)
        await ask($, { questions: many(1) })
        const { lines } = await strip($)
        expect(await lines()).toEqual([])
        await start($)
        expect(await lines()).toContain("1.1 Q1?")
    })

    test("is not there outside a TCW project", async ($, on) => {
        const { start, ask, strip } = session(on, "/elsewhere")
        await start($)
        await ask($, { questions: many(1) })
        expect(await (await strip($)).lines()).toEqual([])
    })

    test("gives its place to a survey of Claude Code's", async ($, on) => {
        const { start, ask, strip } = session(on)
        await start($)
        await ask($, { questions: many(1) })
        expect(await (await strip($, { hasSurvey: true })).lines()).toEqual([])
    })
})
