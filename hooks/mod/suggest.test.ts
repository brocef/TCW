import type {
    On,
    PromptAutocompleteInput,
    PromptAutocompleteResult,
} from "claude-code"
import type { Engine } from "claude-code/testing"
import { describe, expect, test } from "claude-code/testing"

import { suggestionsFor } from "./suggest"
import { TERMINAL, json, machine, record } from "./testing"
import type { ItemList, ListedItem } from "./types"

function item(
    name: string,
    title: string,
    stage: string,
    key: string | null = /^APP-\d+/.exec(name.split("/").at(-1) ?? "")?.[0] ??
        null
): ListedItem {
    return {
        id: `app.work/${name}`,
        key,
        title,
        stage,
        address: null,
        priority: null,
        tags: [],
        blockedBy: [],
    }
}

const JIRA: ItemList = {
    items: [
        item("APP-3-number-orders", "Number the orders", "completed"),
        item("APP-1-orders", "Orders", "review"),
        item("APP-1-orders/APP-20-sort", "Sort orders, by 4.0 rules", "plan"),
        item("APP-21-drop", "Drop orders", "discarded"),
        item("XY-7-other", "Other things", "spec", "XY-7"),
    ],
    readAt: 1,
    problem: null,
}

/** What is written for each suggestion when this stands before the cursor. */
function written(typed: string, list = JIRA): string[] {
    const start = typed.search(/\S*$/)
    return suggestionsFor(typed, start, typed.slice(start), list).map(
        ({ text }) => text
    )
}

const SORT = "APP-20"
const STAGES = "inbox request spec plan implement review qa postmortem"

const CASES: [string, string, string[]][] = [
    ["a stage", "/tcw:stage-prompt s", ["spec "]],
    ["a stage in capitals", "/tcw:stage-prompt SP", ["spec "]],
    ["two stages", "/tcw:stage-prompt re", ["request ", "review "]],
    ["postmortem", "/tcw:stage-prompt po", ["postmortem "]],
    ["no stage where nothing is worked", "/tcw:stage-prompt completed", []],
    ["no stage typed in full", "/tcw:stage-prompt spec", []],
    ["no item in place of a stage", "/tcw:stage-prompt APP", []],
    ["an item by a word of its title", "/tcw:stage-prompt spec sor", [SORT]],
    ["an item by the start of its key", "/tcw:stage-prompt spec xy", ["XY-7"]],
    ["an item by its number", "/tcw:stage-prompt spec 20", [SORT]],
    [
        "items by the start of their folder's name",
        "/tcw:stage-prompt spec app-2",
        [SORT],
    ],
    ["a word after a mark", "/tcw:stage-prompt spec 4.0", [SORT]],
    ["not the middle of a word", "/tcw:stage-prompt spec rders", []],
    ["no finished item", "/tcw:stage-prompt spec drop", []],
    [
        "only completed ones after postmortem",
        "/tcw:stage-prompt postmortem orders",
        ["APP-3"],
    ],
    ["nothing after inbox", "/tcw:stage-prompt inbox o", []],
    ["nothing after what is no stage", "/tcw:stage-prompt nope o", []],
    ["nothing after the item", "/tcw:stage-prompt spec APP-1 o", []],
    ["no key typed in full", "/tcw:stage-prompt spec APP-20", []],
    ["a subagent's stage", "/tcw:stage-subagent re", ["review "]],
    ["no inbox for a subagent", "/tcw:stage-subagent i", ["implement "]],
    ["a subagent's item", "/tcw:stage-subagent spec sort", [SORT]],
    [
        "nothing after a stage a subagent refuses",
        "/tcw:stage-subagent request o",
        [],
    ],
    ["nothing in a subagent's notes", "/tcw:stage-subagent spec APP-1 o", []],
    ["what to drive", "/tcw:commands-drive-work-to-completion so", [SORT]],
    [
        "nothing after that",
        "/tcw:commands-drive-work-to-completion APP-1 so",
        [],
    ],
    ["what to plan", "/tcw:commands-plan-work so", [SORT]],
    ["no finished one to plan", "/tcw:commands-plan-work drop", []],
    ["nothing in a sentence", "/tcw:commands-plan-work add so", []],
    ["what to work on alone", "/tcw:extras-autonomous-work so", [SORT]],
    ["a second item", "/tcw:extras-autonomous-work APP-1 so", [SORT]],
    ["a third item", "/tcw:extras-autonomous-work APP-1  XY-7 so", [SORT]],
    ["no item twice", "/tcw:extras-autonomous-work APP-20 so", []],
    [
        "nothing after a word that is no item",
        "/tcw:extras-autonomous-work APP-1 and so",
        [],
    ],
    [
        "what to read, finished ones last",
        "/tcw-work-item orders",
        ["APP-1", SORT, "APP-3", "APP-21"],
    ],
    ["nothing after what to read", "/tcw-work-item APP-1 o", []],
    ["a list", "/tcw-browse t", ["taxonomy"]],
    ["no list typed in full", "/tcw-browse work", []],
    ["nothing after a list", "/tcw-browse work t", []],
    ["nothing for another command", "/tcw-progress o", []],
    ["nothing for another's stage", "/other:stage-prompt s", []],
    ["nothing in a message", "Read /tcw-work-item so", []],
    ["nothing for the command itself", "/tcw-work-item", []],
]

