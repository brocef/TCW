import type { On } from "claude-code"
import type { Engine } from "claude-code/testing"
import { describe, expect, test } from "claude-code/testing"

import type { Reply } from "./testing"
import {
    CAPABILITIES,
    TERMS,
    capabilityRecord,
    json,
    termRecord,
} from "./testing"
import { viewing } from "./testing-view"

const INVOICE = "desktop.taxonomy/invoice"
const BILLING = "shared.taxonomy/billing"
const MISSING: Reply = {
    exitCode: 7,
    stderr: "error: the parent project 'shared' is not on this machine\n",
}

const DETAILS: Record<string, object> = {
    [INVOICE]: {
        term: {
            ...TERMS.terms[0],
            labels: { audience: "public" },
            relatesTo: ["shared.taxonomy/window"],
            description: "What we send\nto a customer.",
        },
    },
    [BILLING]: {
        term: { ...TERMS.terms[2], description: "Sends an invoice." },
    },
    "desktop.capabilities/windows/open-a-window": {
        capability: {
            ...CAPABILITIES.capabilities[0],
            fields: {
                Status: "Partial",
                Subject: ["shared.taxonomy/window", "shared.taxonomy/invoice"],
                Feature: BILLING,
                Note: "Not on Windows.",
            },
            body: "As a user, I open a window.",
        },
    },
}

/** A session in `desktop`, which reads the terms and capabilities of `shared`. */
function browsing(on: On) {
    on("session.version", () => ({
        value: { version: "2.1.357", base: "2.1.357" },
    }))
    const session = viewing(on)
    session.all.records = (args) => {
        if (args[1] === "show") return json(DETAILS[args.at(-1) ?? ""] ?? {})
        return json(args[0] === "taxonomy" ? TERMS : CAPABILITIES)
    }
    const open = async ($: Engine, list: string) => {
        await session.start($)
        await session.type($, "tcw-browse", list)
    }
    /** What was asked of `tcw` besides work items. */
    const asked = () => session.runs.filter(([axis]) => axis !== "work")
    return { ...session, open, asked }
}

const listed = (rows: string[]) =>
    rows.slice(
        rows.findIndex((row) => / · \d+/.test(row) && !/read at/.test(row))
    )

