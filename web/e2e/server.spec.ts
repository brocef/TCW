import { expect, test } from "@playwright/test"
import { tmpdir } from "node:os"
import { START_LIMIT, startServer } from "./server"

// What the other files' servers rest on (TCW-129), with small Node programs
// in place of `tcw serve`.

const LISTEN =
    'const s = require("node:http").createServer((q, r) => r.end("mine"));' +
    's.listen(0, "127.0.0.1", () => console.log(`http://127.0.0.1:${s.address().port}/`));'

const start = (program: string, limit?: number) =>
    startServer(process.execPath, ["-e", program], { cwd: tmpdir(), limit })

/** Whether the process `pid` still runs. */
function runs(pid: number): boolean {
    try {
        process.kill(pid, 0)
        return true
    } catch {
        return false
    }
}

test("the address is the one the server printed, and stop ends the server", async () => {
    const server = await start(LISTEN)
    expect(await (await fetch(server.baseUrl)).text()).toBe("mine")
    await server.stop()
    await expect(fetch(server.baseUrl)).rejects.toThrow()
    // A second stop has nothing to wait for.
    await server.stop()
})

test("an address in the middle of other text is not taken", async () => {
    await expect(
        start('console.log("see http://127.0.0.1:1/ for help")')
    ).rejects.toThrow(/ended before it printed its address/)
})

test("a server that ends first fails with its own error text", async () => {
    await expect(
        start('console.error("cannot listen on port 1"); process.exitCode = 1')
    ).rejects.toThrow(
        /ended before it printed its address: cannot listen on port 1/
    )
})

test("a server that prints no address fails in time, and is ended", async () => {
    const failure = await start(
        "console.error(String(process.pid)); setInterval(() => {}, 1000)",
        2_000
    ).then(
        () => "",
        (error: Error) => error.message
    )
    const pid = /printed no address in 2000 ms: (\d+)$/.exec(failure)?.[1]
    expect(pid, failure).toBeDefined()
    expect(runs(Number(pid))).toBe(false)
})

test("a server that prints no address is ended before the test that waits for it is", () => {
    // Playwright ends a hook that takes as long as a test may, and what that
    // hook started is then never stopped. Half leaves time for its set-up.
    expect(START_LIMIT).toBeLessThanOrEqual(test.info().timeout / 2)
})

test("a command that is not there fails", async () => {
    await expect(
        startServer("no-such-command-tcw", [], { cwd: tmpdir() })
    ).rejects.toThrow(/ENOENT/)
})
