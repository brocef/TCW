import type { On, RenderSurface } from "claude-code"
import type { Engine } from "claude-code/testing"

import type { Reply } from "./testing"
import {
    CHOICE,
    FULL_ITEM,
    LISTED,
    TERMINAL,
    asWritten,
    json,
    machine,
} from "./testing"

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
    root = "/w/app",
    env: Record<string, string> = {}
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
        /** What `tcw work choice` answers, also with `-C <folder>` before it. */
        choice: (_args: string[]): Reply | string | Promise<Reply | string> =>
            json(CHOICE),
    }
    const panes: ({ id: string; title: string } & typeof ON_SCREEN)[] = []
    const beneath = machine(
        on,
        (args) => {
            const [axis, verb] = args[0] === "-C" ? args.slice(2) : args
            if (axis === "work" && verb === "choice") return all.choice(args)
            if (args[0] !== "work") return all.records(args)
            if (args[1] === "list") return all.list()
            return args[1] === "show"
                ? all.show(args.at(-1) ?? "")
                : all.documents
        },
        root,
        env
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
    /** How the pane was asked for, each time. */
    const openings: object[] = []
    on("ui.open", (_, e) => {
        openings.push({ ...e })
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
        asWritten(e.path) === SPEC
            ? { value: "Its words." }
            : { deny: "ENOENT" }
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
    on("prompt.submit", (_, e) =>
        e.text === "Refused."
            ? { drop: "no" }
            : { text: e.text, context: e.context }
    )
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
    on("turn.complete", (_, e) => ({ text: e.answer }))
    /** Ends a turn of the conversation, or of a subagent. */
    const endTurn = async ($: Engine, more: object = {}) => {
        await $.turn.complete({
            answer: "Which do you want?",
            durationMs: 1,
            isAborted: false,
            turnId: "t1",
            reason: "answer",
            ...more,
        } as never)
        await clock.settle()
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
    /**
     * What the pane shows now, from top to bottom, with a field as its label and text. Its
     * width and height, and more, are given as Claude Code gives them.
     */
    const rows = async ($: Engine, more: object = {}) => {
        const { ui } = await drawn($, more)
        const all = await ui.findAll({})
        await ui.unmount()
        return all
            .filter(({ type }) => /^(?:Text|Button|Input|Markdown)$/.test(type))
            .map(({ type, text, props }) =>
                type === "Input"
                    ? `${String(props.label)} ${String(props.value ?? "")}`
                    : text
            )
    }
    /** The field of a list. */
    const field = async ($: Engine, more: object = {}) => {
        const { ui } = await drawn($, more)
        const [found] = await ui.findAll({ type: "Input" })
        await ui.unmount()
        if (found?.key === undefined) throw new Error("no field")
        return { key: found.key, props: found.props }
    }
    /** One element of the pane, by its key. */
    const element = async ($: Engine, key: string, more: object = {}) => {
        const { ui } = await drawn($, more)
        const found = await ui.find({ key })
        await ui.unmount()
        return found
    }
    /** The keys of what the keyboard can go to, in that order. */
    const order = async ($: Engine, more: object = {}) => {
        const { ui } = await drawn($, more)
        const all = await ui.findAll({})
        await ui.unmount()
        return all
            .filter(({ type }) => type === "Button" || type === "Input")
            .map(({ key }) => key)
    }
    const boxes = async ($: Engine, more: object = {}) => {
        const { ui } = await drawn($, more)
        const all = await ui.findAll({ type: "Box" })
        await ui.unmount()
        return all
    }
    /** Moves the keyboard, as Tab does, to the element with this key, or to a list's entry. */
    const tabTo = async ($: Engine, name: string) => {
        const element = (await order($)).find(
            (key) =>
                key === name || /^entry \d+ (.*)$/.exec(key ?? "")?.[1] === name
        )
        if (element === undefined) throw new Error(`no element ${name}`)
        await $.ui.focus({
            component: "Pane",
            requestId: "tcw",
            plugin: "tcw",
            element,
            origin: { kind: "person" },
        } as never)
        await clock.settle()
    }
    /** The empty rows between the keys and what the pane shows. */
    const gapOf = async ($: Engine, more: object = {}) => {
        const { ui } = await drawn($, more)
        const boxes = await ui.findAll({ type: "Box" })
        await ui.unmount()
        return boxes.find(({ props }) => props.paddingTop !== undefined)?.props
            .paddingTop
    }
    /** Presses Enter in the field of a list. */
    const submit = async ($: Engine, value: string) => {
        const { key } = await field($)
        const { ui } = await drawn($)
        await ui.input({ key, text: value, kind: "submit" } as never)
        await ui.unmount()
        await clock.settle()
    }
    /** Presses the button with this label, and waits for all it does if that is asked. */
    const press = async ($: Engine, label: string, isWaitedFor = true) => {
        const { ui } = await drawn($)
        const found = (await ui.findAll({ type: "Button" })).find(
            (one) => one.text.trim() === label
        )
        if (found?.key === undefined) throw new Error(`no button ${label}`)
        const pressed = ui.press({ key: found.key })
        if (isWaitedFor) await pressed
        else await clock.settle()
        await ui.unmount()
        await clock.settle()
    }
    /** Picks a row of the list on screen, as often as `times` says before it is drawn again. */
    const pick = async (
        $: Engine,
        value: string,
        more: object = {},
        times = 1
    ) => {
        const { ui } = await drawn($, more)
        const [found] = await ui.findAll({ type: "Select" })
        if (found?.key === undefined) throw new Error("no list")
        const { key } = found
        await Promise.all(
            Array.from({ length: times }, () => ui.select({ key, value }))
        )
        await ui.unmount()
        await clock.settle()
    }
    const ofWork = (verb: string) =>
        beneath.runs.filter(([axis, one]) => axis === "work" && one === verb)
    const shows = () => ofWork("show").map((args) => args.at(-1))
    const lists = () => ofWork("list").length
    /**
     * Where the mod put the keyboard. A test can answer no `$.ui.scroll`, so that is not
     * noted here.
     */
    const moves: string[] = []
    /** Why the keyboard is not moved, if it is not. */
    const ring: { refusal: string | null } = { refusal: null }
    on("ui.focus", { plugin: "*" }, (_, e) => {
        if (ring.refusal !== null) return { deny: ring.refusal } as never
        moves.push(`keyboard to ${e.element}`)
        return { value: {} } as never
    })
    /** Types a text in the field of a list, which then holds nothing else. */
    const fill = async ($: Engine, value: string) => {
        const { key } = await field($)
        const { ui } = await drawn($)
        await ui.input({ key, text: value, kind: "change" } as never)
        await ui.unmount()
        await clock.settle()
    }
    /** Types a text in the field of a list and presses Enter, both before a new drawing. */
    const paste = async ($: Engine, value: string) => {
        const { key } = await field($)
        const { ui } = await drawn($)
        const typed = ui.input({ key, text: value, kind: "change" } as never)
        const entered = ui.input({ key, text: value, kind: "submit" } as never)
        await Promise.all([typed, entered])
        await ui.unmount()
        await clock.settle()
    }
    return {
        ...beneath,
        /** Each list of items the mod kept; `lists` counts how often it was read. */
        kept: beneath.lists,
        all,
        moves,
        ring,
        fill,
        paste,
        panes,
        closed,
        openings,
        commands,
        start,
        type,
        endTurn,
        pick,
        run,
        spawn,
        areOpen,
        put,
        say,
        text,
        submit,
        rows,
        element,
        field,
        order,
        boxes,
        tabTo,
        gapOf,
        press,
        shows,
        lists,
    }
}
