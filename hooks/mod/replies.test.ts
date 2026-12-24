import type { On } from "claude-code"
import type { Engine } from "claude-code/testing"
import { describe, expect, test } from "claude-code/testing"

import { withTitles } from "./replies"
import type { Reply } from "./testing"
import { TERMINAL, json, machine, record } from "./testing"
import type { ListedItem } from "./types"

const SITE = "https://example.atlassian.net"
const NESTED = "app.work/APP-1-orders/APP-2-sort-orders"
const ITERM = { TERM_PROGRAM: "iTerm.app" }

function item(id: string, title: string): ListedItem {
    const key = /APP-\d+(?=[^/]*$)/.exec(id)?.[0] ?? null
    const address = `${SITE}/browse/${key}`
    return {
        id,
        key,
        title,
        stage: "spec",
        address,
        priority: null,
        tags: [],
        blockedBy: [],
    }
}

const ITEMS = [
    item("app.work/APP-1-orders", "Orders"),
    item(NESTED, "Sort orders"),
    item("app.work/APP-3-numbers", "Number *all* [orders] | `now`"),
]

describe("the text of a reply", () => {
    const written: [string, string, string][] = [
        [
            "the first of two mentions gets a title",
            "APP-1 is done. So APP-1 closes.",
            "APP-1 (*Orders*) is done. So APP-1 closes.",
        ],
        [
            "a mention in code is left, and the next one gets the title",
            "`APP-1`, then APP-1",
            "`APP-1`, then APP-1 (*Orders*)",
        ],
        ["a code block is left", "```\nAPP-1\n```", "```\nAPP-1\n```"],
        [
            "a link and an address are left",
            "[APP-1](https://e.example/APP-1) https://e.example/APP-2",
            "[APP-1](https://e.example/APP-1) https://e.example/APP-2",
        ],
        [
            "a table keeps its cells",
            "| Item | State |\n| - | - |\n| APP-1 | open |",
            "| Item | State |\n| - | - |\n| APP-1 (*Orders*) | open |",
        ],
        [
            "a word like a key is not one",
            "UTF-8 and APP-10",
            "UTF-8 and APP-10",
        ],
        [
            "a nested item is not taken for its parent",
            `See ${NESTED}.`,
            `See ${NESTED} (*Sort orders*).`,
        ],
        ["emphasis stays around the name", "**APP-1**", "**APP-1 (*Orders*)**"],
        [
            "a title is drawn as its own characters",
            "APP-3",
            "APP-3 (*Number \\*all\\* \\[orders\\] \\| \\`now\\`*)",
        ],
    ]
    for (const [name, text, expected] of written) {
        test(name, () => {
            const marked = withTitles(text, ITEMS, false)
            expect(marked).toEqual({ text: expected, opens: {} })
        })
    }

    test("a mention becomes a link where links are shown", () => {
        const address = `${SITE}/browse/APP-1`
        expect(withTitles("APP-1 and APP-1", ITEMS, true)).toEqual({
            text: `[APP-1](<${address}>) (*Orders*) and APP-1`,
            opens: { [address]: "app.work/APP-1-orders" },
        })
    })

    test("a link Claude wrote to the same ticket stays Claude's", () => {
        const text = `APP-1 is at ${SITE}/browse/APP-1`
        expect(withTitles(text, ITEMS, true)).toEqual({
            text: `APP-1 (*Orders*) is at ${SITE}/browse/APP-1`,
            opens: {},
        })
    })
})

/** A session in a terminal, and the text Claude Code was left to draw. */
function session(on: On, env: Record<string, string>, more = {}) {
    const passedOn: string[] = []
    const opened: string[] = []
    const beneath = machine(
        on,
        (args): Reply => {
            if (args[1] === "list")
                return json({
                    items: [
                        record("APP-1", "Orders", more),
                        record("APP-2", "Sort orders", more),
                    ],
                })
            return json({})
        },
        "/w/app",
        env
    )
    beneath.project.answer = {
        stdout: `work:\n  jira:\n    site: ${SITE}/\n`,
    }
    on("ui.render", { component: "AssistantMessage" }, ($, e) => {
        passedOn.push(e.props.text)
        const { Text } = $.ui.resolve(e)
        return Text({ children: "Claude Code's own drawing" })
    })
    on("session.surfaces", () => ({ value: ["terminal"] }))
    on("ui.panes", () => ({ value: [] }))
    on("ui.open", (_, e) => {
        opened.push(e.id)
        return { value: { isPlaced: true } }
    })
    const start = async ($: Engine) => {
        await $.session.start(TERMINAL)
        await beneath.clock.settle()
    }
    return { ...beneath, passedOn, opened, start }
}