describe("suggestions while an argument is typed", () => {
    for (const [name, typed, expected] of CASES)
        test(`${name}: ${typed}`, () => {
            expect(written(typed)).toEqual(expected)
        })

    test("the most urgent items first, and those of one priority as listed", () => {
        const of = (key: string, priority: string | null, stage = "spec") => ({
            ...item(`${key}-x`, "Same words", stage),
            priority,
        })
        const items = [
            of("APP-1", null),
            of("APP-2", "medium"),
            of("APP-3", "highest", "completed"),
            of("APP-4", "high"),
            of("APP-5", "medium"),
        ]
        const list = { ...JIRA, items }
        const open = ["APP-4", "APP-2", "APP-5", "APP-1"]
        expect(written("/tcw:stage-prompt spec sam", list)).toEqual(open)
        expect(written("/tcw-work-item sam", list)).toEqual([...open, "APP-3"])
    })

    test("an item named in full before more urgent ones", () => {
        const items = ["APP-90", "APP-9", "APP-92"].map((key) => ({
            ...item(`${key}-x`, "Same words", "spec"),
            priority: key === "APP-9" ? "low" : "highest",
        }))
        const list = { ...JIRA, items }
        for (const typed of ["9", "app-9", "APP-9-x"])
            expect(written(`/tcw:commands-plan-work ${typed}`, list)[0]).toBe(
                "APP-9"
            )
        expect(written("/tcw:commands-plan-work 9", list)).toEqual([
            "APP-9",
            "APP-90",
            "APP-92",
        ])
        expect(written("/tcw:commands-plan-work app-", list)).toEqual([
            "APP-90",
            "APP-92",
            "APP-9",
        ])
    })

    test("a finished one named in full before unfinished ones, also when more match than are shown", () => {
        const items = Array.from({ length: 40 }, (_, at) =>
            item(`APP-${at + 100}-x`, "Same words", "spec")
        )
        items.push(item("APP-1-x", "Same words", "completed"))
        const found = written("/tcw-work-item 1", { ...JIRA, items })
        expect(found).toHaveLength(30)
        expect(found.slice(0, 2)).toEqual(["APP-1", "APP-100"])
    })

    test("the most urgent ones also when more match than are shown", () => {
        const items = Array.from({ length: 40 }, (_, at) => ({
            ...item(`APP-${at + 1}-x`, "Same words", "spec"),
            priority: at === 39 ? "highest" : "low",
        }))
        const found = written("/tcw:commands-plan-work sam", { ...JIRA, items })
        expect(found).toHaveLength(30)
        expect(found[0]).toBe("APP-40")
    })

    test("every stage that has instructions, by its first letter", () => {
        const all = STAGES.split(" ")
        const found = [..."irspqm"].flatMap((letter) =>
            written(`/tcw:stage-prompt ${letter}`)
        )
        expect(found.map((one) => one.trim()).sort()).toEqual(all.sort())
    })

    test("a row says the key, the stage and the title, and stays on one line", () => {
        const title = "A very long title that goes on\nand on ".repeat(5)
        const list = { ...JIRA, items: [item("APP-9-x", title, "plan")] }
        const [row] = suggestionsFor("/tcw-work-item a", 15, "a", list)
        expect(row?.label).toBe("APP-9")
        expect(row?.description).toStartWith("plan · A very long title")
        expect(row?.description).toEndWith("…")
        expect(row?.description?.length).toBe(60)
        expect(row?.description).not.toContain("\n")
    })

    test("at most 30 rows", () => {
        const items = Array.from({ length: 50 }, (_, at) =>
            item(`APP-${at}-x`, "Same", "plan")
        )
        expect(written("/tcw-work-item same", { ...JIRA, items })).toHaveLength(
            30
        )
    })

    test("in a project on files, an item is written as its path in the work store", () => {
        const items = [
            item("2026-01-02-orders", "Orders", "plan", null),
            item("2026-01-02-orders/2026-01-03-sort", "Sort", "spec", null),
        ]
        const list = { ...JIRA, items }
        expect(written("/tcw-work-item so", list)).toEqual([
            "2026-01-02-orders/2026-01-03-sort",
        ])
        expect(
            suggestionsFor("/tcw-work-item so", 15, "so", list)[0]?.label
        ).toBe("2026-01-03-sort")
        expect(written("/tcw-work-item 2026-01-03", list)).toHaveLength(1)
        expect(
            written("/tcw-work-item 2026-01-02-orders/2026-01-03-sort", list)
        ).toEqual([])
        expect(
            written("/tcw:extras-autonomous-work 2026-01-02-orders so", list)
        ).toHaveLength(1)
    })
})