describe("/tcw-browse taxonomy", () => {
    test("shows the project's terms and the inherited ones, an overridden one once", async ($, on) => {
        const { open, rows, asked } = browsing(on)
        await open($, "taxonomy")
        const shown = await rows($)
        expect(shown[0]).toBe("Taxonomy")
        expect(shown[1]).toMatch(/^4 of 4 · read at/)
        expect(listed(shown)).toEqual([
            "Vocabulary · 3",
            "  Our invoice",
            "    Invoice line  from shared",
            "  Window",
            "Features · 1",
            "  Billing  from shared",
            "     links to Our invoice, address",
        ])
        expect(asked()).toEqual([
            ["taxonomy", "list", "--scope", "up", "--json"],
        ])
    })

    test("opens a term with its links in both directions, and b twice returns to the list", async ($, on) => {
        const { open, press, text, rows, moves, asked } = browsing(on)
        await open($, "taxonomy")
        await press($, "Our invoice")
        const page = await text($)
        for (const part of [
            "Our invoice",
            "Vocabulary term · in project desktop · read at",
            "audience: public",
            "Links to",
            "  Window",
            "Linked from",
            "  Billing",
            "What we send to a customer.",
        ])
            expect(page).toContain(part)
        expect(asked().at(-1)).toEqual([
            "taxonomy",
            "show",
            "--json",
            "--",
            INVOICE,
        ])
        await press($, "Billing")
        const other = await text($)
        expect(other).toContain("Feature · in project shared · read at")
        expect(other).toContain("Sends an invoice.")
        // The link names the inherited term, and opens the project's own.
        await press($, "Our invoice")
        expect(asked().at(-1)?.at(-1)).toBe(INVOICE)
        await press($, "back")
        const read = asked().length
        await press($, "back")
        expect(await text($)).toContain("What we send to a customer.")
        moves.length = 0
        await press($, "back")
        expect((await rows($))[0]).toBe("Taxonomy")
        expect(moves).toEqual([`keyboard to entry 0 ${INVOICE}`])
        expect(asked()).toHaveLength(read)
    })

    test("a nested term names and opens its parent, the project's own", async ($, on) => {
        const { open, press, text, asked } = browsing(on)
        await open($, "taxonomy")
        await press($, "Invoice line  from shared")
        expect(await text($)).toContain("Parent")
        await press($, "Our invoice")
        expect(asked().at(-1)?.at(-1)).toBe(INVOICE)
    })

    test("a link to a term that is not listed opens by its own identifier", async ($, on) => {
        const { open, press, asked } = browsing(on)
        await open($, "taxonomy")
        await press($, "Billing  from shared")
        await press($, "address")
        expect(asked().at(-1)?.at(-1)).toBe("shared.taxonomy/customer/address")
    })

    test("works without links where tcw gives none", async ($, on) => {
        const { open, rows, all } = browsing(on)
        const older = TERMS.terms.map(
            ({ vocabulary: _, relatesTo: __, ...term }) => term
        )
        all.records = () => json({ ...TERMS, terms: older })
        await open($, "taxonomy")
        const shown = (await rows($)).join("\n")
        expect(shown).toContain("Billing  from shared")
        expect(shown).not.toContain("links to")
    })

    test("a term whose name tcw cannot tell goes by its path", async ($, on) => {
        const { open, rows, all } = browsing(on)
        all.records = () =>
            json({ terms: [termRecord("desktop", "a/window", null)] })
        await open($, "taxonomy")
        expect(await rows($)).toContain("  window")
    })
})

describe("/tcw-browse capabilities", () => {
    test("shows each under its area with its status, and partial leaves the partial ones", async ($, on) => {
        const { open, rows, fill } = browsing(on)
        await open($, "capabilities")
        expect(listed(await rows($))).toEqual([
            "windows · 2",
            "  Partial    Open a window",
            "  Missing    Close all  from shared",
            "orders · 2",
            "  Supported  Print orders  from shared",
            "  no status  Sort orders",
        ])
        await fill($, "partial")
        expect(listed(await rows($))).toEqual([
            "windows · 1",
            "  Partial    Open a window",
        ])
    })

    test("opens one with its fields and text, and its Feature and Subjects open", async ($, on) => {
        const { open, press, text, asked } = browsing(on)
        await open($, "capabilities")
        await press($, "Partial    Open a window")
        const page = await text($)
        for (const part of [
            "Open a window",
            "Partial · in project desktop · read at",
            "Feature",
            "  Billing",
            "Subject",
            "  Window",
            "  Our invoice",
            "Note: Not on Windows.",
            "As a user, I open a window.",
        ])
            expect(page).toContain(part)
        expect(page).not.toContain("Status:")
        await press($, "Billing")
        expect(asked().at(-1)).toEqual([
            "taxonomy",
            "show",
            "--json",
            "--",
            BILLING,
        ])
    })

    test("reads the terms for their names once, when they were never read", async ($, on) => {
        const { open, press, asked } = browsing(on)
        await open($, "capabilities")
        const lists = () =>
            asked().filter(
                ([axis, verb]) => axis === "taxonomy" && verb === "list"
            )
        expect(lists()).toHaveLength(0)
        await press($, "Partial    Open a window")
        expect(lists()).toHaveLength(1)
        await press($, "back")
        await press($, "Partial    Open a window")
        expect(lists()).toHaveLength(1)
    })
})

