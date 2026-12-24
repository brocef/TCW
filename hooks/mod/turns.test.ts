import { expect, test } from "claude-code/testing"

import { inTurns } from "./turns"

/** Reads that end when they are told to, and how many began. */
function held() {
    const ends: ((value: number) => void)[] = []
    const fails: ((error: Error) => void)[] = []
    const turns = inTurns<number>()
    const ask = () =>
        turns.ask(
            () =>
                new Promise<number>((done, fail) => {
                    ends.push(done)
                    fails.push(fail)
                })
        )
    return { turns, ask, ends, fails }
}

const settle = async () => {
    for (let at = 0; at < 10; at += 1) await Promise.resolve()
}

test("all who ask during a read share the one that follows it", async () => {
    const { ask, ends } = held()
    const first = ask()
    const second = ask()
    const third = ask()
    expect(ends).toHaveLength(1)
    ends[0]?.(1)
    expect(await first).toBe(1)
    await settle()
    expect(ends).toHaveLength(2)
    ends[1]?.(2)
    expect(await Promise.all([second, third])).toEqual([2, 2])
    await settle()
    expect(ends).toHaveLength(2)
})

test("the read to come is the one that follows, then the one under way, then none", async () => {
    const { turns, ask, ends } = held()
    expect(turns.coming()).toBe(null)
    const first = ask()
    expect(turns.coming()).toBe(first)
    const second = ask()
    expect(turns.coming()).toBe(second)
    ends[0]?.(1)
    await settle()
    ends[1]?.(2)
    await second
    await settle()
    expect(turns.coming()).toBe(null)
})

test("a read that breaks off does not hold up the next", async () => {
    const { ask, ends, fails } = held()
    const first = ask().catch(() => "broke off")
    const second = ask()
    fails[0]?.(new Error("no"))
    expect(await first).toBe("broke off")
    await settle()
    ends[1]?.(2)
    expect(await second).toBe(2)
})
