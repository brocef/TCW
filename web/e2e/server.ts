import { spawn, type ChildProcess } from "node:child_process"

/** How long a server may take to print its address, in milliseconds. Shorter
 * than the time Playwright gives a hook (`timeout` in `playwright.config.ts`):
 * a hook it ends first never stops the server, and loses its error text. */
export const START_LIMIT = 15_000

/** A server the tests started, and how to end it. */
export type TServer = { baseUrl: string; stop: () => Promise<void> }

async function end(child: ChildProcess): Promise<void> {
    if (child.exitCode !== null || child.signalCode !== null) return
    const ended = new Promise<void>((done) => child.once("exit", () => done()))
    child.kill("SIGTERM")
    await ended
}

/** Starts a server and returns the address it prints once it listens, alone
 * on a line of its standard output, as `tcw serve` does. Pass it `--port 0`,
 * which picks a free port: the address then comes from the server started
 * here, and no other program's can be taken for it (TCW-129). Fails with the
 * server's error text when it ends first, and when no address comes in
 * `limit` milliseconds. */
export async function startServer(
    command: string,
    args: string[],
    options: { cwd: string; env?: NodeJS.ProcessEnv; limit?: number }
): Promise<TServer> {
    const child = spawn(command, args, {
        cwd: options.cwd,
        env: options.env,
        stdio: ["ignore", "pipe", "pipe"],
    })
    let printed = ""
    let errors = ""
    child.stderr.on("data", (chunk: Buffer) => {
        errors += chunk.toString()
    })
    const name = [command, ...args].join(" ")
    let timer: NodeJS.Timeout | undefined
    try {
        const baseUrl = await new Promise<string>((found, fail) => {
            child.stdout.on("data", (chunk: Buffer) => {
                printed += chunk.toString()
                const address = /^(http:\/\/127\.0\.0\.1:\d+)\/\r?\n/m.exec(
                    printed
                )
                if (address) found(address[1])
            })
            child.once("error", fail)
            // `close`, not `exit`: all it wrote has been read by then.
            child.once("close", () =>
                fail(
                    new Error(
                        `${name} ended before it printed its address: ${errors.trim()}`
                    )
                )
            )
            const limit = options.limit ?? START_LIMIT
            timer = setTimeout(
                () =>
                    fail(
                        new Error(
                            `${name} printed no address in ${limit} ms: ${errors.trim()}`
                        )
                    ),
                limit
            )
        })
        return { baseUrl, stop: () => end(child) }
    } catch (error) {
        if (child.pid !== undefined) await end(child)
        throw error
    } finally {
        clearTimeout(timer)
    }
}
