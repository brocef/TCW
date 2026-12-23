import type { On, RenderSurface } from "claude-code"
import type { Engine } from "claude-code/testing"

import type { Reply } from "./testing"
import { FULL_ITEM, LISTED, TERMINAL, json, machine } from "./testing"

const SPEC = "/w/app/i/spec.md"

const PROPS = {
    title: "TCW",
    isFocused: true,
    bodyColumns: 80,
    placement: "full",
    scroll: { offset: 0, bodyRows: 22 },
    view: {},
} as const

const ON_SCREEN = { isShown: true, isFocused: true, isPlaced: true }

/** A session as `claude agents --json` prints it. */
export type Printed = {
    sessionId?: string
    status?: string
    waitingFor?: string
    state?: string
}

/** An entry that another session wrote, with these differences. */
export function entryOf(more: Record<string, unknown> = {}) {
    return {
        project: "app",
        folder: "/w/app-2",
        item: "app.work/APP-1-orders",
        stage: "spec",
        isBlocked: false,
        openQuestions: 0,
        at: Date.UTC(2026, 0, 5, 11, 0),
        ...more,
    }
}

/**
 * A session in a terminal that can open `/tcw-progress`. `all` says what `tcw` answers and
 * may be changed at any time, and `panes` what is on screen: taking the pane out of it is
 * what closing it does, since a test cannot raise the event of that.
 */
export function viewing(
    on: On,
    surfaces: RenderSurface[] = ["terminal"],
    root = "/w/app"
) {
    const all = {
        list: (): Reply | Promise<Reply> => json(LISTED),
        /** What `tcw taxonomy` and `tcw capabilities` answer. */
        records: (_args: string[]): Reply | Promise<Reply> => ({
            exitCode: 2,
            stderr: "nothing is recorded here",
        }),
        show: (_name: string): Reply | Promise<Reply> => json(FULL_ITEM),
        documents: json({ documents: FULL_ITEM.documents }) as Reply,
    }
    const panes: ({ id: string; title: string } & typeof ON_SCREEN)[] = []
    const beneath = machine(
        on,
        (args) => {
            if (args[0] !== "work") return all.records(args)
            if (args[1] === "list") return all.list()
            return args[1] === "show"
                ? all.show(args.at(-1) ?? "")
                : all.documents
        },
        root
    )
    const { clock, project, claude, store } = beneath
    /** The sessions that are open beside this one. */
    let open: Printed[] = []
    claude.answer = () => json([{ sessionId: "s1", status: "busy" }, ...open])
    const areOpen = (...sessions: Printed[]) => {
        open = sessions
    }
    /** Keeps an entry of another session. */
    const put = (id: string, more: Record<string, unknown> = {}) =>
        store.set(`session:${id}`, entryOf(more))
    project.answer = { stdout: "id: app\n" }
    const closed: string[] = []
    on("ui.open", () => {
        if (panes.length === 0)
            panes.push({ id: "tcw", title: "TCW", ...ON_SCREEN })
        return { value: { isPlaced: true } }
    })
    on("ui.close", (_, e) => {
        closed.push(e.id)
        panes.length = 0
        return { value: undefined }
    })
    on("ui.panes", () => ({ value: panes }))
    on("session.surfaces", () => ({ value: surfaces }))
    on("fs.read", (_, e) =>
        e.path === SPEC ? { value: "Its words." } : { deny: "ENOENT" }
    )
    const commands: string[] = []
    on("command.run", (_, e) => {
        commands.push(e.command)
        return {}
    })
    let spawned = "a1"
    on("agent.spawn", () => ({ model: "m", agentId: spawned }))
    /** Starts a subagent that runs until it is taken out of `agents`. */
    const spawn = async ($: Engine, id: string, description: string) => {
        spawned = id
        await $.agent.spawn({ description, prompt: "x" } as never)
        const agent = { id, description, status: "running" }
        beneath.agents.push(agent)
        return agent
    }
    on("prompt.submit", (_, e) => ({ text: e.text, context: e.context }))
    on("session.end", (_, e) => ({ sessionId: e.sessionId }))

    const start = async ($: Engine) => {
        await $.session.start(TERMINAL)
        await clock.settle()
    }
    /** Runs a slash command, the view's own when none is named. */
    const type = async ($: Engine, command = "tcw-progress", args = "") => {
        const result = await $.command.run({
            command,
            args,
            origin: { kind: "composer" },
            presentation: { isFullscreen: true, columns: 80 },
        } as never)
        await clock.settle()
        return result
    }
    /** Runs a shell command as Claude does. */
    const run = async ($: Engine, command: string, more: object = {}) => {
        await $.tool.call({ tool: "Bash", command, ...more } as never)
        await clock.settle()
    }
    const say = async ($: Engine, more: object = {}) => {
        await $.prompt.submit({
            text: "Go on.",
            origin: { kind: "composer" },
            wait: false,
            ...more,
        } as never)
    }
    const drawn = async ($: Engine, more: object = {}) => {
        const ui = await $.ui.mount({
            plugin: "tcw",
            surface: "terminal",
            viewport: { columns: 80, rows: 24, isFullscreen: true },
            component: "Pane",
            requestId: "tcw",
            props: { ...PROPS, ...more } as never,
        })
        const words = [
            ...(await ui.findAll({ type: "Text" })),
            ...(await ui.findAll({ type: "Button" })),
            ...(await ui.findAll({ type: "Markdown" })),
        ].map((one) => one.text)
        return { ui, words }
    }
    /** What the pane shows now, one text after another. */
    const text = async ($: Engine, more: object = {}) => {
        const { ui, words } = await drawn($, more)
        await ui.unmount()
        return words.join("\n")
    }
    /** The empty rows between the keys and what the pane shows. */
    const gapOf = async ($: Engine, more: object = {}) => {
        const { ui } = await drawn($, more)
        const boxes = await ui.findAll({ type: "Box" })
        await ui.unmount()
        return boxes.find(({ props }) => props.paddingTop !== undefined)?.props
            .paddingTop
    }
    /** Presses the button with this label. */
    const press = async ($: Engine, label: string) => {
        const { ui } = await drawn($)
        const found = (await ui.findAll({ type: "Button" })).find(
            (one) => one.text.trim() === label
        )
        if (found?.key === undefined) throw new Error(`no button ${label}`)
        await ui.press({ key: found.key })
        await ui.unmount()
        await clock.settle()
    }
    const ofWork = (verb: string) =>
        beneath.runs.filter(([axis, one]) => axis === "work" && one === verb)
    const shows = () => ofWork("show").map((args) => args.at(-1))
    const lists = () => ofWork("list").length
    /** The text of the button that a move of the keyboard names, and each scroll. */
    const moves: string[] = []
    on("ui.focus", (_, e) => {
        moves.push(`keyboard to ${e.element}`)
        return {}
    })
    on("ui.scroll", (_, e) => {
        moves.push(`scroll to ${e.offset}`)
        return {}
    })
    /** Types a text in the field with this key, which then holds nothing else. */
    const fill = async ($: Engine, key: string, value: string) => {
        const { ui } = await drawn($)
        await ui.input({ key, text: value, kind: "change" } as never)
        await ui.unmount()
        await clock.settle()
    }
    return {
        ...beneath,
        /** Each list of items the mod kept; `lists` counts how often it was read. */
        kept: beneath.lists,
        all,
        moves,
        fill,
        panes,
        closed,
        commands,
        start,
        type,
        run,
        spawn,
        areOpen,
        put,
        say,
        text,
        gapOf,
        press,
        shows,
        lists,
    }
}