async function drawn(
    $: Engine,
    text: string,
    { isFullscreen = true, isFirstOfReply = true, isSummary = false } = {}
) {
    const ui = await $.ui.mount({
        plugin: "tcw",
        surface: "terminal",
        component: "AssistantMessage",
        viewport: { columns: 80, rows: 24, isFullscreen },
        props: {
            text,
            isFirstOfReply,
            ...(isSummary ? { isSummary: true as const } : {}),
        },
    })
    const links = await ui.findAll({ type: "Markdown" })
    const words = (await ui.findAll({ type: "Text" })).map((one) => one.text)
    return { ui, links, words }
}

describe("a reply on the screen", () => {
    test("opens an item when its mention is clicked", async ($, on) => {
        const { start, opened, runs, clock } = session(on, ITERM)
        await start($)
        const { ui, links, words } = await drawn($, "APP-1 is done")
        expect(links).toHaveLength(1)
        expect(words[0]).toBe("⏺")
        await ui.press({ key: "reply", link: { href: `${SITE}/browse/APP-1` } })
        await clock.settle()
        expect(opened).toEqual(["tcw"])
        expect(runs).toContainEqual([
            "work",
            "show",
            "--json",
            "--",
            "app.work/APP-1-orders",
        ])
    })

    test("has a mark on its first block only", async ($, on) => {
        const { start } = session(on, ITERM)
        await start($)
        const { words } = await drawn($, "APP-1", { isFirstOfReply: false })
        expect(words[0]).toBe(" ")
    })

    const titlesOnly: [string, Record<string, string>, object][] = [
        ["in a terminal not known to show links", {}, {}],
        ["in Apple's terminal", { TERM_PROGRAM: "Apple_Terminal" }, {}],
        ["outside fullscreen mode", ITERM, { isFullscreen: false }],
        ["in a summary", ITERM, { isSummary: true }],
        ["where links are turned off", { ...ITERM, FORCE_HYPERLINK: "0" }, {}],
    ]
    for (const [name, env, how] of titlesOnly) {
        test(`gets titles without an address ${name}`, async ($, on) => {
            const { start, passedOn } = session(on, env)
            await start($)
            const { links } = await drawn($, "APP-1 is done", how)
            expect(links).toHaveLength(0)
            expect(passedOn).toEqual(["APP-1 (*Orders*) is done"])
        })
    }

    test(
        "asks for the Jira address only where links are shown",
        { options: { progress: false } },
        async ($, on) => {
            const { start, runs, configs } = session(on, {})
            await start($)
            expect(runs).toEqual([["work", "list", "--all", "--json"]])
            expect(configs).toEqual([])
        }
    )

    test("that names no item is left to Claude Code", async ($, on) => {
        const { start, passedOn } = session(on, ITERM)
        await start($)
        const { links } = await drawn($, "UTF-8 is done")
        expect(links).toHaveLength(0)
        expect(passedOn).toEqual(["UTF-8 is done"])
    })

    test(
        "is as Claude wrote it with the setting off",
        { options: { titles_in_replies: false } },
        async ($, on) => {
            const { start, passedOn } = session(on, ITERM)
            await start($)
            await drawn($, "APP-1 is done")
            expect(passedOn).toEqual(["APP-1 is done"])
        }
    )

    test("links to the item's folder on the filesystem", async ($, on) => {
        const { start, opened, clock } = session(on, ITERM, {
            key: null,
            path: "/w/app/my work (old)/APP-1-orders",
        })
        await start($)
        const { ui } = await drawn($, "APP-1-orders is done")
        await ui.press({
            key: "reply",
            link: { href: "file:///w/app/my%20work%20(old)/APP-1-orders" },
        })
        await clock.settle()
        expect(opened).toEqual(["tcw"])
    })
})