describe("with a parent that is not on this machine", () => {
    for (const [list, own, name] of [
        ["taxonomy", { terms: TERMS.terms.slice(0, 2) }, "  Our invoice"],
        [
            "capabilities",
            { capabilities: CAPABILITIES.capabilities.slice(3) },
            "  no status  Sort orders",
        ],
    ] as const)
        test(`the project's own ${list} are listed under what tcw says`, async ($, on) => {
            const { open, rows, all, asked } = browsing(on)
            all.records = (args) =>
                args.includes("--scope") ? MISSING : json(own)
            await open($, list)
            const shown = await rows($)
            expect(shown).toContain(
                "error: the parent project 'shared' is not on this machine"
            )
            expect(shown[1]).toContain("read at")
            expect(shown).toContain(name)
            expect(asked()).toEqual([
                [list, "list", "--scope", "up", "--json"],
                [list, "list", "--json"],
            ])
        })

    test("any other failure is not tried another way, and keeps the last list", async ($, on) => {
        const { open, type, rows, all, asked } = browsing(on)
        await open($, "taxonomy")
        all.records = () => ({ exitCode: 1, stderr: "not valid YAML\n" })
        await type($, "tcw-browse", "taxonomy")
        const shown = await rows($)
        expect(shown).toContain("not valid YAML")
        expect(shown).toContain("  Our invoice")
        expect(asked()).toHaveLength(2)
    })
})

describe("the three lists name each other", () => {
    test("in a project without work items", async ($, on) => {
        const { open, text, all } = browsing(on)
        all.list = () => json({ items: [] })
        await open($, "")
        const shown = await text($)
        expect(shown).toContain("This project has no work items.")
        expect(shown).toContain("/tcw-browse taxonomy")
        expect(shown).toContain("/tcw-browse capabilities")
    })

    test("in one without a work store, under what tcw says", async ($, on) => {
        const { open, text, all } = browsing(on)
        all.list = () => ({ exitCode: 2, stderr: "no work store\n" })
        await open($, "work")
        const shown = await text($)
        expect(shown).toContain("no work store")
        expect(shown).not.toContain("no work items")
        expect(shown).toContain("/tcw-browse taxonomy")
        expect(shown).toContain("/tcw-browse capabilities")
    })

    for (const [list, empty, others] of [
        ["taxonomy", "no terms", ["work", "capabilities"]],
        ["capabilities", "no capabilities", ["work", "taxonomy"]],
    ] as const)
        test(`in one with ${empty}`, async ($, on) => {
            const { open, text, all } = browsing(on)
            all.records = () => json({ terms: [], capabilities: [] })
            await open($, list)
            const shown = await text($)
            expect(shown).toContain(`This project has ${empty}.`)
            for (const other of others)
                expect(shown).toContain(`/tcw-browse ${other}`)
            expect(shown).not.toContain(`/tcw-browse ${list}`)
        })

    test("and a word that is none of them gets all three", async ($, on) => {
        const { start, type, panes } = browsing(on)
        await start($)
        const { text } = (await type($, "tcw-browse", "terms")) as {
            text: string
        }
        for (const list of ["work", "taxonomy", "capabilities"])
            expect(text).toContain(`/tcw-browse ${list}`)
        expect(panes).toEqual([])
    })
})

describe("tcw is asked for terms and capabilities", () => {
    test("not before a person opens them, nor while a list is open", async ($, on) => {
        const { start, type, asked, clock } = browsing(on)
        await start($)
        await type($, "tcw-browse")
        await type($, "tcw-work-item", "APP-2")
        await type($, "tcw-progress")
        expect(asked()).toEqual([])
        await type($, "tcw-browse", "taxonomy")
        await type($, "tcw-browse", "capabilities")
        expect(asked()).toHaveLength(2)
        await clock.advance(600_000)
        expect(asked()).toHaveLength(2)
    })

    test("again by r, for the list and for an opened term", async ($, on) => {
        const { open, press, tabTo, asked } = browsing(on)
        await open($, "taxonomy")
        await tabTo($, INVOICE)
        await press($, "read again")
        expect(asked().map((args) => args[1])).toEqual(["list", "list"])
        await press($, "Our invoice")
        await press($, "read again")
        expect(asked().map((args) => args[1])).toEqual([
            "list",
            "list",
            "show",
            "show",
        ])
    })
})

