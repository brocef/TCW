import { expect, test } from "claude-code/testing"

import { labelOf } from "./label"

const SHOWN = {
    id: "app.work/2026-01-02-orders",
    key: "APP-1",
    stage: "spec",
    isBlocked: false,
    isNotMoved: false,
}

test("the label's words", () => {
    expect(labelOf(null)).toBe(null)
    expect(labelOf(SHOWN)).toBe("APP-1 spec")
    expect(labelOf({ ...SHOWN, key: null })).toBe("orders spec")
    expect(labelOf({ ...SHOWN, isBlocked: true })).toBe("APP-1 spec, blocked")
    expect(labelOf({ ...SHOWN, stage: null })).toBe("APP-1")
    expect(labelOf({ ...SHOWN, isBlocked: true, isNotMoved: true })).toBe(
        "APP-1 spec, blocked, not moved"
    )
})