/** A session in which another plugin suggests a row of its own. */
function typing(on: On) {
    let answer = async () => json({ items: [record("APP-2", "Sort orders")] })
    const beneath = machine(on, () => answer())
    on("prompt.autocomplete", () => ({ suggestions: [{ text: "other" }] }))
    const type = async ($: Engine, text: string) => {
        const start = text.search(/\S*$/)
        // The kit's types leave this call out, though the kit answers it.
        const { autocomplete } = $.prompt as unknown as {
            autocomplete: (
                e: PromptAutocompleteInput
            ) => Promise<PromptAutocompleteResult>
        }
        const { suggestions } = await autocomplete({
            text,
            cursor: text.length,
            token: text.slice(start),
            start,
        })
        return suggestions.map((one) => one.text)
    }
    const start = async ($: Engine) => {
        await $.session.start(TERMINAL)
        await beneath.clock.settle()
    }
    return {
        ...beneath,
        type,
        start,
        answers: (next: typeof answer) => {
            answer = next
        },
    }
}

const ITEM = "/tcw:stage-prompt spec so"

describe("in a session", () => {
    test("they come after those of other plugins, and start no tcw", async ($, on) => {
        const { start, type, runs } = typing(on)
        await start($)
        expect(await type($, ITEM)).toEqual(["other", "APP-2"])
        expect(await type($, "/tcw-progress s")).toEqual(["other"])
        expect(await type($, "Some words")).toEqual(["other"])
        expect(runs).toHaveLength(1)
    })

    test("before the first list is there a stage comes, an item does not, and nobody waits", async ($, on) => {
        const { type, answers, clock } = typing(on)
        answers(async () => {
            await clock.sleep(20_000)
            return json({ items: [record("APP-2", "Sort orders")] })
        })
        await $.session.start(TERMINAL)
        expect(await type($, "/tcw:stage-prompt s")).toEqual(["other", "spec "])
        expect(await type($, ITEM)).toEqual(["other"])
        await clock.advance(20_000)
        expect(await type($, `${ITEM}r`)).toEqual(["other", "APP-2"])
    })

    test("after /clear typing starts a read, also while the stage is typed", async ($, on) => {
        const { start, type, runs, forget, clock } = typing(on)
        await start($)
        forget("items")
        expect(await type($, "/tcw:stage-prompt s")).toEqual(["other", "spec "])
        await clock.settle()
        expect(runs).toHaveLength(2)
        expect(await type($, ITEM)).toEqual(["other", "APP-2"])
        expect(runs).toHaveLength(2)
    })

    test("a command that takes no item starts no read", async ($, on) => {
        const { start, type, runs, forget, clock } = typing(on)
        await start($)
        forget("items")
        expect(await type($, "/tcw-browse t")).toEqual(["other", "taxonomy"])
        await type($, "/tcw-progress s")
        await type($, "/tcw:stage-prompt")
        await clock.settle()
        expect(runs).toHaveLength(1)
    })

    test("a read that failed is not tried again for each letter", async ($, on) => {
        const { start, type, runs, answers } = typing(on)
        answers(async () => ({ exitCode: 5, stderr: "no Jira" }) as never)
        await start($)
        for (let at = 0; at < 30; at += 1)
            expect(await type($, `${ITEM}${"x".repeat(at)}`)).toEqual(["other"])
        expect(runs).toHaveLength(1)
    })

    test("a failed read leaves the last list in use", async ($, on) => {
        const { start, type, answers, clock } = typing(on)
        await start($)
        answers(async () => ({ exitCode: 5, stderr: "no Jira" }) as never)
        await $.tool.call({ tool: "Bash", command: "tcw work new x" })
        await clock.settle()
        expect(await type($, ITEM)).toEqual(["other", "APP-2"])
    })

    test(
        "none with the interface off",
        { options: { interface: false } },
        async ($, on) => {
            const { start, type, runs } = typing(on)
            await start($)
            expect(await type($, "/tcw:stage-prompt s")).toEqual(["other"])
            expect(runs).toEqual([])
        }
    )

    test("none under claude -p", async ($, on) => {
        const { type, runs } = typing(on)
        await $.session.start({
            ...TERMINAL,
            surface: null,
            isInteractive: false,
        } as never)
        expect(await type($, "/tcw:stage-prompt s")).toEqual(["other"])
        expect(await type($, ITEM)).toEqual(["other"])
        expect(runs).toEqual([])
    })
})