describe("the keyboard stays on its entry when the list was read again", () => {
    const LISTS = [
        ["taxonomy", INVOICE, 1],
        ["capabilities", "desktop.capabilities/windows/open-a-window", 1],
    ] as const
    for (const [list, id, place] of LISTS)
        test(`in ${list}`, async ($, on) => {
            const { open, press, tabTo, all, moves } = browsing(on)
            await open($, list)
            await tabTo($, id)
            const more = {
                terms: [
                    termRecord("desktop", "account", "Account"),
                    ...TERMS.terms,
                ],
                capabilities: [
                    capabilityRecord("desktop", "accounts/a", "A", "Partial"),
                    ...CAPABILITIES.capabilities,
                ],
                projects: TERMS.projects,
            }
            all.records = () => json(more)
            moves.length = 0
            await press($, "read again")
            expect(moves).toEqual([`keyboard to entry ${place} ${id}`])
        })
})

describe("while tcw is slow or fails", () => {
    test("a list is there at once, and says that it is read", async ($, on) => {
        const { open, rows, all, clock } = browsing(on)
        all.records = async () => {
            await clock.sleep(20_000)
            return json(TERMS)
        }
        await open($, "taxonomy")
        const shown = await rows($)
        expect(shown[0]).toBe("Taxonomy")
        expect(shown[1]).toBe("reading…")
        expect(shown.join("\n")).not.toContain("no terms")
        await clock.advance(20_000)
        expect(await rows($)).toContain("  Our invoice")
    })

    test("a term shows what the list knows, then its description", async ($, on) => {
        const { open, press, text, all, clock } = browsing(on)
        await open($, "taxonomy")
        all.records = async (args) => {
            await clock.sleep(20_000)
            return json(DETAILS[args.at(-1) ?? ""])
        }
        await press($, "Billing  from shared", false)
        const before = await text($)
        expect(before).toContain("reading…")
        expect(before).toContain("Feature · in project shared")
        expect(before).toContain("  Our invoice")
        await clock.advance(20_000)
        const after = await text($)
        expect(after).toContain("Sends an invoice.")
        expect(after).not.toContain("reading…")
    })

    test("a term that cannot be read shows what the list knows, under the message", async ($, on) => {
        const { open, press, text, all } = browsing(on)
        await open($, "taxonomy")
        all.records = () => ({ exitCode: 5, stderr: "it is gone\n" })
        await press($, "Billing  from shared")
        const shown = await text($)
        expect(shown).toContain("it is gone")
        expect(shown).toContain("  Our invoice")
        expect(shown).not.toContain("reading…")
        await press($, "back")
        expect(await text($)).not.toContain("it is gone")
    })

    test("a late answer does not disturb the term the person went to", async ($, on) => {
        const { open, press, text, all, clock } = browsing(on)
        await open($, "taxonomy")
        all.records = async (args) => {
            if (args.at(-1) !== BILLING) return json(DETAILS[INVOICE])
            await clock.sleep(5000)
            return { exitCode: 5, stderr: "it is gone\n" }
        }
        await press($, "Billing  from shared", false)
        await press($, "back")
        expect(await text($)).not.toContain("reading…")
        await press($, "Our invoice")
        await clock.advance(5000)
        const shown = await text($)
        expect(shown).toContain("What we send to a customer.")
        expect(shown).not.toContain("it is gone")
    })
})

test("after /clear nothing is kept, and the command reads again", async ($, on) => {
    const { open, type, rows, forget, asked } = browsing(on)
    await open($, "taxonomy")
    forget("terms", "pane")
    await type($, "tcw-browse", "taxonomy")
    expect(await rows($)).toContain("  Our invoice")
    expect(asked()).toHaveLength(2)
})
