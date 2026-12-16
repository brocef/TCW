import { render, screen } from "@testing-library/react"
import { afterAll, expect, test } from "vitest"
import { CreatedAt, ModifiedAt } from "./modified-at"

// The defect only shows west of UTC: there a bare date, read as midnight UTC,
// falls on the evening before. A test run in UTC could not show it, so this
// file sets a zone west of UTC for its own process and restores it after.
const previousZone = process.env.TZ
process.env.TZ = "America/Los_Angeles"

afterAll(() => {
    if (previousZone === undefined) {
        delete process.env.TZ
    } else {
        process.env.TZ = previousZone
    }
})

test("the zone west of UTC is in effect", () => {
    // Guards the tests below: if the zone stopped taking effect, they could
    // pass for the wrong reason.
    expect(new Date("2026-10-24").getDate()).toBe(23)
})

test("a date-only created value is shown as that date, with no time", () => {
    render(<CreatedAt value="2026-10-24" />)
    const expected =
        "Created " +
        new Intl.DateTimeFormat(undefined, {
            dateStyle: "medium",
            timeZone: "UTC",
        }).format(new Date(Date.UTC(2026, 9, 24)))
    const time = screen.getByText(/^Created /)
    expect(time.textContent).toBe(expected)
    expect(time.getAttribute("datetime")).toBe("2026-10-24")
})

test("a value with a time is still shown in the local zone", () => {
    render(<ModifiedAt value="2026-10-24T18:30:00Z" />)
    const expected =
        "Modified at " +
        new Intl.DateTimeFormat(undefined, {
            dateStyle: "medium",
            timeStyle: "short",
        }).format(new Date("2026-10-24T18:30:00Z"))
    expect(screen.getByText(/^Modified at /).textContent).toBe(expected)
})
