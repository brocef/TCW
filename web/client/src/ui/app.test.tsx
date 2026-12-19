import {
    act,
    fireEvent,
    render,
    screen,
    waitFor,
    within,
} from "@testing-library/react"
import { vi } from "vitest"
import {
    RouterProvider,
    createMemoryRouter,
    useLocation,
    useNavigate,
} from "react-router"
import { ThemeProvider } from "../theme"
import {
    capability,
    fakeFetch,
    project,
    term,
    workDetail,
    workItem,
} from "../test-fixtures"
import type { TProject } from "../model/types"
import { App } from "./app"

// Radix's Select scrolls its chosen option into view, which jsdom lacks.
window.HTMLElement.prototype.scrollIntoView = vi.fn()

function Where() {
    const navigate = useNavigate()
    return (
        <>
            <output data-testid="where">{useLocation().pathname}</output>
            <output data-testid="search">{useLocation().search}</output>
            <button type="button" onClick={() => void navigate(-1)}>
                Browser back
            </button>
            <button type="button" onClick={() => void navigate(1)}>
                Browser forward
            </button>
        </>
    )
}

/** The app as `main.tsx` mounts it, on a data router, so `useBlocker`
 * works, with `Where` showing the location beside it. */
function renderApp(path: string | string[] = "/work", initialIndex?: number) {
    const router = createMemoryRouter(
        [
            {
                path: "*",
                Component: () => (
                    <>
                        <App />
                        <Where />
                    </>
                ),
            },
        ],
        {
            initialEntries: Array.isArray(path) ? path : [path],
            initialIndex,
        }
    )
    return render(
        <ThemeProvider>
            <RouterProvider router={router} />
        </ThemeProvider>
    )
}

const NO_DECLARATION = [
    /declaration$/,
    200,
    {
        revision: null,
        present: false,
        problem: null,
        capabilities: { new: [], changed: [], removed: [] },
        taxonomy: { new: [], changed: [], removed: [] },
    },
] as [RegExp, number, unknown]

function serve(
    overrides: Partial<TProject> = {},
    extra: Array<[string | RegExp, number, unknown]> = []
) {
    const fetch = fakeFetch([
        NO_DECLARATION,
        ...extra,
        ["/api/project$", 200, project(overrides)],
        [
            "/api/work",
            200,
            {
                items: [workItem("2026-10-01-a", { title: "Alpha" })],
                people: {},
                fallback: false,
            },
        ],
        ["/api/taxonomy$", 200, { terms: [] }],
        ["/api/capabilities$", 200, { capabilities: [] }],
        ["/api/taxonomy?scope=up$", 200, { terms: [] }],
        ["/api/capabilities?scope=up$", 200, { capabilities: [] }],
        // A list asked for under any other scope (TCW-113 Step 15).
        [/^GET \/api\/taxonomy\?/, 200, { terms: [] }],
        [/^GET \/api\/capabilities\?/, 200, { capabilities: [] }],
        ["/api/resolve", 200, {}],
    ])
    globalThis.fetch = fetch as unknown as typeof globalThis.fetch
    return fetch
}

test("renders the established three-axis shell", async () => {
    serve()
    renderApp()
    expect(screen.getByRole("button", { name: "Taxonomy" })).toBeInTheDocument()
    expect(
        screen.getByRole("button", { name: "Capabilities" })
    ).toBeInTheDocument()
    expect(screen.getByRole("button", { name: "Work" })).toBeInTheDocument()
    expect(screen.getByRole("tree", { name: "Objects" })).toBeInTheDocument()
    expect(await screen.findByText("Alpha")).toBeInTheDocument()
})

test.each(["Taxonomy", "Capabilities"])(
    "renders the %s create button above its object list",
    async (axis) => {
        serve()
        renderApp()
        fireEvent.click(screen.getByRole("button", { name: axis }))
        const createButton = await screen.findByRole("button", {
            name: `+ Create ${axis}`,
        })
        const tree = screen.getByRole("tree", { name: "Objects" })
        expect(createButton.compareDocumentPosition(tree)).toBe(
            Node.DOCUMENT_POSITION_FOLLOWING
        )
    }
)

test("places the accessible Settings control immediately after Work", () => {
    serve()
    renderApp()
    const work = screen.getByRole("button", { name: "Work" })
    const settings = screen.getByRole("button", { name: "Settings" })
    expect(work.compareDocumentPosition(settings)).toBe(
        Node.DOCUMENT_POSITION_FOLLOWING
    )
})

test("applies and persists an appearance choice without leaving the shell", async () => {
    serve()
    localStorage.clear()
    renderApp()
    fireEvent.click(screen.getByRole("button", { name: "Settings" }))
    fireEvent.click(await screen.findByRole("radio", { name: "Dark" }))
    expect(localStorage.getItem("tcw.theme")).toBe("dark")
    expect(document.documentElement).toHaveClass("dark")
    expect(screen.getByRole("tree", { name: "Objects" })).toBeInTheDocument()
})

test("shows and applies the accessible filter clear action", () => {
    serve()
    renderApp()
    const filter = screen.getByPlaceholderText("Filter")
    expect(
        screen.queryByRole("button", { name: "Clear filter" })
    ).not.toBeInTheDocument()
    fireEvent.change(filter, { target: { value: "needle" } })
    const clear = screen.getByRole("button", { name: "Clear filter" })
    fireEvent.click(clear)
    expect(filter).toHaveValue("")
    expect(clear).not.toBeInTheDocument()
})

const boardPaths = (fetch: ReturnType<typeof serve>) =>
    fetch.calls
        .map((call) => call.path)
        .filter((path) => /^\/api\/work(\?|$)/.test(path))

test("the board loads with the default query, and a terminal stage loads all", async () => {
    const fetch = serve()
    renderApp()
    await screen.findByText("Alpha")
    expect(boardPaths(fetch)).toEqual(["/api/work"])
    fireEvent.click(screen.getByRole("button", { name: /^Stage/ }))
    fireEvent.click(await screen.findByRole("checkbox", { name: "done" }))
    await waitFor(() => expect(boardPaths(fetch)).toContain("/api/work?all=1"))
})

test("ticking a tag asks the backend for the items carrying it", async () => {
    const fetch = serve()
    renderApp()
    await screen.findByText("Alpha")
    fireEvent.click(screen.getByRole("button", { name: /^Tags/ }))
    fireEvent.click(await screen.findByRole("checkbox", { name: "ui" }))
    await waitFor(() => expect(boardPaths(fetch)).toContain("/api/work?tag=ui"))
})

test("the stage filter offers no stage only when the backend owns records", async () => {
    serve()
    const { unmount } = renderApp()
    await screen.findByText("Alpha")
    fireEvent.click(screen.getByRole("button", { name: /^Stage/ }))
    await screen.findByRole("checkbox", { name: "ask" })
    expect(screen.queryByRole("checkbox", { name: "(no stage)" })).toBeNull()
    unmount()
    serve({ recordOwner: "backend" })
    renderApp()
    await screen.findByText("Alpha")
    fireEvent.click(screen.getByRole("button", { name: /^Stage/ }))
    expect(
        await screen.findByRole("checkbox", { name: "(no stage)" })
    ).toBeInTheDocument()
})

test("a fallback board lists folders under a banner with Retry", async () => {
    const fetch = serve({}, [
        [
            "/api/work",
            200,
            {
                items: [
                    {
                        "full-id": "p.work/2026-10-01-a",
                        owner: "p",
                        path: "/w/2026-10-01-a",
                    },
                ],
                people: {},
                fallback: true,
                unavailable: "Jira is unreachable",
            },
        ],
    ])
    renderApp()
    expect(
        await screen.findByText(
            /The board could not be read: Jira is unreachable/
        )
    ).toBeInTheDocument()
    expect(screen.getByText("stage unavailable")).toBeInTheDocument()
    const before = boardPaths(fetch).length
    fireEvent.click(screen.getByRole("button", { name: "Retry" }))
    await waitFor(() => expect(boardPaths(fetch).length).toBe(before + 1))
})

test("an axis the project does not keep says so", async () => {
    serve({ axes: { work: true, taxonomy: false, capabilities: true } })
    renderApp("/taxonomy")
    expect(
        await screen.findByText("This project keeps no taxonomy.")
    ).toBeInTheDocument()
})

test("a URL naming a Jira key is replaced by the item's folder", async () => {
    serve({}, [
        ["/api/work/X-1$", 200, workDetail("X-1-thing")],
        ["/api/work/X-1-thing$", 200, workDetail("X-1-thing")],
    ])
    renderApp("/work/X-1")
    await waitFor(() =>
        expect(screen.getByTestId("where")).toHaveTextContent("/work/X-1-thing")
    )
    expect(
        await screen.findByRole("heading", { name: "X-1-thing" })
    ).toBeInTheDocument()
})

test("an item is read by its folder and shown read-only", async () => {
    serve({}, [["/api/work/2026-10-01-a$", 200, workDetail("2026-10-01-a")]])
    renderApp()
    fireEvent.click(await screen.findByRole("treeitem", { name: /Alpha/ }))
    expect(await screen.findByText(/^Stage:/)).toBeInTheDocument()
    expect(screen.getByTestId("where")).toHaveTextContent("/work/2026-10-01-a")
})

// What an item blocks is computed from the other items, so it is listed
// and never added from this page.
const blocking = workDetail("2026-10-01-a", {
    item: workItem("2026-10-01-a", { blocks: ["p.work/after"] }),
})

test("in filesystem mode the item's properties and comments are editable", async () => {
    serve({}, [["/api/work/2026-10-01-a$", 200, blocking]])
    renderApp("/work/2026-10-01-a")
    expect(
        await screen.findByRole("button", { name: "Edit" })
    ).toBeInTheDocument()
    expect(
        screen.getByRole("textbox", { name: "New comment" })
    ).toBeInTheDocument()
    expect(screen.queryByRole("combobox", { name: "Blocks (add)" })).toBeNull()
    expect(screen.getByRole("link", { name: "after" })).toBeInTheDocument()
    expect(
        screen.getByRole("button", { name: "+ New item" })
    ).toBeInTheDocument()
    expect(screen.queryByRole("button", { name: "Tickets" })).toBeNull()
})

test("when the backend owns the record only the files are editable", async () => {
    serve({ recordOwner: "backend" }, [
        ["/api/work/2026-10-01-a$", 200, blocking],
    ])
    renderApp("/work/2026-10-01-a")
    expect(await screen.findByText(/^Stage:/)).toBeInTheDocument()
    expect(screen.queryByRole("button", { name: "Edit" })).toBeNull()
    expect(screen.queryByRole("textbox", { name: "New comment" })).toBeNull()
    expect(screen.queryByRole("combobox", { name: "Blocks (add)" })).toBeNull()
    expect(screen.getByRole("link", { name: "after" })).toBeInTheDocument()
    expect(
        within(screen.getByRole("tabpanel")).getByRole("button", {
            name: "Create",
        })
    ).toBeInTheDocument()
    expect(screen.getByRole("button", { name: "Tickets" })).toBeInTheDocument()
})

test("Create asks where the new document goes, then edits it", async () => {
    const fetch = serve({}, [
        ["/api/work/2026-10-01-a$", 200, workDetail("2026-10-01-a")],
        [
            /^POST \/api\/work\/2026-10-01-a\/files$/,
            200,
            { path: "ask/ask.md", template: "" },
        ],
    ])
    renderApp("/work/2026-10-01-a")
    fireEvent.click(
        within(await screen.findByRole("tabpanel")).getByRole("button", {
            name: "Create",
        })
    )
    expect(
        await screen.findByRole("heading", { name: "Create ask/ask.md" })
    ).toBeInTheDocument()
    expect(fetch.calls.find((call) => call.method === "POST")?.body).toEqual({
        stage: "ask",
        kind: "document",
    })
})

test("coming back from a stage file's editor shows that stage's tab", async () => {
    serve({}, [
        ["/api/work/2026-10-01-a$", 200, workDetail("2026-10-01-a")],
        [
            /^POST \/api\/work\/2026-10-01-a\/files$/,
            200,
            { path: "lessons/lessons.md", template: "" },
        ],
    ])
    renderApp("/work/2026-10-01-a")
    // The item is at `ask`; the file edited is another stage's.
    fireEvent.mouseDown(await screen.findByRole("tab", { name: "Lessons" }))
    fireEvent.click(
        within(screen.getByRole("tabpanel")).getByRole("button", {
            name: "Create",
        })
    )
    expect(
        await screen.findByRole("heading", {
            name: "Create lessons/lessons.md",
        })
    ).toBeInTheDocument()
    fireEvent.click(screen.getByRole("button", { name: "Cancel" }))
    expect(await screen.findByRole("tab", { name: "Lessons" })).toHaveAttribute(
        "aria-selected",
        "true"
    )
})

test("browser back and forward bring an item back on its own stage, not the file last edited", async () => {
    serve({}, [
        ["/api/work/2026-10-01-a$", 200, workDetail("2026-10-01-a")],
        [
            /^POST \/api\/work\/2026-10-01-a\/files$/,
            200,
            { path: "lessons/lessons.md", template: "" },
        ],
    ])
    renderApp(["/work", "/work/2026-10-01-a"], 1)
    // The item is at `ask`; the file edited is another stage's, and the page
    // comes back on that file's tab, which shows the stage is remembered.
    fireEvent.mouseDown(await screen.findByRole("tab", { name: "Lessons" }))
    fireEvent.click(
        within(screen.getByRole("tabpanel")).getByRole("button", {
            name: "Create",
        })
    )
    expect(
        await screen.findByRole("heading", {
            name: "Create lessons/lessons.md",
        })
    ).toBeInTheDocument()
    fireEvent.click(screen.getByRole("button", { name: "Cancel" }))
    expect(await screen.findByRole("tab", { name: "Lessons" })).toHaveAttribute(
        "aria-selected",
        "true"
    )
    // Leaving by history and returning by history opens the item on its own
    // stage, as a link in the app does.
    fireEvent.click(screen.getByRole("button", { name: "Browser back" }))
    await waitFor(() =>
        expect(screen.getByTestId("where")).toHaveTextContent(/^\/work$/)
    )
    fireEvent.click(screen.getByRole("button", { name: "Browser forward" }))
    await waitFor(() =>
        expect(screen.getByTestId("where")).toHaveTextContent(
            "/work/2026-10-01-a"
        )
    )
    expect(await screen.findByRole("tab", { name: "Ask" })).toHaveAttribute(
        "aria-selected",
        "true"
    )
    expect(screen.getByRole("tab", { name: "Lessons" })).toHaveAttribute(
        "aria-selected",
        "false"
    )
})

const allPaths = (fetch: ReturnType<typeof serve>) =>
    fetch.calls
        .map((call) => call.path)
        .filter((path) => path.includes("all=1"))

test("unsaved comment text is asked about before a form replaces the page", async () => {
    const fetch = serve({}, [
        ["/api/work/2026-10-01-a$", 200, workDetail("2026-10-01-a")],
        [
            /^POST \/api\/work\/2026-10-01-a\/files$/,
            200,
            { path: "ask/ask.md", template: "" },
        ],
    ])
    const confirm = vi.spyOn(window, "confirm").mockReturnValue(false)
    try {
        renderApp("/work/2026-10-01-a")
        fireEvent.change(
            await screen.findByRole("textbox", { name: "New comment" }),
            { target: { value: "Half a thought" } }
        )
        // Create on a stage file, and Edit on the properties, both ask.
        fireEvent.click(
            within(screen.getByRole("tabpanel")).getByRole("button", {
                name: "Create",
            })
        )
        fireEvent.click(screen.getByRole("button", { name: "Edit" }))
        expect(confirm).toHaveBeenCalledTimes(2)
        expect(fetch.calls.some((call) => call.method === "POST")).toBe(false)
        expect(
            screen.getByRole("textbox", { name: "New comment" })
        ).toHaveValue("Half a thought")
        // Agreeing to leave opens the form.
        confirm.mockReturnValue(true)
        fireEvent.click(screen.getByRole("button", { name: "Edit" }))
        expect(
            await screen.findByRole("combobox", { name: "Parent" })
        ).toBeInTheDocument()
    } finally {
        confirm.mockRestore()
    }
})

test("browser back with unsaved work, refused, stays and keeps history", async () => {
    serve({}, [["/api/work/2026-10-01-a$", 200, workDetail("2026-10-01-a")]])
    const confirm = vi.spyOn(window, "confirm").mockReturnValue(false)
    try {
        renderApp(["/work", "/work/2026-10-01-a"], 1)
        fireEvent.change(
            await screen.findByRole("textbox", { name: "New comment" }),
            { target: { value: "Half a thought" } }
        )
        fireEvent.click(screen.getByRole("button", { name: "Browser back" }))
        await waitFor(() => expect(confirm).toHaveBeenCalledTimes(1))
        expect(screen.getByTestId("where")).toHaveTextContent(
            "/work/2026-10-01-a"
        )
        expect(
            screen.getByRole("textbox", { name: "New comment" })
        ).toHaveValue("Half a thought")
        // History is as it was: going back again asks again.
        fireEvent.click(screen.getByRole("button", { name: "Browser back" }))
        await waitFor(() => expect(confirm).toHaveBeenCalledTimes(2))
        expect(screen.getByTestId("where")).toHaveTextContent(
            "/work/2026-10-01-a"
        )
    } finally {
        confirm.mockRestore()
    }
})

test("browser back with unsaved work, accepted, goes back", async () => {
    serve({}, [["/api/work/2026-10-01-a$", 200, workDetail("2026-10-01-a")]])
    const confirm = vi.spyOn(window, "confirm").mockReturnValue(true)
    try {
        renderApp(["/work", "/work/2026-10-01-a"], 1)
        fireEvent.change(
            await screen.findByRole("textbox", { name: "New comment" }),
            { target: { value: "Half a thought" } }
        )
        fireEvent.click(screen.getByRole("button", { name: "Browser back" }))
        await waitFor(() =>
            expect(screen.getByTestId("where").textContent).toBe("/work")
        )
        expect(confirm).toHaveBeenCalledTimes(1)
        expect(
            screen.queryByRole("textbox", { name: "New comment" })
        ).toBeNull()
    } finally {
        confirm.mockRestore()
    }
})

test("a saved new item opens its page without asking about unsaved changes", async () => {
    serve({}, [
        [/^POST \/api\/work$/, 201, { "full-id": "p.work/2026-10-02-new" }],
        ["/api/work/2026-10-02-new$", 200, workDetail("2026-10-02-new")],
    ])
    const confirm = vi.spyOn(window, "confirm").mockReturnValue(false)
    try {
        renderApp("/work")
        fireEvent.click(
            await screen.findByRole("button", { name: "+ New item" })
        )
        fireEvent.change(screen.getByRole("textbox", { name: "Title" }), {
            target: { value: "New" },
        })
        fireEvent.click(screen.getByRole("button", { name: "Save" }))
        await waitFor(() =>
            expect(screen.getByTestId("where")).toHaveTextContent(
                "/work/2026-10-02-new"
            )
        )
        expect(confirm).not.toHaveBeenCalled()
        await screen.findAllByRole("tab")
        expect(screen.queryByText("Saved with validation issues")).toBeNull()
    } finally {
        confirm.mockRestore()
    }
})

test("a new item's page shows the warnings its create answered with", async () => {
    serve({}, [
        [
            /^POST \/api\/work$/,
            201,
            {
                "full-id": "p.work/2026-10-02-new",
                warnings: [
                    "the parent is not checked",
                    {
                        severity: "warning",
                        where: "parent",
                        message: "q.work/2026-01-01-x: Jira shows no link",
                    },
                ],
            },
        ],
        ["/api/work/2026-10-02-new$", 200, workDetail("2026-10-02-new")],
    ])
    renderApp("/work")
    fireEvent.click(await screen.findByRole("button", { name: "+ New item" }))
    fireEvent.change(screen.getByRole("textbox", { name: "Title" }), {
        target: { value: "New" },
    })
    fireEvent.click(screen.getByRole("button", { name: "Save" }))
    await waitFor(() =>
        expect(screen.getByTestId("where")).toHaveTextContent(
            "/work/2026-10-02-new"
        )
    )
    // Checked after the move, on the new item's page.
    await screen.findAllByRole("tab")
    const box = screen
        .getAllByRole("alert")
        .find((alert) =>
            alert.textContent?.includes("Saved with validation issues")
        )
    expect(box).toBeDefined()
    const lines = within(box as HTMLElement)
        .getAllByRole("listitem")
        .map((item) => item.textContent)
    expect(lines).toEqual([
        "the parent is not checked",
        "warning: parent: q.work/2026-01-01-x: Jira shows no link",
    ])
})

// -- the warnings box belongs to the page saved (TCW-219) --------------------

const SAVED_WITH_ISSUES = "Saved with validation issues"

function warningBox() {
    return (
        screen
            .queryAllByRole("alert")
            .find((alert) => alert.textContent?.includes(SAVED_WITH_ISSUES)) ??
        null
    )
}

/** A new item created with a warning, left on its page with the box. */
async function createWithAWarning() {
    serve({}, [
        [
            /^POST \/api\/work$/,
            201,
            {
                "full-id": "p.work/2026-10-02-new",
                warnings: ["the parent is not checked"],
            },
        ],
        ["/api/work/2026-10-02-new$", 200, workDetail("2026-10-02-new")],
        ["/api/work/2026-10-01-a$", 200, workDetail("2026-10-01-a")],
    ])
    renderApp("/work")
    fireEvent.click(await screen.findByRole("button", { name: "+ New item" }))
    fireEvent.change(screen.getByRole("textbox", { name: "Title" }), {
        target: { value: "New" },
    })
    fireEvent.click(screen.getByRole("button", { name: "Save" }))
    await waitFor(() =>
        expect(screen.getByTestId("where")).toHaveTextContent(
            "/work/2026-10-02-new"
        )
    )
    await screen.findAllByRole("tab")
    expect(warningBox()).not.toBeNull()
}

test("TCW-219 AC 2: a create's warnings are gone once another item is clicked", async () => {
    await createWithAWarning()
    fireEvent.click(screen.getByRole("treeitem", { name: /Alpha/ }))
    await waitFor(() =>
        expect(screen.getByTestId("where")).toHaveTextContent(
            "/work/2026-10-01-a"
        )
    )
    await screen.findAllByRole("tab")
    expect(warningBox()).toBeNull()
})

test("TCW-219 AC 4: a create's warnings are gone after the browser's back button", async () => {
    await createWithAWarning()
    fireEvent.click(screen.getByRole("button", { name: "Browser back" }))
    await waitFor(() =>
        expect(screen.getByTestId("where").textContent).toBe("/work")
    )
    expect(warningBox()).toBeNull()
})

test("TCW-219 AC 3: a save's warnings show on its page and go with a tab", async () => {
    const record = term("invoice", { name: "Invoice", kind: "Vocabulary" })
    const detail = { term: record, coreRevision: "r1" }
    serve({}, [
        [/^GET \/api\/taxonomy\/invoice$/, 200, detail],
        [
            /^PATCH \/api\/taxonomy\/invoice$/,
            200,
            { ...detail, warnings: ["a link does not resolve"] },
        ],
        ["/api/taxonomy$", 200, { terms: [record] }],
    ])
    renderApp("/taxonomy/invoice")
    fireEvent.click(await screen.findByRole("button", { name: "Edit" }))
    fireEvent.click(screen.getByRole("button", { name: "Save" }))
    await waitFor(() => expect(warningBox()).not.toBeNull())
    expect(screen.getByTestId("where")).toHaveTextContent("/taxonomy/invoice")
    fireEvent.click(screen.getByRole("button", { name: "Capabilities" }))
    await waitFor(() =>
        expect(screen.getByTestId("where").textContent).toBe("/capabilities")
    )
    expect(warningBox()).toBeNull()
})

test("TCW-219: opening a record's form again drops the last save's warnings", async () => {
    // As opening a work item's form does (`enterWorkMode`).
    const record = term("invoice", { name: "Invoice", kind: "Vocabulary" })
    const detail = { term: record, coreRevision: "r1" }
    serve({}, [
        [/^GET \/api\/taxonomy\/invoice$/, 200, detail],
        [
            /^PATCH \/api\/taxonomy\/invoice$/,
            200,
            { ...detail, warnings: ["a link does not resolve"] },
        ],
        ["/api/taxonomy$", 200, { terms: [record] }],
    ])
    renderApp("/taxonomy/invoice")
    fireEvent.click(await screen.findByRole("button", { name: "Edit" }))
    fireEvent.click(screen.getByRole("button", { name: "Save" }))
    await waitFor(() => expect(warningBox()).not.toBeNull())
    fireEvent.click(await screen.findByRole("button", { name: "Edit" }))
    expect(warningBox()).toBeNull()
})

test("staying put when the filter asks keeps the filter and the unsaved work", async () => {
    serve({}, [["/api/work/2026-10-01-a$", 200, workDetail("2026-10-01-a")]])
    const confirm = vi.spyOn(window, "confirm").mockReturnValue(false)
    try {
        renderApp("/work/2026-10-01-a")
        fireEvent.change(
            await screen.findByRole("textbox", { name: "New comment" }),
            { target: { value: "Half a thought" } }
        )
        const filter = screen.getByPlaceholderText("Filter")
        fireEvent.change(filter, { target: { value: "z" } })
        expect(confirm).toHaveBeenCalledTimes(1)
        expect(filter).toHaveValue("")
        expect(screen.getByTestId("where")).toHaveTextContent(
            "/work/2026-10-01-a"
        )
        // The comment is still unsaved work: the next way off the page asks.
        fireEvent.click(screen.getByRole("button", { name: "Edit" }))
        expect(confirm).toHaveBeenCalledTimes(2)
        expect(
            screen.getByRole("textbox", { name: "New comment" })
        ).toHaveValue("Half a thought")
    } finally {
        confirm.mockRestore()
    }
})

test("what an adopt hook failed with does not follow the browser back", async () => {
    serve({ recordOwner: "backend" }, [
        [
            "/api/tickets$",
            200,
            {
                tickets: [
                    {
                        key: "X-1",
                        summary: "Please",
                        status: "Inbox",
                        created: "2026-10-01",
                        reporter: "Ann",
                        url: "https://tracker.example/browse/X-1",
                        description: null,
                    },
                ],
                query: "q",
            },
        ],
        [
            /^POST \/api\/tickets/,
            201,
            {
                "full-id": "p.work/X-1-please",
                code: 6,
                problem: "request post hook failed",
            },
        ],
        ["/api/work/X-1-please$", 200, workDetail("X-1-please")],
    ])
    renderApp("/work")
    fireEvent.click(await screen.findByRole("button", { name: "Tickets" }))
    fireEvent.click(await screen.findByRole("button", { name: "Adopt" }))
    expect(
        await screen.findByText("request post hook failed")
    ).toBeInTheDocument()
    await waitFor(() =>
        expect(screen.getByTestId("where")).toHaveTextContent(
            "/work/X-1-please"
        )
    )
    fireEvent.click(screen.getByRole("button", { name: "Browser back" }))
    await waitFor(() =>
        expect(screen.getByTestId("where")).toHaveTextContent(/^\/work$/)
    )
    expect(
        screen.queryByText("request post hook failed")
    ).not.toBeInTheDocument()
})

test("an unsaved declaration draft is asked about before a stage file opens", async () => {
    serve({}, [
        ["/api/work/2026-10-01-a$", 200, workDetail("2026-10-01-a")],
        [
            /^POST \/api\/work\/2026-10-01-a\/files$/,
            200,
            { path: "ask/ask.md", template: "" },
        ],
    ])
    const confirm = vi.spyOn(window, "confirm").mockReturnValue(false)
    try {
        renderApp("/work/2026-10-01-a")
        const section = await screen.findByRole("region", {
            name: "Declaration",
        })
        fireEvent.click(
            await within(section).findByRole("button", { name: "Create" })
        )
        const added = within(section).getByRole("combobox", {
            name: "Capabilities: new",
        })
        fireEvent.change(added, { target: { value: "web/x" } })
        fireEvent.keyDown(added, { key: "Enter" })
        fireEvent.click(
            within(screen.getByRole("tabpanel")).getByRole("button", {
                name: "Create",
            })
        )
        expect(confirm).toHaveBeenCalledTimes(1)
        expect(within(section).getByText("web/x")).toBeInTheDocument()
    } finally {
        confirm.mockRestore()
    }
})

test("every item is read once for an item page, not again on a board reload", async () => {
    const fetch = serve({}, [
        ["/api/work/2026-10-01-a$", 200, workDetail("2026-10-01-a")],
    ])
    renderApp("/work/2026-10-01-a")
    await screen.findByRole("textbox", { name: "New comment" })
    await waitFor(() => expect(allPaths(fetch)).toHaveLength(1))
    fireEvent.click(screen.getByRole("button", { name: /^Tags/ }))
    fireEvent.click(await screen.findByRole("checkbox", { name: "ui" }))
    await waitFor(() => expect(boardPaths(fetch)).toContain("/api/work?tag=ui"))
    expect(allPaths(fetch)).toHaveLength(1)
})

test("the tickets view reads no list of every item, and an adopt's failed hook is shown", async () => {
    const fetch = serve({ recordOwner: "backend" }, [
        [
            "/api/tickets$",
            200,
            {
                tickets: [
                    {
                        key: "X-1",
                        summary: "Please",
                        status: "Inbox",
                        created: "",
                        reporter: "",
                        url: "https://t.example/browse/X-1",
                        description: null,
                    },
                ],
                query: "q",
            },
        ],
        [
            /^POST \/api\/tickets\/X-1\/adopt$/,
            201,
            {
                "full-id": "p.work/X-1-please",
                code: 6,
                problem:
                    "adopted X-1 as p.work/X-1-please, but request post hook failed: exit 1",
            },
        ],
        ["/api/work/X-1-please$", 200, workDetail("X-1-please")],
    ])
    renderApp()
    await screen.findByText("Alpha")
    fireEvent.click(screen.getByRole("button", { name: "Tickets" }))
    fireEvent.click(await screen.findByRole("button", { name: "Adopt" }))
    expect(
        await screen.findByText(/but request post hook failed: exit 1/)
    ).toBeInTheDocument()
    await waitFor(() =>
        expect(screen.getByTestId("where")).toHaveTextContent(
            "/work/X-1-please"
        )
    )
    expect(
        screen.getByText(/but request post hook failed: exit 1/)
    ).toBeVisible()
    // Neither the tickets view nor a page whose record the backend keeps
    // offers items, so the full list is never read.
    expect(allPaths(fetch)).toHaveLength(0)
})

describe("tags a parent that is not here may set", () => {
    const why =
        "'p' inherits its configuration (work.tags) from project 'core', which is not on this machine"
    const withheld = { tags: { unavailable: why } }

    test("the Tags filter says the tags could not be read, and why", async () => {
        serve(withheld)
        renderApp()
        await screen.findByText("Alpha")
        fireEvent.click(screen.getByRole("button", { name: /^Tags/ }))
        expect(
            await screen.findByText(`could not be read: ${why}`)
        ).toBeInTheDocument()
        expect(screen.queryByText("none available")).toBeNull()
    })

    test("+ New item and Edit open their forms, with the reason for the tags", async () => {
        serve(withheld, [
            ["/api/work/2026-10-01-a$", 200, workDetail("2026-10-01-a")],
        ])
        renderApp("/work/2026-10-01-a")
        fireEvent.click(await screen.findByRole("button", { name: "Edit" }))
        expect(
            await screen.findByRole("heading", { name: /^Edit / })
        ).toBeInTheDocument()
        expect(
            screen.getByText((text) => text.endsWith(`read: ${why}`))
        ).toBeInTheDocument()
        fireEvent.click(screen.getByRole("button", { name: "Cancel" }))
        fireEvent.click(screen.getByRole("button", { name: "+ New item" }))
        expect(
            await screen.findByRole("textbox", { name: "Title" })
        ).toBeInTheDocument()
        expect(
            screen.getByText((text) => text.endsWith(`read: ${why}`))
        ).toBeInTheDocument()
    })
})

// -- the capability editor edits the declared description (TCW-112 AC 44) ----

function serveCapability(declaredDescription: string | null, body: string) {
    const record = capability("x", {
        name: "X",
        status: "Supported",
        fields: { Status: "Supported" },
        body,
        overrides: "core.capabilities/x",
    })
    const detail = {
        capability: record,
        coreRevision: "r1",
        declaredDescription,
    }
    return serve({}, [
        [/^GET \/api\/capabilities\/x$/, 200, detail],
        [/^PATCH \/api\/capabilities\/x$/, 200, detail],
        ["/api/capabilities$", 200, { capabilities: [record] }],
    ])
}

async function openEditor() {
    renderApp("/capabilities/x")
    fireEvent.click(await screen.findByRole("button", { name: "Edit" }))
    return screen.getByPlaceholderText("Write Markdown...")
}

function patches(fetch: ReturnType<typeof serve>) {
    return fetch.calls.filter((call) => call.method === "PATCH")
}

test("the body field holds the declared description, with a note, and a field-only save sends no body", async () => {
    const fetch = serveCapability("Mine.", "Attached.\n\nMine.")
    expect(await openEditor()).toHaveValue("Mine.")
    expect(
        screen.getByText(
            /also holds attached documents or an inherited description/
        )
    ).toBeInTheDocument()
    fireEvent.click(screen.getByRole("button", { name: "Save" }))
    await waitFor(() => expect(patches(fetch)).toHaveLength(1))
    expect(patches(fetch)[0].body).not.toHaveProperty("body")
})

test("a detail declaring no description opens an empty body field", async () => {
    serveCapability(null, "Core body")
    expect(await openEditor()).toHaveValue("")
})

test("a save after editing the body sends the field's text as body", async () => {
    const fetch = serveCapability("Mine.", "Mine.")
    fireEvent.change(await openEditor(), { target: { value: "Changed." } })
    fireEvent.click(screen.getByRole("button", { name: "Save" }))
    await waitFor(() => expect(patches(fetch)).toHaveLength(1))
    expect(patches(fetch)[0].body).toMatchObject({ body: "Changed." })
})

test("a detail whose body is its declared description shows no note", async () => {
    serveCapability("Mine.", "Mine.")
    await openEditor()
    expect(
        screen.queryByText(
            /also holds attached documents or an inherited description/
        )
    ).toBeNull()
})

// -- the pickers ask for the served project's view (TCW-113 plan choice 15) --

test("the Subject picker offers an inherited term the list does not show", async () => {
    const record = capability("x", {
        name: "X",
        status: "Supported",
        fields: { Status: "Supported" },
        body: "",
    })
    const detail = { capability: record, coreRevision: "r1" }
    const inherited = term(
        "money",
        { name: "Money", kind: "Vocabulary" },
        "core"
    )
    const fetch = serve({}, [
        [/^GET \/api\/capabilities\/x$/, 200, detail],
        ["/api/capabilities$", 200, { capabilities: [record] }],
        ["/api/taxonomy?scope=up$", 200, { terms: [inherited] }],
    ])
    renderApp("/capabilities/x")
    fireEvent.click(await screen.findByRole("button", { name: "Edit" }))
    const subject = await screen.findByRole("combobox", { name: "Subject" })
    fireEvent.focus(subject)
    fireEvent.change(subject, { target: { value: "Mon" } })
    // Each option's name and identifier, the typed text highlighted apart.
    await waitFor(() =>
        expect(
            Array.from(document.querySelectorAll('[role="option"]')).map(
                (option) => option.textContent
            )
        ).toEqual(["Moneycore.taxonomy/money"])
    )
    const lists = fetch.calls.map((call) => call.path)
    expect(lists).toContain("/api/taxonomy")
    expect(lists).toContain("/api/taxonomy?scope=up")
})

// -- the scope control and the project filter (TCW-113 Design 6.6) ----------

const FAMILY = {
    own: ["p"],
    up: ["core", "p"],
    down: ["p", "desktop"],
    all: ["core", "p", "desktop"],
}

const listPaths = (fetch: ReturnType<typeof serve>) =>
    fetch.calls
        .map((call) => call.path)
        .filter((path) =>
            /^\/api\/(work|taxonomy|capabilities)(\?|$)/.test(path)
        )

test("choosing down asks for the three lists with scope=down and puts it in the URL", async () => {
    const fetch = serve({ scopes: FAMILY })
    renderApp()
    await screen.findByText("Alpha")
    fireEvent.click(screen.getByRole("combobox", { name: "Scope" }))
    fireEvent.click(await screen.findByRole("option", { name: /^down/ }))
    await waitFor(() =>
        expect(screen.getByTestId("search")).toHaveTextContent("?scope=down")
    )
    await waitFor(() => {
        const paths = listPaths(fetch)
        expect(paths).toContain("/api/work?scope=down")
        expect(paths).toContain("/api/taxonomy?scope=down")
        expect(paths).toContain("/api/capabilities?scope=down")
    })
    // Navigating keeps the scope in the URL.
    fireEvent.click(screen.getByRole("button", { name: "Taxonomy" }))
    await waitFor(() =>
        expect(screen.getByTestId("where")).toHaveTextContent("/taxonomy")
    )
    expect(screen.getByTestId("search")).toHaveTextContent("?scope=down")
})

test("a list read the scope has moved past does not replace the newer one", async () => {
    const fake = serve({ scopes: FAMILY }, [
        [
            "/api/taxonomy$",
            200,
            { terms: [term("old", { name: "Old term", kind: "Vocabulary" })] },
        ],
        [
            /^GET \/api\/taxonomy\?scope=down$/,
            200,
            { terms: [term("new", { name: "New term", kind: "Vocabulary" })] },
        ],
    ])
    // The first read, under the default scope, answers only when released,
    // after the read the scope change starts.
    let release = () => {}
    const held = new Promise<void>((resolve) => {
        release = resolve
    })
    globalThis.fetch = (async (input: unknown, init?: RequestInit) => {
        if (String(input) === "/api/taxonomy") await held
        return (fake as unknown as typeof globalThis.fetch)(
            input as RequestInfo,
            init
        )
    }) as unknown as typeof globalThis.fetch
    renderApp("/taxonomy")
    fireEvent.click(await screen.findByRole("combobox", { name: "Scope" }))
    fireEvent.click(await screen.findByRole("option", { name: /^down/ }))
    expect(await screen.findByText(/New term/)).toBeInTheDocument()
    release()
    await act(async () => {
        await held
        await new Promise((resolve) => setTimeout(resolve, 0))
    })
    expect(screen.getByText(/New term/)).toBeInTheDocument()
    expect(screen.queryByText(/Old term/)).toBeNull()
})

test("a link naming a scope and a project asks with both", async () => {
    const fetch = serve({ scopes: FAMILY })
    renderApp("/work?scope=down&project=desktop")
    await waitFor(() => {
        const paths = listPaths(fetch)
        expect(paths).toContain("/api/work?scope=down&project=desktop")
        expect(paths).toContain("/api/taxonomy?scope=down&project=desktop")
        expect(paths).toContain("/api/capabilities?scope=down&project=desktop")
    })
    expect(screen.getByRole("combobox", { name: "Project" })).toHaveTextContent(
        "desktop"
    )
})

test("the scope control is not shown for a project with no family", async () => {
    serve()
    renderApp()
    await screen.findByText("Alpha")
    expect(screen.queryByRole("combobox", { name: "Scope" })).toBeNull()
})

test.each(["own", "down"])(
    "under %s the pickers offer the inherited term and no descendant's",
    async (scope) => {
        const record = capability("x", {
            name: "X",
            status: "Supported",
            fields: { Status: "Supported" },
            body: "",
        })
        const inherited = term(
            "money",
            { name: "Money", kind: "Vocabulary" },
            "core"
        )
        const below = term(
            "monitor",
            { name: "Monitor", kind: "Vocabulary" },
            "desktop"
        )
        const fetch = serve({ scopes: FAMILY }, [
            [
                /^GET \/api\/capabilities\/x(\?|$)/,
                200,
                { capability: record, coreRevision: "r1" },
            ],
            ["/api/capabilities$", 200, { capabilities: [record] }],
            ["/api/capabilities?scope=down$", 200, { capabilities: [record] }],
            ["/api/taxonomy?scope=up$", 200, { terms: [inherited] }],
            ["/api/taxonomy?scope=down$", 200, { terms: [below] }],
            [
                /^GET \/api\/work\?all=1$/,
                200,
                { items: [], people: {}, fallback: false },
            ],
        ])
        renderApp(
            scope === "own" ? "/capabilities/x" : "/capabilities/x?scope=down"
        )
        fireEvent.click(await screen.findByRole("button", { name: "Edit" }))
        const subject = await screen.findByRole("combobox", { name: "Subject" })
        fireEvent.focus(subject)
        fireEvent.change(subject, { target: { value: "Mon" } })
        await waitFor(() =>
            expect(
                Array.from(document.querySelectorAll('[role="option"]')).map(
                    (option) => option.textContent
                )
            ).toEqual(["Moneycore.taxonomy/money"])
        )
        const paths = fetch.calls.map((call) => call.path)
        expect(paths).toContain("/api/taxonomy?scope=up")
        expect(paths).toContain("/api/capabilities?scope=up")
        // Every item, for the item pickers, is asked for with no scope.
        for (const path of paths.filter((path) => path.includes("all=1")))
            expect(path).toBe("/api/work?all=1")
    }
)

// -- another project's object, unavailable projects (TCW-113 Design 6.7, 6.8) -

test("another project's work item page offers no control that writes", async () => {
    const theirs = workDetail("2026-10-01-d", {
        item: workItem("2026-10-01-d", {
            "full-id": "desktop.work/2026-10-01-d",
            owner: "desktop",
        }),
    })
    const fetch = serve({ scopes: FAMILY }, [
        [/^GET \/api\/work\/desktop\.work%2F2026-10-01-d(\?|$)/, 200, theirs],
        [
            /^GET \/api\/work\/desktop\.work%2F2026-10-01-d\/declaration/,
            200,
            {
                revision: "r",
                present: true,
                problem: null,
                capabilities: { new: [], changed: [], removed: [] },
                taxonomy: { new: [], changed: [], removed: [] },
            },
        ],
    ])
    renderApp("/work/desktop.work/2026-10-01-d")
    expect(await screen.findByText(/^Stage:/)).toBeInTheDocument()
    expect(screen.getByText("owned by desktop")).toBeInTheDocument()
    expect(screen.queryByRole("button", { name: "Edit" })).toBeNull()
    expect(screen.queryByRole("textbox", { name: "New comment" })).toBeNull()
    const panel = screen.getByRole("tabpanel")
    expect(within(panel).queryByRole("button", { name: "Create" })).toBeNull()
    expect(within(panel).queryByRole("button", { name: "Edit" })).toBeNull()
    const declaration = await screen.findByRole("region", {
        name: "Declaration",
    })
    expect(within(declaration).queryByRole("button")).toBeNull()
    // The page stays at the full identifier, and reads from the owner.
    expect(screen.getByTestId("where")).toHaveTextContent(
        "/work/desktop.work/2026-10-01-d"
    )
    expect(fetch.calls.map((call) => call.path)).toContain(
        "/api/work/desktop.work%2F2026-10-01-d/declaration"
    )
})

test("an unavailable project's notice gives its reason", async () => {
    const reason =
        "project 'mobile' is not on this machine; fetch it with tcw project provision mobile"
    serve({ scopes: FAMILY }, [
        [
            /^GET \/api\/work\?scope=down/,
            200,
            {
                items: [workItem("2026-10-01-a", { title: "Alpha" })],
                people: {},
                fallback: false,
                projects: [
                    { id: "p", relation: "current" },
                    {
                        id: "mobile",
                        relation: "descendant",
                        unavailable: reason,
                    },
                ],
            },
        ],
    ])
    renderApp("/work?scope=down")
    const notice = await screen.findByText(/Project mobile could not be read/)
    expect(notice).toHaveTextContent("tcw project provision mobile")
    expect(
        screen.getAllByText(
            /could not be read, so its work items are not listed/
        )
    ).toHaveLength(1)
})

test("with one project chosen the board says what another leaves out", async () => {
    // Design 1.8, 3.3: the kept items' children and blocks count every
    // covered project, so an unavailable one the filter leaves out is named
    // for those, not as if its items were missing from the list.
    serve({ scopes: FAMILY }, [
        [
            /^GET \/api\/work\?scope=down&project=desktop/,
            200,
            {
                items: [],
                people: {},
                fallback: false,
                projects: [
                    { id: "p", relation: "current" },
                    { id: "desktop", relation: "descendant" },
                    {
                        id: "mobile",
                        relation: "descendant",
                        unavailable: "not on this machine",
                    },
                ],
            },
        ],
    ])
    renderApp("/work?scope=down&project=desktop")
    expect(
        await screen.findByText(/Project mobile could not be read/)
    ).toHaveTextContent(
        "Project mobile could not be read, so its items are not counted in children and blocks: not on this machine"
    )
})

test("with one project chosen no capability row shows a summary", async () => {
    serve({ scopes: FAMILY }, [
        [
            "/api/capabilities?scope=down&project=desktop$",
            200,
            {
                capabilities: [
                    capability(
                        "abc",
                        { name: "Abc", status: "Supported" },
                        "desktop"
                    ),
                ],
            },
        ],
    ])
    renderApp("/capabilities?scope=down&project=desktop")
    expect(await screen.findByText("Abc")).toBeInTheDocument()
    expect(screen.queryByText(/\(1\)/)).toBeNull()
})

// -- a detail request and the project filter (TCW-113 Design 2.3, 6.2) ------

test.each([
    [
        "another project's item, the filter naming a third",
        "/work/desktop.work/2026-10-01-d?scope=all&project=core",
        "/api/work/desktop.work%2F2026-10-01-d?scope=all",
    ],
    [
        "the served project's item, the filter naming another",
        "/work/2026-10-01-d?scope=down&project=desktop",
        "/api/work/2026-10-01-d?scope=down",
    ],
    [
        "the filter naming the item's own project",
        "/work/desktop.work/2026-10-01-d?scope=down&project=desktop",
        "/api/work/desktop.work%2F2026-10-01-d?scope=down&project=desktop",
    ],
])(
    "a followed link to %s asks for its item with no other project",
    async (_, page, asked) => {
        const fetch = serve({ scopes: FAMILY }, [
            [
                /^GET \/api\/work\/(desktop\.work%2F)?2026-10-01-d\?/,
                200,
                workDetail("2026-10-01-d"),
            ],
        ])
        renderApp(page)
        await waitFor(() => {
            const paths = fetch.calls.map((call) => call.path)
            expect(paths).toContain(asked)
        })
        const details = fetch.calls
            .map((call) => call.path)
            .filter((path) => /^\/api\/work\/[^?]*2026-10-01-d\?/.test(path))
        expect(details.every((path) => path === asked)).toBe(true)
    }
)

// -- another project's term or capability, not a row (TCW-113 Design 6.9) ---

const ABC_DOWN = {
    capabilities: [
        capability("abc", {
            name: "Abc",
            status: "Missing",
            statuses: [
                {
                    status: "Missing",
                    project: "p",
                    inherited: false,
                    "full-id": "p.capabilities/abc",
                },
                {
                    status: "Supported",
                    project: "desktop",
                    inherited: false,
                    "full-id": "desktop.capabilities/abc",
                },
            ],
            "overridden-by": ["desktop.capabilities/abc"],
        }),
    ],
    projects: [
        { id: "p", relation: "current" },
        { id: "desktop", relation: "descendant" },
    ],
}

const DESKTOP_ABC = {
    capability: capability(
        "abc",
        { name: "Desktop Abc", status: "Supported", body: "" },
        "desktop"
    ),
    coreRevision: "r1",
}

test("a status line's link to another project's override opens its page", async () => {
    const fetch = serve({ scopes: FAMILY }, [
        [
            /^GET \/api\/capabilities\/abc\?scope=down$/,
            200,
            {
                capability: ABC_DOWN.capabilities[0],
                coreRevision: "r1",
            },
        ],
        [
            /^GET \/api\/capabilities\/desktop\.capabilities%2Fabc\?scope=down$/,
            200,
            DESKTOP_ABC,
        ],
        ["/api/capabilities?scope=down$", 200, ABC_DOWN],
    ])
    renderApp("/capabilities/abc?scope=down")
    const lines = await screen.findByRole("region", {
        name: "Status by project",
    })
    fireEvent.click(within(lines).getByRole("link", { name: "desktop" }))
    expect(await screen.findByText("owned by desktop")).toBeInTheDocument()
    expect(screen.getByTestId("where")).toHaveTextContent(
        "/capabilities/desktop.capabilities/abc"
    )
    expect(fetch.calls.map((call) => call.path)).toContain(
        "/api/capabilities/desktop.capabilities%2Fabc?scope=down"
    )
})

test.each([
    [
        "capabilities",
        "/capabilities/desktop.capabilities/abc?scope=down",
        /^GET \/api\/capabilities\/desktop\.capabilities%2Fabc\?scope=down$/,
        DESKTOP_ABC,
    ],
    [
        "taxonomy",
        "/taxonomy/desktop.taxonomy/widget?scope=down",
        /^GET \/api\/taxonomy\/desktop\.taxonomy%2Fwidget\?scope=down$/,
        {
            term: term(
                "widget",
                { name: "Widget", kind: "Vocabulary", body: "" },
                "desktop"
            ),
            coreRevision: "r1",
        },
    ],
])(
    "a typed address of another project's %s entry the list lacks opens it",
    async (_, page, route, answer) => {
        const fetch = serve({ scopes: FAMILY }, [[route, 200, answer]])
        renderApp(page)
        expect(await screen.findByText("owned by desktop")).toBeInTheDocument()
        expect(screen.queryByText("Select an entry.")).toBeNull()
        // Read once, not again as each list arrives.
        await waitFor(() => expect(listPaths(fetch)).toHaveLength(5))
        expect(
            fetch.calls.filter((call) => route.test(`GET ${call.path}`))
        ).toHaveLength(1)
    }
)

test("another project's entry that is not found says so beside the list", async () => {
    serve({ scopes: FAMILY })
    renderApp("/capabilities/desktop.capabilities/gone?scope=down")
    expect(await screen.findByText(/not found/)).toBeInTheDocument()
    expect(screen.queryByText(/Failed to load/)).toBeNull()
})

test("the served project's entry the list does not hold is not read", async () => {
    const fetch = serve({ scopes: FAMILY })
    renderApp("/capabilities/abc?scope=down")
    expect(await screen.findByText("Select an entry.")).toBeInTheDocument()
    await waitFor(() =>
        expect(listPaths(fetch)).toContain("/api/capabilities?scope=down")
    )
    expect(
        fetch.calls.some((call) => call.path.startsWith("/api/capabilities/"))
    ).toBe(false)
})

// -- leaving a page, and links to the page shown (TCW-113 review round 4) ---

test("a capability's error does not follow to the board", async () => {
    serve({ scopes: FAMILY })
    renderApp("/capabilities/desktop.capabilities/nosuch?scope=down")
    expect(await screen.findByText(/not found/)).toBeInTheDocument()
    fireEvent.click(screen.getByRole("button", { name: "Work" }))
    expect(await screen.findByText("Alpha")).toBeInTheDocument()
    expect(screen.queryByText(/not found/)).toBeNull()
})

test("a work item's failed reread is said above its page, which stays", async () => {
    const fake = serve({}, [
        [/^POST .*comments/, 201, { folder: "2026-10-01-a" }],
        ["/api/work/2026-10-01-a$", 200, workDetail("2026-10-01-a")],
    ])
    // The first read answers; the reread after the save fails.
    let reads = 0
    globalThis.fetch = (async (input: unknown, init?: RequestInit) => {
        const read =
            String(input) === "/api/work/2026-10-01-a" &&
            (init?.method ?? "GET") === "GET"
        if (read && ++reads > 1)
            return {
                ok: false,
                status: 500,
                statusText: "500",
                json: async () => ({ error: "reread broke" }),
            }
        return (fake as unknown as typeof globalThis.fetch)(
            input as RequestInfo,
            init
        )
    }) as unknown as typeof globalThis.fetch
    renderApp("/work/2026-10-01-a")
    fireEvent.change(
        await screen.findByRole("textbox", { name: "New comment" }),
        { target: { value: "Saved" } }
    )
    fireEvent.click(screen.getByRole("button", { name: "Add comment" }))
    expect(
        await screen.findByText(
            "This page could not be read again, and shows what was read before: reread broke"
        )
    ).toBeInTheDocument()
    expect(screen.getAllByText(/reread broke/)).toHaveLength(1)
    expect(
        screen.getByRole("textbox", { name: "New comment" })
    ).toBeInTheDocument()
})

test("another project's capability that failed shows once a reread answers", async () => {
    serve({ scopes: FAMILY }, [
        [
            /^GET \/api\/capabilities\/desktop\.capabilities%2Fthing\?scope=all$/,
            200,
            {
                capability: capability(
                    "thing",
                    { name: "Thing from desktop", body: "" },
                    "desktop"
                ),
                coreRevision: "r1",
            },
        ],
    ])
    renderApp("/capabilities/desktop.capabilities/thing?scope=down")
    expect(await screen.findByText(/not found/)).toBeInTheDocument()
    fireEvent.click(screen.getByRole("combobox", { name: "Scope" }))
    fireEvent.click(await screen.findByRole("option", { name: /^all/ }))
    expect(
        (await screen.findAllByText(/Thing from desktop/)).length
    ).toBeGreaterThan(0)
    expect(screen.queryByText(/not found/)).toBeNull()
})

test("a listed term whose read failed is not left loading once the board answers", async () => {
    const fake = serve({ scopes: FAMILY }, [
        [
            "/api/taxonomy?scope=down$",
            200,
            {
                terms: [
                    term(
                        "thing",
                        { name: "Thing", kind: "Vocabulary" },
                        "desktop"
                    ),
                ],
            },
        ],
        [
            /^GET \/api\/taxonomy\/desktop\.taxonomy%2Fthing/,
            500,
            { error: "broke" },
        ],
    ])
    // The board answers only after the term's read has failed.
    let release = () => {}
    const held = new Promise<void>((resolve) => {
        release = resolve
    })
    globalThis.fetch = (async (input: unknown, init?: RequestInit) => {
        if (String(input).startsWith("/api/work?")) await held
        return (fake as unknown as typeof globalThis.fetch)(
            input as RequestInfo,
            init
        )
    }) as unknown as typeof globalThis.fetch
    renderApp("/taxonomy/desktop.taxonomy/thing?scope=down")
    expect(await screen.findByText(/broke/)).toBeInTheDocument()
    release()
    await screen.findByText("1 taxonomy · 0 capabilities · 1 work items")
    expect(screen.queryByText("Loading...")).toBeNull()
    // Its failure is its own page's: the board's answer does not end it
    // (TCW-246 D5).
    expect(screen.getByText(/broke/)).toBeInTheDocument()
})

test("a listed term read again after it failed shows loading, not unselected", async () => {
    const fake = serve({}, [
        ["/api/work", 500, { error: "no board" }],
        [
            "/api/taxonomy$",
            200,
            { terms: [term("thing", { name: "Thing", kind: "Vocabulary" })] },
        ],
    ])
    // The term's first read fails; the next one, for the lists read again by
    // the notice's Retry, never answers.
    let reads = 0
    globalThis.fetch = (async (input: unknown, init?: RequestInit) => {
        if (String(input).startsWith("/api/taxonomy/thing")) {
            reads += 1
            if (reads === 1)
                return {
                    ok: false,
                    status: 500,
                    statusText: "500",
                    json: async () => ({ error: "broke" }),
                }
            return new Promise(() => {})
        }
        return (fake as unknown as typeof globalThis.fetch)(
            input as RequestInfo,
            init
        )
    }) as unknown as typeof globalThis.fetch
    renderApp("/taxonomy/thing")
    await screen.findByText(/broke/)
    const unread = screen.getByText(/no board/).closest(".unread")
    fireEvent.click(
        within(unread as HTMLElement).getByRole("button", { name: "Retry" })
    )
    await waitFor(() => expect(reads).toBe(2))
    await waitFor(() => expect(screen.queryByText(/broke/)).toBeNull())
    expect(screen.getByText("Loading...")).toBeInTheDocument()
    expect(screen.queryByText("Select an entry.")).toBeNull()
})

// A fake server whose entry reads wait for the board: an entry read made
// before the board has answered is held until it has (a read the board's
// answer makes stale is dropped, so its failure would never be shown).
// `afterBoard` answers each entry read made after the board answered, or
// returns undefined to leave it to the fake server (TCW-186).
function holdEntryReadsUntilBoard(
    fake: ReturnType<typeof serve>,
    afterBoard: (path: string) => unknown
) {
    let boardAnswered = () => {}
    const board = new Promise<void>((resolve) => {
        boardAnswered = resolve
    })
    let boardDone = false
    globalThis.fetch = (async (input: unknown, init?: RequestInit) => {
        const path = String(input)
        const ask = () =>
            (fake as unknown as typeof globalThis.fetch)(
                input as RequestInfo,
                init
            )
        if (/^\/api\/work(\?|$)/.test(path)) {
            try {
                return await ask()
            } finally {
                boardDone = true
                boardAnswered()
            }
        }
        if (/^\/api\/(taxonomy|capabilities)\/./.test(path)) {
            if (!boardDone) {
                await board
                return ask()
            }
            const answer = afterBoard(path)
            if (answer !== undefined) return answer
        }
        return ask()
    }) as unknown as typeof globalThis.fetch
}

const BROKEN = (error: string) => ({
    ok: false,
    status: 500,
    statusText: "500",
    json: async () => ({ error }),
})

test("a listed term read again after it failed shows its page, not the error", async () => {
    const thing = term("thing", { name: "Thing", kind: "Vocabulary" })
    const other = term("other", { name: "Other", kind: "Vocabulary" })
    const fake = serve({}, [
        ["/api/taxonomy$", 200, { terms: [thing, other] }],
        [
            /^GET \/api\/taxonomy\/thing/,
            200,
            { term: thing, coreRevision: "r1" },
        ],
        [
            /^GET \/api\/taxonomy\/other/,
            200,
            { term: other, coreRevision: "r1" },
        ],
    ])
    const answers = failingUntil(fake, /^\/api\/taxonomy\/thing/, true)
    renderApp("/taxonomy/thing")
    expect(await screen.findByText("Failed to load: broke")).toBeInTheDocument()
    // Thing's failure is said on its own page, not on Other's (TCW-246 D5).
    fireEvent.click(screen.getByRole("treeitem", { name: /Other/ }))
    expect(
        await screen.findByRole("heading", { name: "Other" })
    ).toBeInTheDocument()
    expect(screen.queryByText(/Failed to load/)).toBeNull()
    // Going back reads Thing again, and its page is shown.
    answers.failing = false
    fireEvent.click(screen.getByRole("treeitem", { name: /Thing/ }))
    expect(
        await screen.findByRole("heading", { name: "Thing" })
    ).toBeInTheDocument()
    expect(screen.queryByText(/Failed to load/)).toBeNull()
    expect(screen.getByRole("button", { name: "Edit" })).toBeInTheDocument()
})

test("a listed term's successful read leaves the board's error", async () => {
    const thing = term("thing", { name: "Thing", kind: "Vocabulary" })
    const fake = serve({}, [
        [/^GET \/api\/work(\?|$)/, 500, { error: "board broke" }],
        ["/api/taxonomy$", 200, { terms: [thing] }],
        [
            /^GET \/api\/taxonomy\/thing/,
            200,
            { term: thing, coreRevision: "r1" },
        ],
    ])
    holdEntryReadsUntilBoard(fake, () => undefined)
    renderApp("/taxonomy/thing")
    expect(
        await screen.findByText(/Failed to load: board broke/)
    ).toBeInTheDocument()
    await waitFor(() =>
        expect(
            fake.calls.filter((c) => c.path.startsWith("/api/taxonomy/thing"))
                .length
        ).toBeGreaterThan(0)
    )
    await act(async () => {})
    expect(screen.getByText(/Failed to load: board broke/)).toBeInTheDocument()
})

test("a listed term's failed read is shown with the board's error", async () => {
    const thing = term("thing", { name: "Thing", kind: "Vocabulary" })
    const fake = serve({}, [
        [/^GET \/api\/work(\?|$)/, 500, { error: "board broke" }],
        ["/api/taxonomy$", 200, { terms: [thing] }],
        [/^GET \/api\/taxonomy\/thing/, 500, { error: "term broke" }],
    ])
    holdEntryReadsUntilBoard(fake, () => undefined)
    renderApp("/taxonomy/thing")
    expect(
        await screen.findByText(/Failed to load: board broke/)
    ).toBeInTheDocument()
    await waitFor(() =>
        expect(
            fake.calls.some((c) => c.path.startsWith("/api/taxonomy/thing"))
        ).toBe(true)
    )
    expect(
        await screen.findByText(/Failed to load: .*term broke/)
    ).toBeInTheDocument()
    expect(screen.getByText(/Failed to load: board broke/)).toBeInTheDocument()
})

test("a capability's error does not follow back to the board", async () => {
    serve({ scopes: FAMILY })
    renderApp(
        [
            "/work?scope=down",
            "/capabilities/desktop.capabilities/nosuch?scope=down",
        ],
        1
    )
    expect(await screen.findByText(/not found/)).toBeInTheDocument()
    fireEvent.click(screen.getByRole("button", { name: "Browser back" }))
    await waitFor(() =>
        expect(screen.getByTestId("where")).toHaveTextContent(/^\/work$/)
    )
    expect(await screen.findByText("Alpha")).toBeInTheDocument()
    expect(screen.queryByText(/not found/)).toBeNull()
})

test("an override's page links each project with its own object at the path", async () => {
    serve({ scopes: FAMILY }, [
        [
            /^GET \/api\/capabilities\/desktop\.capabilities%2Fabc\?scope=down$/,
            200,
            {
                capability: capability(
                    "abc",
                    {
                        name: "Desktop Abc",
                        status: "Supported",
                        overrides: "p.capabilities/abc",
                        statuses: [
                            {
                                status: "Missing",
                                project: "p",
                                inherited: false,
                                "full-id": "p.capabilities/abc",
                            },
                            {
                                status: "Supported",
                                project: "desktop",
                                inherited: false,
                                "full-id": "desktop.capabilities/abc",
                            },
                            {
                                status: "Omitted",
                                project: "server",
                                inherited: false,
                                "full-id": "server.capabilities/abc",
                            },
                            {
                                status: "Missing",
                                project: "tablet",
                                inherited: true,
                                "full-id": "desktop.capabilities/abc",
                            },
                        ],
                        "overridden-by": [],
                    },
                    "desktop"
                ),
                coreRevision: "r1",
            },
        ],
    ])
    renderApp("/capabilities/desktop.capabilities/abc?scope=down")
    const lines = await screen.findByRole("region", {
        name: "Status by project",
    })
    const href = (name: string) =>
        within(lines).getByRole("link", { name }).getAttribute("href")
    expect(href("p")).toBe("/capabilities/abc")
    expect(href("desktop")).toBe("/capabilities/desktop.capabilities/abc")
    expect(href("server")).toBe("/capabilities/server.capabilities/abc")
    expect(within(lines).queryByRole("link", { name: "tablet" })).toBeNull()
    expect(lines).toHaveTextContent("tablet (inherited)")
})

const ABC_SHOWN: Array<[RegExp | string, number, unknown]> = [
    [
        /^GET \/api\/capabilities\/abc\?scope=down$/,
        200,
        { capability: ABC_DOWN.capabilities[0], coreRevision: "r1" },
    ],
    ["/api/capabilities?scope=down$", 200, ABC_DOWN],
]

test("a link to the page already shown keeps it shown", async () => {
    serve({ scopes: FAMILY }, ABC_SHOWN)
    renderApp("/capabilities/abc?scope=down")
    const lines = await screen.findByRole("region", {
        name: "Status by project",
    })
    fireEvent.click(within(lines).getByRole("link", { name: "p" }))
    await waitFor(() =>
        expect(screen.queryByText("Select an entry.")).toBeNull()
    )
    expect(
        screen.getByRole("region", { name: "Status by project" })
    ).toBeInTheDocument()
    expect(screen.getByTestId("where")).toHaveTextContent("/capabilities/abc")
})

test("a row clicked twice keeps its page shown", async () => {
    serve({ scopes: FAMILY }, ABC_SHOWN)
    renderApp("/capabilities?scope=down")
    const row = await screen.findByRole("treeitem", { name: /Abc/ })
    fireEvent.click(row)
    expect(
        await screen.findByRole("region", { name: "Status by project" })
    ).toBeInTheDocument()
    fireEvent.click(screen.getByRole("treeitem", { name: /Abc/ }))
    await waitFor(() =>
        expect(screen.queryByText("Select an entry.")).toBeNull()
    )
    expect(
        screen.getByRole("region", { name: "Status by project" })
    ).toBeInTheDocument()
})

test("the object an override names is linked though its status is inherited", async () => {
    serve({ scopes: FAMILY }, [
        [
            /^GET \/api\/capabilities\/desktop\.capabilities%2Fabc\?scope=down$/,
            200,
            {
                capability: capability(
                    "abc",
                    {
                        name: "Desktop Abc",
                        status: "Supported",
                        overrides: "p.capabilities/abc",
                        statuses: [
                            {
                                status: "Missing",
                                project: "p",
                                inherited: true,
                                "full-id": "p.capabilities/abc",
                            },
                            {
                                status: "Supported",
                                project: "desktop",
                                inherited: false,
                                "full-id": "desktop.capabilities/abc",
                            },
                        ],
                        "overridden-by": [],
                    },
                    "desktop"
                ),
                coreRevision: "r1",
            },
        ],
    ])
    renderApp("/capabilities/desktop.capabilities/abc?scope=down")
    const lines = await screen.findByRole("region", {
        name: "Status by project",
    })
    expect(
        within(lines).getByRole("link", { name: "p" }).getAttribute("href")
    ).toBe("/capabilities/abc")
})

test("an override's page links a project whose own object sets no status", async () => {
    // Review round 5, finding 1: server's own `abc` holds only a name, so
    // its entry is inherited, and the override's record names neither it
    // nor tablet's override of desktop's (`overridden-by` holds direct
    // overrides only); each entry's `full-id` is its project's own object.
    serve({ scopes: FAMILY }, [
        [
            /^GET \/api\/capabilities\/desktop\.capabilities%2Fabc\?scope=down$/,
            200,
            {
                capability: capability(
                    "abc",
                    {
                        name: "Desktop Abc",
                        status: "Supported",
                        overrides: "p.capabilities/abc",
                        statuses: [
                            {
                                status: "Missing",
                                project: "p",
                                inherited: false,
                                "full-id": "p.capabilities/abc",
                            },
                            {
                                status: "Supported",
                                project: "desktop",
                                inherited: false,
                                "full-id": "desktop.capabilities/abc",
                            },
                            {
                                status: "Supported",
                                project: "tablet",
                                inherited: true,
                                "full-id": "tablet.capabilities/abc",
                            },
                            {
                                status: "Missing",
                                project: "server",
                                inherited: true,
                                "full-id": "server.capabilities/abc",
                            },
                        ],
                        "overridden-by": [],
                    },
                    "desktop"
                ),
                coreRevision: "r1",
            },
        ],
    ])
    renderApp("/capabilities/desktop.capabilities/abc?scope=down")
    const lines = await screen.findByRole("region", {
        name: "Status by project",
    })
    const href = (name: string) =>
        within(lines).getByRole("link", { name }).getAttribute("href")
    expect(href("server")).toBe("/capabilities/server.capabilities/abc")
    expect(href("tablet")).toBe("/capabilities/tablet.capabilities/abc")
    expect(lines).toHaveTextContent("Missing: p, server (inherited)")
})

test.each([
    ["taxonomy", "/api/taxonomy$", "terms", term],
    ["capabilities", "/api/capabilities$", "capabilities", capability],
] as const)(
    "a %s record whose parent is another project's sits under labels for it",
    async (axis, route, key, make) => {
        serve({}, [
            [
                route,
                200,
                {
                    [key]: [
                        make("invoice", { name: "Invoice" }),
                        make("refund", {
                            name: "Refund",
                            parent: `core.${axis}/billing`,
                        }),
                    ],
                },
            ],
        ])
        renderApp(`/${axis}`)
        const refund = await screen.findByRole("treeitem", { name: /Refund/ })
        expect(refund.getAttribute("aria-level")).toBe("3")
        const group = refund.closest('[role="group"]')!.closest(".tree-node")!
        expect(
            group.querySelector(".tree-row [data-tree-path]")!.textContent
        ).toBe("billing")
        const invoice = screen.getByRole("treeitem", { name: /Invoice/ })
        expect(invoice.getAttribute("aria-level")).toBe("1")
    }
)

// -- labels on taxonomy terms (TCW-179) ---------------------------------------

function serveLabelledTerm() {
    const record = term("invoice", {
        name: "Invoice",
        kind: "Vocabulary",
        labels: { audience: "public", tier: "core" },
    })
    const detail = { term: record, coreRevision: "r1" }
    return serve({}, [
        [/^GET \/api\/taxonomy\/invoice$/, 200, detail],
        [/^PATCH \/api\/taxonomy\/invoice$/, 200, detail],
        ["/api/taxonomy$", 200, { terms: [record] }],
    ])
}

async function openTermEditor() {
    renderApp("/taxonomy/invoice")
    fireEvent.click(await screen.findByRole("button", { name: "Edit" }))
    return screen.getByRole("group", { name: "Labels" })
}

test("AC 19: an edit sends only the label changes, a removed key as null", async () => {
    const fetch = serveLabelledTerm()
    const labels = await openTermEditor()
    fireEvent.change(within(labels).getByLabelText("Label 1 value"), {
        target: { value: "internal" },
    })
    fireEvent.click(
        within(labels).getByRole("button", { name: "Remove label 2" })
    )
    fireEvent.click(within(labels).getByRole("button", { name: "Add label" }))
    fireEvent.change(within(labels).getByLabelText("Label 2 key"), {
        target: { value: "team" },
    })
    fireEvent.change(within(labels).getByLabelText("Label 2 value"), {
        target: { value: "billing" },
    })
    fireEvent.click(screen.getByRole("button", { name: "Save" }))
    await waitFor(() => expect(patches(fetch)).toHaveLength(1))
    expect(patches(fetch)[0].body).toEqual({
        revision: "r1",
        fields: {
            labels: { audience: "internal", tier: null, team: "billing" },
        },
    })
})

test("a save that changes no label sends no labels", async () => {
    const fetch = serveLabelledTerm()
    await openTermEditor()
    fireEvent.click(screen.getByRole("button", { name: "Save" }))
    await waitFor(() => expect(patches(fetch)).toHaveLength(1))
    expect(
        (patches(fetch)[0].body as { fields: object }).fields
    ).not.toHaveProperty("labels")
})

test.each([
    ["Bad_Key", "x", "lowercase"],
    ["audience", "", "empty"],
    ["tier", "x", "used by another row"],
])(
    "AC 20: a bad label row (%s = %s) is named and Save sends nothing",
    async (key, value, words) => {
        const fetch = serveLabelledTerm()
        const labels = await openTermEditor()
        fireEvent.click(
            within(labels).getByRole("button", { name: "Add label" })
        )
        fireEvent.change(within(labels).getByLabelText("Label 3 key"), {
            target: { value: key },
        })
        fireEvent.change(within(labels).getByLabelText("Label 3 value"), {
            target: { value },
        })
        expect(within(labels).getByRole("alert")).toHaveTextContent(
            new RegExp(`Label row 3: .*${words}`)
        )
        fireEvent.click(screen.getByRole("button", { name: "Save" }))
        expect(
            await screen.findByText(new RegExp(`Label row 3: .*${words}`), {
                selector: "li",
            })
        ).toBeInTheDocument()
        expect(patches(fetch)).toHaveLength(0)
    }
)

function serveLabelledTree() {
    const terms = [
        term("pub", {
            name: "Pub",
            labels: { audience: "public", tier: "core" },
        }),
        term("intern", { name: "Intern", labels: { audience: "internal" } }),
        term("plain", { name: "Plain" }),
        term("shared", {
            name: "Shared",
            labels: { audience: "public" },
            "labels-by-project": [
                {
                    project: "p",
                    "full-id": "p.taxonomy/shared",
                    labels: { audience: "public" },
                },
                {
                    project: "kid",
                    "full-id": "kid.taxonomy/shared",
                    labels: { audience: "edge" },
                },
            ],
        }),
    ]
    return serve({}, [["/api/taxonomy$", 200, { terms }]])
}

async function choose(...options: string[]) {
    fireEvent.click(await screen.findByRole("button", { name: /^Labels/ }))
    for (const option of options)
        fireEvent.click(await screen.findByRole("checkbox", { name: option }))
}

function shown(): string[] {
    const tree = screen.getByRole("tree", { name: "Objects" })
    return ["Pub", "Intern", "Plain", "Shared"].filter(
        (name) => within(tree).queryByText(name) !== null
    )
}

test("AC 21: the Labels facet offers every key = value, a child's included", async () => {
    serveLabelledTree()
    renderApp("/taxonomy")
    await screen.findByText("Pub")
    fireEvent.click(screen.getByRole("button", { name: /^Labels/ }))
    for (const option of [
        "audience = edge",
        "audience = internal",
        "audience = public",
        "tier = core",
    ])
        expect(
            await screen.findByRole("checkbox", { name: option })
        ).toBeInTheDocument()
    expect(screen.getAllByRole("checkbox")).toHaveLength(4)
})

test.each([
    [["audience = public"], ["Pub", "Shared"]],
    [
        ["audience = public", "audience = internal"],
        ["Pub", "Intern", "Shared"],
    ],
    [["audience = public", "tier = core"], ["Pub"]],
    [["audience = edge"], ["Shared"]],
])("AC 21: choosing %j shows %j", async (options, kept) => {
    serveLabelledTree()
    renderApp("/taxonomy")
    await screen.findByText("Pub")
    await choose(...options)
    await waitFor(() => expect(shown()).toEqual(kept))
})

test("AC 22: the Labels facet is hidden when no term has a label", async () => {
    serve({}, [
        ["/api/taxonomy$", 200, { terms: [term("plain", { name: "Plain" })] }],
    ])
    renderApp("/taxonomy")
    await screen.findByText("Plain")
    expect(screen.getByRole("button", { name: /^Kind/ })).toBeInTheDocument()
    expect(screen.queryByRole("button", { name: /^Labels/ })).toBeNull()
})

test("AC 19: a new term's labels go in the create request", async () => {
    const created = term("ledger", { name: "Ledger" })
    const fetch = serve({}, [
        [/^POST \/api\/taxonomy$/, 201, { term: created, coreRevision: "r" }],
    ])
    renderApp("/taxonomy")
    fireEvent.click(await screen.findByRole("button", { name: /^\+ Create/ }))
    fireEvent.change(screen.getByRole("textbox", { name: "Name" }), {
        target: { value: "Ledger" },
    })
    const labels = screen.getByRole("group", { name: "Labels" })
    fireEvent.click(within(labels).getByRole("button", { name: "Add label" }))
    fireEvent.change(within(labels).getByLabelText("Label 1 key"), {
        target: { value: "audience" },
    })
    fireEvent.change(within(labels).getByLabelText("Label 1 value"), {
        target: { value: "public" },
    })
    fireEvent.click(screen.getByRole("button", { name: "Save" }))
    await waitFor(() =>
        expect(fetch.calls.filter((c) => c.method === "POST")).toHaveLength(1)
    )
    expect(fetch.calls.find((c) => c.method === "POST")?.body).toMatchObject({
        name: "Ledger",
        labels: { audience: "public" },
    })
})

test("an active Labels choice stays offered after the labels it chose are gone", async () => {
    const labelled = term("pub", {
        name: "Pub",
        labels: { audience: "public" },
    })
    serve({ scopes: FAMILY }, [
        ["/api/taxonomy$", 200, { terms: [labelled] }],
        [
            /^GET \/api\/taxonomy\?/,
            200,
            { terms: [term("plain", { name: "Plain" })] },
        ],
    ])
    renderApp("/taxonomy")
    await screen.findByText("Pub")
    await choose("audience = public")
    fireEvent.keyDown(document.activeElement ?? document.body, {
        key: "Escape",
    })
    fireEvent.click(screen.getByRole("combobox", { name: "Scope" }))
    fireEvent.click(await screen.findByRole("option", { name: /^up/ }))
    await waitFor(() =>
        expect(screen.queryByText("Pub")).not.toBeInTheDocument()
    )
    expect(screen.getByRole("button", { name: /^Labels/ })).toBeInTheDocument()
})

// --- TCW-245: a request's answer belongs to the page it started on ---------

/** Holds the first request matching `method` and `path` until `release`,
 * then answers it as `serve` would. Call after `serve`. */
function holdRequest(method: string, path: RegExp) {
    const inner = globalThis.fetch
    let open = () => {}
    const gate = new Promise<void>((resolve) => {
        open = resolve
    })
    let sent = () => {}
    const reached = new Promise<void>((resolve) => {
        sent = resolve
    })
    let held = false
    globalThis.fetch = (async (input: unknown, init?: RequestInit) => {
        if (
            !held &&
            (init?.method ?? "GET") === method &&
            path.test(String(input))
        ) {
            held = true
            sent()
            await gate
        }
        return inner(input as RequestInfo, init)
    }) as unknown as typeof globalThis.fetch
    const release = async () => {
        open()
        await act(async () => {
            await new Promise((resolve) => setTimeout(resolve, 0))
        })
    }
    return { release, reached }
}

/** Clicks the tree row named `name` and agrees to leave without saving,
 * checking that the page asked. */
async function leaveTo(name: RegExp) {
    const row = await screen.findByRole("treeitem", { name })
    const confirm = vi.spyOn(window, "confirm").mockReturnValue(true)
    try {
        fireEvent.click(row)
        expect(confirm).toHaveBeenCalledTimes(1)
    } finally {
        confirm.mockRestore()
    }
}

const CAPS = ["a", "b", "c"].map((path) =>
    capability(path, {
        name: `Cap ${path.toUpperCase()}`,
        status: "Supported",
        fields: { Status: "Supported" },
        body: "",
    })
)

/** Three capabilities, A's save answering `patch` (status, body). */
function serveCaps(
    patch: [number, unknown] = [200, {}],
    overrides: Partial<TProject> = {},
    extra: Array<[string | RegExp, number, unknown]> = []
) {
    const detail = (index: number) => ({
        capability: CAPS[index],
        coreRevision: "r1",
        declaredDescription: "",
    })
    return serve(overrides, [
        ...extra,
        [/^GET \/api\/capabilities\/a$/, 200, detail(0)],
        [/^GET \/api\/capabilities\/b$/, 200, detail(1)],
        [/^GET \/api\/capabilities\/c$/, 200, detail(2)],
        [
            /^PATCH \/api\/capabilities\/a$/,
            patch[0],
            patch[0] < 400
                ? { ...detail(0), ...(patch[1] as object) }
                : patch[1],
        ],
        ["/api/capabilities$", 200, { capabilities: CAPS }],
    ])
}

/** Opens capability A's editor, changes its body and clicks Save, with the
 * save held. */
async function saveAHeld() {
    renderApp("/capabilities/a")
    fireEvent.click(await screen.findByRole("button", { name: "Edit" }))
    fireEvent.change(screen.getByPlaceholderText("Write Markdown..."), {
        target: { value: "Changed." },
    })
    const hold = holdRequest("PATCH", /capabilities\/a$/)
    fireEvent.click(screen.getByRole("button", { name: "Save" }))
    await hold.reached
    return hold
}

const ONE_WARNING = { warnings: ["Partial requires Gaps"] }

test("TCW-245 C1: a record save's warnings do not follow the user to another page", async () => {
    serveCaps([200, ONE_WARNING])
    const hold = await saveAHeld()
    await leaveTo(/Cap B/)
    await waitFor(() =>
        expect(screen.getByTestId("where")).toHaveTextContent("/capabilities/b")
    )
    await hold.release()
    expect(
        await screen.findByText("Saved with 1 validation issue")
    ).toBeInTheDocument()
    expect(warningBox()).toBeNull()
})

/** C2 and C3: after leaving A, B's editor is opened and changed. */
async function openBChanged() {
    await leaveTo(/Cap B/)
    fireEvent.click(await screen.findByRole("button", { name: "Edit" }))
    fireEvent.change(screen.getByPlaceholderText("Write Markdown..."), {
        target: { value: "B's draft." },
    })
}

test("TCW-245 C2: a form opened on the next page survives a late save", async () => {
    serveCaps([200, ONE_WARNING])
    const hold = await saveAHeld()
    await openBChanged()
    expect(screen.getByRole("button", { name: "Save" })).toBeEnabled()
    await hold.release()
    expect(screen.getByPlaceholderText("Write Markdown...")).toHaveValue(
        "B's draft."
    )
    const confirm = vi.spyOn(window, "confirm").mockReturnValue(false)
    try {
        fireEvent.click(screen.getByRole("treeitem", { name: /Cap C/ }))
        expect(confirm).toHaveBeenCalledTimes(1)
    } finally {
        confirm.mockRestore()
    }
})

test("TCW-245 C3: a save refused after the user left shows nothing on the next page", async () => {
    serveCaps([409, { error: "changed elsewhere", code: "stale-revision" }])
    const hold = await saveAHeld()
    await openBChanged()
    await hold.release()
    expect(screen.getByPlaceholderText("Write Markdown...")).toHaveValue(
        "B's draft."
    )
    expect(screen.queryByText(/Stale write detected/)).toBeNull()
    expect(screen.queryByText(/changed elsewhere/)).toBeNull()
})

test("TCW-245 C7: '+ Create' during an edit save keeps the create form", async () => {
    serveCaps([200, ONE_WARNING])
    const hold = await saveAHeld()
    const create = screen.getByRole("button", {
        name: "+ Create Capabilities",
    })
    expect(create).toBeEnabled()
    const confirm = vi.spyOn(window, "confirm").mockReturnValue(true)
    try {
        fireEvent.click(create)
    } finally {
        confirm.mockRestore()
    }
    expect(await screen.findByLabelText("Path")).toBeInTheDocument()
    await hold.release()
    expect(screen.getByLabelText("Path")).toBeInTheDocument()
    expect(warningBox()).toBeNull()
})

test("TCW-245 C10: an edit cancelled and reopened keeps its new draft", async () => {
    serveCaps([200, ONE_WARNING])
    const hold = await saveAHeld()
    const confirm = vi.spyOn(window, "confirm").mockReturnValue(true)
    try {
        fireEvent.click(screen.getByRole("button", { name: "Cancel" }))
    } finally {
        confirm.mockRestore()
    }
    fireEvent.click(await screen.findByRole("button", { name: "Edit" }))
    fireEvent.change(screen.getByPlaceholderText("Write Markdown..."), {
        target: { value: "Second draft." },
    })
    expect(screen.getByRole("button", { name: "Save" })).toBeEnabled()
    await hold.release()
    expect(screen.getByPlaceholderText("Write Markdown...")).toHaveValue(
        "Second draft."
    )
    expect(screen.getByRole("button", { name: "Save" })).toBeEnabled()
})

test("TCW-245 C16: a late save does not read the old scope's lists", async () => {
    const fetch = serveCaps([200, ONE_WARNING], { scopes: FAMILY })
    const hold = await saveAHeld()
    const confirm = vi.spyOn(window, "confirm").mockReturnValue(true)
    try {
        fireEvent.click(screen.getByRole("combobox", { name: "Scope" }))
        fireEvent.click(await screen.findByRole("option", { name: /^down/ }))
    } finally {
        confirm.mockRestore()
    }
    await waitFor(() =>
        expect(listPaths(fetch)).toContain("/api/capabilities?scope=down")
    )
    const before = listPaths(fetch).length
    await hold.release()
    await act(async () => {
        await new Promise((resolve) => setTimeout(resolve, 0))
    })
    expect(listPaths(fetch).slice(before)).not.toContain("/api/capabilities")
})

const BOARD_AB: [RegExp, number, unknown] = [
    /^GET \/api\/work(\?|$)/,
    200,
    {
        items: [
            workItem("2026-10-01-a", { title: "Alpha" }),
            workItem("2026-10-01-b", { title: "Beta" }),
        ],
        people: {},
        fallback: false,
    },
]

/** Items Alpha and Beta; Alpha's ask document exists when `asked`. */
function serveWork(
    asked: boolean,
    extra: Array<[string | RegExp, number, unknown]> = []
) {
    const alpha = workDetail("2026-10-01-a")
    if (asked)
        alpha.files[0] = {
            ...alpha.files[0],
            document: { path: "ask/ask.md", revision: "r1", present: true },
        } as (typeof alpha.files)[0]
    return serve({}, [
        ...extra,
        BOARD_AB,
        [
            /^GET \/api\/work\/2026-10-01-a\/files\//,
            200,
            {
                content: "Old.",
                revision: "r1",
            },
        ],
        [/^GET \/api\/work\/2026-10-01-a$/, 200, alpha],
        [/^GET \/api\/work\/2026-10-01-b$/, 200, workDetail("2026-10-01-b")],
    ])
}

async function onBeta() {
    await waitFor(() =>
        expect(screen.getByTestId("where")).toHaveTextContent(
            "/work/2026-10-01-b"
        )
    )
}

test("TCW-245 C4: a work file save's warnings do not follow the user", async () => {
    serveWork(true, [
        [
            /^PUT \/api\/work\/2026-10-01-a\/files\//,
            200,
            { revision: "r2", warnings: ["a link does not resolve"] },
        ],
    ])
    renderApp("/work/2026-10-01-a")
    const panel = await screen.findByRole("tabpanel")
    fireEvent.click(await within(panel).findByRole("button", { name: "Edit" }))
    const field = await screen.findByPlaceholderText("Write Markdown...")
    await waitFor(() => expect(field).toHaveValue("Old."))
    fireEvent.change(field, { target: { value: "New." } })
    const hold = holdRequest("PUT", /\/files\//)
    fireEvent.click(screen.getByRole("button", { name: "Save" }))
    await hold.reached
    await leaveTo(/Beta/)
    await onBeta()
    await hold.release()
    await screen.findAllByRole("tab")
    expect(warningBox()).toBeNull()
})

test("TCW-245 C5: a new-item create the user left does not move them", async () => {
    serveWork(false, [
        [
            /^POST \/api\/work$/,
            201,
            {
                "full-id": "p.work/2026-10-02-new",
                warnings: ["the parent is not checked"],
            },
        ],
        ["/api/work/2026-10-02-new$", 200, workDetail("2026-10-02-new")],
    ])
    renderApp("/work")
    fireEvent.click(await screen.findByRole("button", { name: "+ New item" }))
    fireEvent.change(screen.getByRole("textbox", { name: "Title" }), {
        target: { value: "New" },
    })
    const hold = holdRequest("POST", /\/api\/work$/)
    fireEvent.click(screen.getByRole("button", { name: "Save" }))
    await hold.reached
    await leaveTo(/Beta/)
    await onBeta()
    await hold.release()
    expect(
        await screen.findByText(
            "Created p.work/2026-10-02-new with 1 validation issue"
        )
    ).toBeInTheDocument()
    expect(screen.getByTestId("where")).toHaveTextContent("/work/2026-10-01-b")
    expect(warningBox()).toBeNull()
})

test("TCW-245 D7: a new-item form cancelled while its create runs does not move", async () => {
    serveWork(false, [
        [
            /^POST \/api\/work$/,
            201,
            {
                "full-id": "p.work/2026-10-02-new",
                warnings: ["the parent is not checked"],
            },
        ],
        ["/api/work/2026-10-02-new$", 200, workDetail("2026-10-02-new")],
    ])
    renderApp("/work")
    fireEvent.click(await screen.findByRole("button", { name: "+ New item" }))
    fireEvent.change(screen.getByRole("textbox", { name: "Title" }), {
        target: { value: "New" },
    })
    const hold = holdRequest("POST", /\/api\/work$/)
    fireEvent.click(screen.getByRole("button", { name: "Save" }))
    await hold.reached
    const confirm = vi.spyOn(window, "confirm").mockReturnValue(true)
    try {
        fireEvent.click(screen.getByRole("button", { name: "Cancel" }))
    } finally {
        confirm.mockRestore()
    }
    await hold.release()
    expect(
        await screen.findByText(
            "Created p.work/2026-10-02-new with 1 validation issue"
        )
    ).toBeInTheDocument()
    expect(screen.getByTestId("where").textContent).toBe("/work")
    expect(warningBox()).toBeNull()
})

test("TCW-245 C6a: a file read the user left opens no form", async () => {
    serveWork(true)
    renderApp("/work/2026-10-01-a")
    const panel = await screen.findByRole("tabpanel")
    const edit = await within(panel).findByRole("button", { name: "Edit" })
    const hold = holdRequest("GET", /\/files\/ask\/ask\.md$/)
    fireEvent.click(edit)
    await hold.reached
    fireEvent.click(await screen.findByRole("treeitem", { name: /Beta/ }))
    await onBeta()
    await hold.release()
    await screen.findAllByRole("tab")
    expect(screen.queryByPlaceholderText("Write Markdown...")).toBeNull()
})

test("TCW-245 C6b: a new file started on a page the user left opens no form", async () => {
    serveWork(false, [
        [
            /^POST \/api\/work\/2026-10-01-a\/files$/,
            200,
            { path: "ask/ask.md", template: "" },
        ],
    ])
    renderApp("/work/2026-10-01-a")
    const create = within(await screen.findByRole("tabpanel")).getByRole(
        "button",
        { name: "Create" }
    )
    const hold = holdRequest("POST", /\/files$/)
    fireEvent.click(create)
    await hold.reached
    fireEvent.click(await screen.findByRole("treeitem", { name: /Beta/ }))
    await onBeta()
    await hold.release()
    await screen.findAllByRole("tab")
    expect(screen.queryByRole("heading", { name: /^Create ask/ })).toBeNull()
})

/** After the first `POST` to `list`, its list read answers `after`
 * (`status` 200) or fails (`status` 500). Call after `serve`. */
function listAfterCreate(list: string, after: unknown, status = 200) {
    const inner = globalThis.fetch
    let created = false
    globalThis.fetch = (async (input: unknown, init?: RequestInit) => {
        const path = String(input)
        const method = init?.method ?? "GET"
        if (method === "POST" && path === list) {
            const answer = await inner(input as RequestInfo, init)
            created = true
            return answer
        }
        if (created && method === "GET" && path === list)
            return {
                ok: status < 400,
                status,
                statusText: String(status),
                json: async () =>
                    status < 400 ? after : { error: "the lists broke" },
            }
        return inner(input as RequestInfo, init)
    }) as unknown as typeof globalThis.fetch
}

const LEDGER = term("ledger", { name: "Ledger", kind: "Vocabulary" })

/** A taxonomy create of "Ledger", answering `extra` with it. */
function serveLedgerCreate(extra: object, listStatus = 200) {
    const fetch = serve({}, [
        [
            /^POST \/api\/taxonomy$/,
            201,
            { term: LEDGER, coreRevision: "r", ...extra },
        ],
        [
            /^GET \/api\/taxonomy\/ledger$/,
            200,
            { term: LEDGER, coreRevision: "r" },
        ],
    ])
    listAfterCreate("/api/taxonomy", { terms: [LEDGER] }, listStatus)
    return fetch
}

async function fillLedger() {
    renderApp("/taxonomy")
    fireEvent.click(
        await screen.findByRole("button", { name: "+ Create Taxonomy" })
    )
    fireEvent.change(screen.getByRole("textbox", { name: "Name" }), {
        target: { value: "Ledger" },
    })
}

test("TCW-245 C8: '+ Create' is disabled while a create saves", async () => {
    serveLedgerCreate(ONE_WARNING)
    await fillLedger()
    const hold = holdRequest("POST", /\/api\/taxonomy$/)
    fireEvent.click(screen.getByRole("button", { name: "Save" }))
    await hold.reached
    expect(
        screen.getByRole("button", { name: "+ Create Taxonomy" })
    ).toBeDisabled()
    await hold.release()
    await waitFor(() =>
        expect(
            screen.getByRole("button", { name: "+ Create Taxonomy" })
        ).toBeEnabled()
    )
})

test("TCW-245 C9: a create form cancelled while its create runs opens no page", async () => {
    serveLedgerCreate(ONE_WARNING)
    await fillLedger()
    const hold = holdRequest("POST", /\/api\/taxonomy$/)
    fireEvent.click(screen.getByRole("button", { name: "Save" }))
    await hold.reached
    const confirm = vi.spyOn(window, "confirm").mockReturnValue(true)
    try {
        fireEvent.click(screen.getByRole("button", { name: "Cancel" }))
    } finally {
        confirm.mockRestore()
    }
    await hold.release()
    expect(
        await screen.findByText("Taxonomy created with 1 validation issue")
    ).toBeInTheDocument()
    expect(screen.getByTestId("where").textContent).toBe("/taxonomy")
    expect(warningBox()).toBeNull()
})

test("TCW-245 C12: a new taxonomy entry's page shows its create's warnings", async () => {
    serveLedgerCreate({ warnings: ["a parent cannot hold the folder"] })
    await fillLedger()
    fireEvent.click(screen.getByRole("button", { name: "Save" }))
    await waitFor(() =>
        expect(screen.getByTestId("where")).toHaveTextContent(
            "/taxonomy/ledger"
        )
    )
    expect(
        await screen.findByRole("heading", { name: "Ledger" })
    ).toBeInTheDocument()
    expect(warningBox()).toHaveTextContent("a parent cannot hold the folder")
})

test("TCW-245 C13: a new capability's page shows its create's warnings, until the user moves on", async () => {
    const made = capability("newcap", {
        name: "New cap",
        status: "Partial",
        fields: { Status: "Partial" },
        body: "",
    })
    const other = capability("other", { name: "Other cap", body: "" })
    serve({}, [
        [
            /^POST \/api\/capabilities$/,
            201,
            {
                capability: made,
                coreRevision: "r",
                declaredDescription: "",
                ...ONE_WARNING,
            },
        ],
        [
            /^GET \/api\/capabilities\/newcap$/,
            200,
            { capability: made, coreRevision: "r", declaredDescription: "" },
        ],
        [
            /^GET \/api\/capabilities\/other$/,
            200,
            { capability: other, coreRevision: "r", declaredDescription: "" },
        ],
        ["/api/capabilities$", 200, { capabilities: [other] }],
    ])
    listAfterCreate("/api/capabilities", { capabilities: [other, made] })
    renderApp("/capabilities")
    fireEvent.click(
        await screen.findByRole("button", { name: "+ Create Capabilities" })
    )
    fireEvent.change(screen.getByLabelText("Path"), {
        target: { value: "newcap" },
    })
    fireEvent.click(screen.getByRole("button", { name: "Save" }))
    await waitFor(() =>
        expect(screen.getByTestId("where")).toHaveTextContent(
            "/capabilities/newcap"
        )
    )
    expect(
        await screen.findByRole("heading", { name: "New cap" })
    ).toBeInTheDocument()
    expect(warningBox()).toHaveTextContent("Partial requires Gaps")
    fireEvent.click(screen.getByRole("treeitem", { name: /Other cap/ }))
    await waitFor(() =>
        expect(screen.getByTestId("where")).toHaveTextContent(
            "/capabilities/other"
        )
    )
    expect(warningBox()).toBeNull()
})

test("TCW-245 C14: a create with no warnings opens the new entry's page and shows no box", async () => {
    serveLedgerCreate({})
    await fillLedger()
    fireEvent.click(screen.getByRole("button", { name: "Save" }))
    await waitFor(() =>
        expect(screen.getByTestId("where")).toHaveTextContent(
            "/taxonomy/ledger"
        )
    )
    expect(
        await screen.findByRole("heading", { name: "Ledger" })
    ).toBeInTheDocument()
    expect(warningBox()).toBeNull()
})

test("TCW-245 C15: a failed list read after a create does not look like a failed create", async () => {
    const fetch = serveLedgerCreate(ONE_WARNING, 500)
    await fillLedger()
    fireEvent.click(screen.getByRole("button", { name: "Save" }))
    expect(
        await screen.findByText(
            /^Saved, but the lists could not be read again: /
        )
    ).toBeInTheDocument()
    await waitFor(() =>
        expect(screen.getByTestId("where")).toHaveTextContent(
            "/taxonomy/ledger"
        )
    )
    expect(warningBox()).not.toBeNull()
    expect(screen.queryByRole("textbox", { name: "Name" })).toBeNull()
    expect(
        fetch.calls.filter(
            (call) => call.method === "POST" && call.path === "/api/taxonomy"
        )
    ).toHaveLength(1)
})

test("TCW-245 C17: '+ Create' asks before discarding an edit", async () => {
    serveCaps()
    renderApp("/capabilities/a")
    fireEvent.click(await screen.findByRole("button", { name: "Edit" }))
    fireEvent.change(screen.getByPlaceholderText("Write Markdown..."), {
        target: { value: "Kept." },
    })
    const confirm = vi.spyOn(window, "confirm").mockReturnValue(false)
    try {
        fireEvent.click(
            screen.getByRole("button", { name: "+ Create Capabilities" })
        )
        expect(confirm).toHaveBeenCalledTimes(1)
    } finally {
        confirm.mockRestore()
    }
    expect(screen.getByPlaceholderText("Write Markdown...")).toHaveValue(
        "Kept."
    )
})

// TCW-245 review round 1: a form's late answer must not change a form opened
// after it on the same page, even when the page itself never changed.

/** Leaving the page asks before the open form's draft is thrown away. */
async function leavingAsks() {
    const asked = vi.spyOn(window, "confirm").mockReturnValue(false)
    try {
        fireEvent.click(await screen.findByRole("treeitem", { name: /Beta/ }))
        expect(asked).toHaveBeenCalledTimes(1)
    } finally {
        asked.mockRestore()
    }
}

function cancelConfirmed() {
    const confirm = vi.spyOn(window, "confirm").mockReturnValue(true)
    try {
        fireEvent.click(screen.getByRole("button", { name: "Cancel" }))
    } finally {
        confirm.mockRestore()
    }
}

test("TCW-245 R1: a new-item create answering after its form was cancelled and reopened keeps the new form's draft unsaved", async () => {
    serveWork(false, [
        [
            /^POST \/api\/work$/,
            201,
            {
                "full-id": "p.work/2026-10-02-new",
                warnings: ["the parent is not checked"],
            },
        ],
        ["/api/work/2026-10-02-new$", 200, workDetail("2026-10-02-new")],
    ])
    renderApp("/work")
    fireEvent.click(await screen.findByRole("button", { name: "+ New item" }))
    fireEvent.change(screen.getByRole("textbox", { name: "Title" }), {
        target: { value: "First" },
    })
    const hold = holdRequest("POST", /\/api\/work$/)
    fireEvent.click(screen.getByRole("button", { name: "Save" }))
    await hold.reached
    cancelConfirmed()
    fireEvent.click(await screen.findByRole("button", { name: "+ New item" }))
    fireEvent.change(screen.getByRole("textbox", { name: "Title" }), {
        target: { value: "Second draft" },
    })
    await hold.release()
    await screen.findByText(
        "Created p.work/2026-10-02-new with 1 validation issue"
    )
    expect(screen.getByRole("textbox", { name: "Title" })).toHaveValue(
        "Second draft"
    )
    expect(warningBox()).toBeNull()
    await leavingAsks()
})

test("TCW-245 R2: a file save answering after its form was cancelled and reopened keeps the new form", async () => {
    serveWork(true, [
        [
            /^PUT \/api\/work\/2026-10-01-a\/files\//,
            200,
            { revision: "r2", warnings: ["a link does not resolve"] },
        ],
    ])
    renderApp("/work/2026-10-01-a")
    const edit = async () => {
        const panel = await screen.findByRole("tabpanel")
        fireEvent.click(
            await within(panel).findByRole("button", { name: "Edit" })
        )
        const field = await screen.findByPlaceholderText("Write Markdown...")
        await waitFor(() => expect(field).toHaveValue("Old."))
        return field
    }
    fireEvent.change(await edit(), { target: { value: "First." } })
    const hold = holdRequest("PUT", /\/files\//)
    fireEvent.click(screen.getByRole("button", { name: "Save" }))
    await hold.reached
    cancelConfirmed()
    fireEvent.change(await edit(), { target: { value: "Second." } })
    await hold.release()
    await screen.findByText("ask/ask.md saved with 1 validation issue")
    expect(screen.getByPlaceholderText("Write Markdown...")).toHaveValue(
        "Second."
    )
    expect(warningBox()).toBeNull()
    await leavingAsks()
})

test("TCW-245 R3: a file read answering after another form opened on the same page opens no file form", async () => {
    serveWork(true)
    renderApp("/work/2026-10-01-a")
    const panel = await screen.findByRole("tabpanel")
    const hold = holdRequest("GET", /\/files\/ask\/ask\.md$/)
    fireEvent.click(await within(panel).findByRole("button", { name: "Edit" }))
    await hold.reached
    const head = document.querySelector(".detail-head") as HTMLElement
    fireEvent.click(within(head).getByRole("button", { name: "Edit" }))
    await screen.findByRole("textbox", { name: "Title" })
    await hold.release()
    await act(async () => {})
    expect(screen.queryByPlaceholderText("Write Markdown...")).toBeNull()
    expect(screen.getByRole("textbox", { name: "Title" })).toBeInTheDocument()
})

test("TCW-245 R4: an adoption answering after the Tickets view was left on the same page does not move the user", async () => {
    serve({ recordOwner: "backend" }, [
        [
            "/api/tickets$",
            200,
            {
                tickets: [
                    {
                        key: "X-1",
                        summary: "Please",
                        status: "Inbox",
                        created: "2026-10-01",
                        reporter: "Ann",
                        url: "https://tracker.example/browse/X-1",
                        description: null,
                    },
                ],
                query: "q",
            },
        ],
        [/^POST \/api\/tickets/, 201, { "full-id": "p.work/X-1-please" }],
        ["/api/work/X-1-please$", 200, workDetail("X-1-please")],
    ])
    renderApp("/work")
    fireEvent.click(await screen.findByRole("button", { name: "Tickets" }))
    const hold = holdRequest("POST", /\/api\/tickets/)
    fireEvent.click(await screen.findByRole("button", { name: "Adopt" }))
    await hold.reached
    fireEvent.click(screen.getByRole("button", { name: "+ New item" }))
    fireEvent.change(await screen.findByRole("textbox", { name: "Title" }), {
        target: { value: "Mine" },
    })
    await hold.release()
    await act(async () => {})
    expect(screen.getByTestId("where").textContent).toBe("/work")
    expect(screen.getByRole("textbox", { name: "Title" })).toHaveValue("Mine")
})

// TCW-245 review round 2: a header button for the form already open does
// not open it again, and a late page-part answer still shows on its page.

test("TCW-245 R5: '+ New item' clicked while the new-item create runs leaves the create to finish", async () => {
    const fetch = serveWork(false, [
        [
            /^POST \/api\/work$/,
            201,
            { "full-id": "p.work/2026-10-02-new", warnings: [] },
        ],
        ["/api/work/2026-10-02-new$", 200, workDetail("2026-10-02-new")],
    ])
    renderApp("/work")
    fireEvent.click(await screen.findByRole("button", { name: "+ New item" }))
    fireEvent.change(screen.getByRole("textbox", { name: "Title" }), {
        target: { value: "First" },
    })
    const hold = holdRequest("POST", /\/api\/work$/)
    fireEvent.click(screen.getByRole("button", { name: "Save" }))
    await hold.reached
    const confirm = vi.spyOn(window, "confirm").mockReturnValue(true)
    try {
        fireEvent.click(screen.getByRole("button", { name: "+ New item" }))
        expect(confirm).not.toHaveBeenCalled()
    } finally {
        confirm.mockRestore()
    }
    await hold.release()
    await waitFor(() =>
        expect(screen.getByTestId("where")).toHaveTextContent(
            "/work/2026-10-02-new"
        )
    )
    expect(
        fetch.calls.filter(
            (call) => call.method === "POST" && call.path === "/api/work"
        )
    ).toHaveLength(1)
})

test("TCW-245 R6: 'Tickets' clicked again while an adoption runs leaves the adoption to finish", async () => {
    serve({ recordOwner: "backend" }, [
        [
            "/api/tickets$",
            200,
            {
                tickets: [
                    {
                        key: "X-1",
                        summary: "Please",
                        status: "Inbox",
                        created: "2026-10-01",
                        reporter: "Ann",
                        url: "https://tracker.example/browse/X-1",
                        description: null,
                    },
                ],
                query: "q",
            },
        ],
        [/^POST \/api\/tickets/, 201, { "full-id": "p.work/X-1-please" }],
        ["/api/work/X-1-please$", 200, workDetail("X-1-please")],
    ])
    renderApp("/work")
    fireEvent.click(await screen.findByRole("button", { name: "Tickets" }))
    const hold = holdRequest("POST", /\/api\/tickets/)
    fireEvent.click(await screen.findByRole("button", { name: "Adopt" }))
    await hold.reached
    fireEvent.click(screen.getByRole("button", { name: "Tickets" }))
    await hold.release()
    await waitFor(() =>
        expect(screen.getByTestId("where")).toHaveTextContent(
            "/work/X-1-please"
        )
    )
})

test("TCW-245 R7: a comment answering after a form opened and closed on its page reads the item again", async () => {
    const fetch = serve({}, [
        ["/api/work/2026-10-01-a$", 200, workDetail("2026-10-01-a")],
        [/^POST \/api\/work\/2026-10-01-a\/comments$/, 201, { warnings: [] }],
    ])
    renderApp("/work/2026-10-01-a")
    fireEvent.change(
        await screen.findByRole("textbox", { name: "New comment" }),
        { target: { value: "A thought" } }
    )
    const hold = holdRequest("POST", /\/comments$/)
    fireEvent.click(screen.getByRole("button", { name: "Add comment" }))
    await hold.reached
    await cancelAfter(async () => {
        fireEvent.click(screen.getByRole("button", { name: "Edit" }))
        await screen.findByRole("combobox", { name: "Parent" })
    })
    await screen.findByRole("textbox", { name: "New comment" })
    const reads = () =>
        fetch.calls.filter(
            (call) =>
                call.method === "GET" && call.path === "/api/work/2026-10-01-a"
        ).length
    const before = reads()
    await hold.release()
    await screen.findByText("Comment added")
    await waitFor(() => expect(reads()).toBe(before + 1))
    expect(warningBox()).toBeNull()
})

/** Open a form with `open`, then Cancel it, agreeing to leave. */
async function cancelAfter(open: () => Promise<void>) {
    const confirm = vi.spyOn(window, "confirm").mockReturnValue(true)
    try {
        await open()
        fireEvent.click(screen.getByRole("button", { name: "Cancel" }))
    } finally {
        confirm.mockRestore()
    }
}

test("TCW-245 R8: a comment answering while a form is open over its page leaves that form's draft alone", async () => {
    const fetch = serve({}, [
        ["/api/work/2026-10-01-a$", 200, workDetail("2026-10-01-a")],
        [/^POST \/api\/work\/2026-10-01-a\/comments$/, 201, { warnings: [] }],
    ])
    renderApp("/work/2026-10-01-a")
    fireEvent.change(
        await screen.findByRole("textbox", { name: "New comment" }),
        { target: { value: "A thought" } }
    )
    const hold = holdRequest("POST", /\/comments$/)
    fireEvent.click(screen.getByRole("button", { name: "Add comment" }))
    await hold.reached
    const confirm = vi.spyOn(window, "confirm").mockReturnValue(true)
    try {
        fireEvent.click(screen.getByRole("button", { name: "Edit" }))
    } finally {
        confirm.mockRestore()
    }
    await screen.findByRole("combobox", { name: "Parent" })
    const reads = () =>
        fetch.calls.filter(
            (call) =>
                call.method === "GET" && call.path === "/api/work/2026-10-01-a"
        ).length
    const before = reads()
    await hold.release()
    await screen.findByText("Comment added")
    await act(async () => {
        await new Promise((resolve) => setTimeout(resolve, 0))
    })
    expect(reads()).toBe(before)
    expect(screen.getByRole("combobox", { name: "Parent" })).toBeInTheDocument()
})

// TCW-246: one read's failure takes nothing from what the others loaded.

const NO_CORE = (axis: string) =>
    `'app' inherits its ${axis} from project 'core', which is not on this machine`
const SUGGESTIONS_UNREAD =
    /Only this project's own (taxonomy entries|capabilities) are suggested: .*core/

/** A project whose parent is not on this machine: the two reads of what the
 * forms suggest answer 503, as the server does, and the rest answers. */
function serveMissingParent(
    extra: Array<[string | RegExp, number, unknown]> = [],
    overrides: Partial<TProject> = {}
) {
    return serve(overrides, [
        ...extra,
        ["/api/taxonomy?scope=up$", 503, { error: NO_CORE("taxonomy") }],
        [
            "/api/capabilities?scope=up$",
            503,
            { error: NO_CORE("capabilities") },
        ],
        [
            "/api/taxonomy$",
            200,
            { terms: [term("thing", { name: "Thing", kind: "Vocabulary" })] },
        ],
        ["/api/capabilities$", 200, { capabilities: CAPS }],
    ])
}

const notice = () => screen.findAllByText(SUGGESTIONS_UNREAD)

test("TCW-246 C1: a failed read of suggestions leaves the open form and its draft", async () => {
    serveMissingParent()
    const hold = holdRequest("GET", /capabilities\?scope=up$/)
    renderApp("/work")
    fireEvent.click(await screen.findByRole("button", { name: "+ New item" }))
    fireEvent.change(await screen.findByRole("textbox", { name: "Title" }), {
        target: { value: "Typed" },
    })
    await hold.reached
    await hold.release()
    await notice()
    expect(screen.getByRole("textbox", { name: "Title" })).toHaveValue("Typed")
})

test.each([
    ["the board", /^\/api\/work$/],
    ["the suggestions", /capabilities\?scope=up$/],
])("TCW-246 C2: the notice stands when %s answers last", async (_, last) => {
    serveMissingParent()
    const hold = holdRequest("GET", last)
    renderApp("/work")
    await hold.reached
    await act(async () => {
        await new Promise((resolve) => setTimeout(resolve, 0))
    })
    await hold.release()
    expect(
        await screen.findByRole("treeitem", { name: /Alpha/ })
    ).toBeInTheDocument()
    expect(await notice()).toHaveLength(2)
})

test("TCW-246 C3: the project's own entries are listed without its parent", async () => {
    serveMissingParent()
    const { unmount } = renderApp("/capabilities")
    expect(
        await screen.findByRole("treeitem", { name: /Cap A/ })
    ).toBeInTheDocument()
    unmount()
    renderApp("/taxonomy")
    expect(
        await screen.findByRole("treeitem", { name: /Thing/ })
    ).toBeInTheDocument()
})

test("TCW-246 C4: a failed taxonomy list leaves the capability list", async () => {
    serve({}, [
        ["/api/taxonomy$", 500, { error: "terms broke" }],
        ["/api/capabilities$", 200, { capabilities: CAPS }],
    ])
    renderApp("/capabilities")
    expect(
        await screen.findByRole("treeitem", { name: /Cap A/ })
    ).toBeInTheDocument()
    expect(screen.getByText("Failed to load: terms broke")).toBeInTheDocument()
    expect(screen.getByText("Select an entry.")).toBeInTheDocument()
    // The axis whose list failed offers nothing to select.
    fireEvent.click(screen.getByRole("button", { name: "Taxonomy" }))
    await waitFor(() =>
        expect(screen.queryByText("Select an entry.")).toBeNull()
    )
    expect(screen.getByText("Failed to load: terms broke")).toBeInTheDocument()
})

test("TCW-252: an entry opens though the list beside it cannot be read", async () => {
    const fake = serve({}, [
        ["/api/capabilities$", 500, { error: "two broke" }],
        ["/api/capabilities?scope=up$", 500, { error: "two broke" }],
        [
            /^GET \/api\/capabilities\/a(\?|$)/,
            200,
            { capability: CAPS[0], coreRevision: "r1" },
        ],
    ])
    renderApp("/capabilities/a")
    expect(
        await screen.findByRole("heading", { name: "Cap A" })
    ).toBeInTheDocument()
    expect(screen.getByText("Failed to load: two broke")).toBeInTheDocument()
    expect(
        fake.calls.filter((c) => c.path.startsWith("/api/capabilities/a"))
    ).toHaveLength(1)
})

test("TCW-252: a term opens though the list beside it cannot be read", async () => {
    const thing = term("thing", { name: "Thing", kind: "Vocabulary" })
    serve({}, [
        ["/api/taxonomy$", 500, { error: "other broke" }],
        ["/api/taxonomy?scope=up$", 500, { error: "other broke" }],
        [
            /^GET \/api\/taxonomy\/thing(\?|$)/,
            200,
            { term: thing, coreRevision: "r1" },
        ],
    ])
    renderApp("/taxonomy/thing")
    expect(
        await screen.findByRole("heading", { name: "Thing" })
    ).toBeInTheDocument()
    expect(screen.getByText("Failed to load: other broke")).toBeInTheDocument()
})

test("TCW-252: an entry that cannot be read beside a list that cannot says so", async () => {
    serve({}, [
        ["/api/capabilities$", 500, { error: "two broke" }],
        ["/api/capabilities?scope=up$", 500, { error: "two broke" }],
        [/^GET \/api\/capabilities\/a(\?|$)/, 404, { error: "no such a" }],
    ])
    renderApp("/capabilities/a")
    expect(await screen.findByText(/no such a/)).toBeInTheDocument()
    expect(screen.getByText("Failed to load: two broke")).toBeInTheDocument()
})

test("TCW-246 C5: without the suggestions a form offers the project's own entries alone", async () => {
    const kind = { kind: "Vocabulary" as const }
    serveMissingParent(
        [
            [
                "/api/taxonomy?scope=down$",
                200,
                {
                    terms: [
                        term("monday", { name: "Monday", ...kind }, "desktop"),
                    ],
                },
            ],
            // The list shown holds none of the project's own entries, as
            // under a project filter; they are read for themselves.
            [
                "/api/taxonomy$",
                200,
                { terms: [term("money", { name: "Money", ...kind })] },
            ],
            ["/api/capabilities?scope=down$", 200, { capabilities: CAPS }],
            [
                /^GET \/api\/capabilities\/a(\?|$)/,
                200,
                { capability: CAPS[0], coreRevision: "r1" },
            ],
        ],
        { scopes: FAMILY }
    )
    renderApp("/capabilities/a?scope=down")
    fireEvent.click(await screen.findByRole("button", { name: "Edit" }))
    const subject = await screen.findByRole("combobox", { name: "Subject" })
    fireEvent.focus(subject)
    fireEvent.change(subject, { target: { value: "Mon" } })
    await waitFor(() =>
        expect(
            Array.from(document.querySelectorAll('[role="option"]')).map(
                (option) => option.textContent
            )
        ).toEqual(["Moneyp.taxonomy/money"])
    )
})

test("TCW-246 C6: a save refreshes the lists though the suggestions cannot be read", async () => {
    const renamed = { ...CAPS[0], name: "Renamed" }
    serveMissingParent([
        [
            /^GET \/api\/capabilities\/a$/,
            200,
            {
                capability: CAPS[0],
                coreRevision: "r1",
                declaredDescription: "",
            },
        ],
        [
            /^PATCH \/api\/capabilities\/a$/,
            200,
            {
                capability: renamed,
                coreRevision: "r2",
                declaredDescription: "",
            },
        ],
    ])
    renderApp("/capabilities/a")
    fireEvent.click(await screen.findByRole("button", { name: "Edit" }))
    fireEvent.change(screen.getByPlaceholderText("Write Markdown..."), {
        target: { value: "Changed." },
    })
    const inner = globalThis.fetch
    globalThis.fetch = (async (input: unknown, init?: RequestInit) =>
        (init?.method ?? "GET") === "GET" && input === "/api/capabilities"
            ? {
                  ok: true,
                  status: 200,
                  statusText: "200",
                  json: async () => ({ capabilities: [renamed] }),
              }
            : inner(
                  input as RequestInfo,
                  init
              )) as unknown as typeof globalThis.fetch
    fireEvent.click(screen.getByRole("button", { name: "Save" }))
    expect(
        await screen.findByRole("treeitem", { name: /Renamed/ })
    ).toBeInTheDocument()
    expect(screen.queryByText(/lists could not be read again/)).toBeNull()
})

test("TCW-246 C7: the board's failure leaves a term's page shown", async () => {
    const thing = term("thing", { name: "Thing", kind: "Vocabulary" })
    serve({}, [
        [/^GET \/api\/work(\?|$)/, 500, { error: "board broke" }],
        ["/api/taxonomy$", 200, { terms: [thing] }],
        [
            /^GET \/api\/taxonomy\/thing/,
            200,
            { term: thing, coreRevision: "r1" },
        ],
    ])
    renderApp("/taxonomy/thing")
    expect(
        await screen.findByRole("heading", { name: "Thing" })
    ).toBeInTheDocument()
    expect(
        await screen.findByText("Failed to load: board broke")
    ).toBeInTheDocument()
    expect(screen.getByRole("heading", { name: "Thing" })).toBeInTheDocument()
})

test("TCW-246 C8: Retry clears the notice and keeps the open form's draft", async () => {
    serveMissingParent()
    renderApp("/work")
    await notice()
    fireEvent.click(screen.getByRole("button", { name: "+ New item" }))
    fireEvent.change(await screen.findByRole("textbox", { name: "Title" }), {
        target: { value: "Typed" },
    })
    serve()
    fireEvent.click(screen.getByRole("button", { name: "Retry" }))
    await waitFor(() =>
        expect(screen.queryByText(SUGGESTIONS_UNREAD)).toBeNull()
    )
    expect(screen.getByRole("textbox", { name: "Title" })).toHaveValue("Typed")
})

test("TCW-246 C9: Retry beside an entry's failure reads that entry again", async () => {
    const thing = term("thing", { name: "Thing", kind: "Vocabulary" })
    const answers = failingUntil(
        serve({}, [
            ["/api/taxonomy$", 200, { terms: [thing] }],
            [
                /^GET \/api\/taxonomy\/thing/,
                200,
                { term: thing, coreRevision: "r1" },
            ],
        ]),
        /^\/api\/taxonomy\/thing/,
        true
    )
    renderApp("/taxonomy/thing")
    await screen.findByText("Failed to load: broke")
    await screen.findByText("1 taxonomy · 0 capabilities · 1 work items")
    expect(screen.queryByRole("heading", { name: "Thing" })).toBeNull()
    answers.failing = false
    fireEvent.click(await screen.findByRole("button", { name: "Retry" }))
    expect(
        await screen.findByRole("heading", { name: "Thing" })
    ).toBeInTheDocument()
    expect(screen.queryByText(/Failed to load/)).toBeNull()
})

/** The reads of `path` fail while `failing` is true. Call after `serve`. */
function failingUntil(
    fake: ReturnType<typeof serve>,
    path: RegExp,
    failing: boolean
) {
    const answers = { failing }
    globalThis.fetch = (async (input: unknown, init?: RequestInit) =>
        answers.failing &&
        (init?.method ?? "GET") === "GET" &&
        path.test(String(input))
            ? BROKEN("broke")
            : (fake as unknown as typeof globalThis.fetch)(
                  input as RequestInfo,
                  init
              )) as unknown as typeof globalThis.fetch
    return answers
}

test("TCW-246 C12: a form over an item stays, with its draft, when the item's reread fails", async () => {
    const answers = failingUntil(
        serve({}, [
            [/^POST .*comments/, 201, { folder: "2026-10-01-a" }],
            ["/api/work/2026-10-01-a$", 200, workDetail("2026-10-01-a")],
        ]),
        /^\/api\/work\/2026-10-01-a$/,
        false
    )
    renderApp("/work/2026-10-01-a")
    fireEvent.change(
        await screen.findByRole("textbox", { name: "New comment" }),
        { target: { value: "Saved" } }
    )
    answers.failing = true
    const hold = holdRequest("GET", /^\/api\/work\/2026-10-01-a$/)
    fireEvent.click(screen.getByRole("button", { name: "Add comment" }))
    await hold.reached
    fireEvent.click(screen.getByRole("button", { name: "Edit" }))
    fireEvent.change(await screen.findByRole("textbox", { name: "Title" }), {
        target: { value: "Typed" },
    })
    await hold.release()
    expect(
        await screen.findByText(
            "This page could not be read again, and shows what was read before: broke"
        )
    ).toBeInTheDocument()
    expect(screen.getByRole("textbox", { name: "Title" })).toHaveValue("Typed")
    // The notice's Retry reads the item again.
    answers.failing = false
    fireEvent.click(screen.getByRole("button", { name: "Retry" }))
    await waitFor(() =>
        expect(
            screen.queryByText(
                "This page could not be read again, and shows what was read before: broke"
            )
        ).toBeNull()
    )
    expect(screen.getByRole("textbox", { name: "Title" })).toHaveValue("Typed")
})

test("TCW-246 C12: a term's page stays when its reread fails", async () => {
    const thing = term("thing", { name: "Thing", kind: "Vocabulary" })
    const answers = failingUntil(
        serveMissingParent([
            [
                /^GET \/api\/taxonomy\/thing/,
                200,
                { term: thing, coreRevision: "r1" },
            ],
        ]),
        /^\/api\/taxonomy\/thing/,
        false
    )
    renderApp("/taxonomy/thing")
    await notice()
    await screen.findByRole("heading", { name: "Thing" })
    answers.failing = true
    fireEvent.click(screen.getByRole("button", { name: "Retry" }))
    expect(
        await screen.findByText(
            "This page could not be read again, and shows what was read before: broke"
        )
    ).toBeInTheDocument()
    expect(screen.getByRole("heading", { name: "Thing" })).toBeInTheDocument()
})

test("TCW-246 C13: the board's failure goes when the project keeps no work any more", async () => {
    failingUntil(serve(), /^\/api\/work(\?|$)/, true)
    renderApp("/taxonomy")
    await screen.findByText("Failed to load: broke")
    failingUntil(
        serve({ axes: { work: false, taxonomy: true, capabilities: true } }),
        /^\/api\/work(\?|$)/,
        true
    )
    fireEvent.click(screen.getByRole("button", { name: "Retry" }))
    await waitFor(() =>
        expect(screen.queryByText("Failed to load: broke")).toBeNull()
    )
})

test("TCW-246 C14: an older Retry's answer does not bring a failure back", async () => {
    const fake = serve()
    const board = /^\/api\/work(\?|$)/
    const answers = failingUntil(fake, board, true)
    renderApp("/taxonomy")
    await screen.findByText("Failed to load: broke")
    // The first Retry's reads of the board fail, and answer last.
    const inner = globalThis.fetch
    const held: Array<() => void> = []
    let holding = true
    globalThis.fetch = (async (input: unknown, init?: RequestInit) => {
        if (!holding || !board.test(String(input)))
            return inner(input as RequestInfo, init)
        await new Promise<void>((resolve) => held.push(resolve))
        return BROKEN("broke")
    }) as unknown as typeof globalThis.fetch
    fireEvent.click(screen.getByRole("button", { name: "Retry" }))
    await waitFor(() => expect(held.length).toBeGreaterThan(0))
    await act(async () => {
        await new Promise((resolve) => setTimeout(resolve, 0))
    })
    holding = false
    answers.failing = false
    fireEvent.click(screen.getByRole("button", { name: "Retry" }))
    await waitFor(() =>
        expect(screen.queryByText("Failed to load: broke")).toBeNull()
    )
    await act(async () => {
        held.forEach((answer) => answer())
        await new Promise((resolve) => setTimeout(resolve, 0))
    })
    expect(screen.queryByText("Failed to load: broke")).toBeNull()
})

test.each([
    ["fails", 500],
    ["answers", 200],
])(
    "TCW-246 C17: a save's list read that a scope change overtook is dropped when it %s",
    async (_, status) => {
        const fetch = serveCaps([200, {}], { scopes: FAMILY }, [
            [
                "/api/capabilities?scope=down$",
                200,
                { capabilities: [{ ...CAPS[1], name: "Downward" }] },
            ],
        ])
        renderApp("/capabilities/a")
        fireEvent.click(await screen.findByRole("button", { name: "Edit" }))
        fireEvent.change(screen.getByPlaceholderText("Write Markdown..."), {
            target: { value: "Changed." },
        })
        if (status === 500) failingUntil(fetch, /^\/api\/capabilities$/, true)
        const hold = holdRequest("GET", /^\/api\/capabilities$/)
        fireEvent.click(screen.getByRole("button", { name: "Save" }))
        await hold.reached
        fireEvent.click(screen.getByRole("combobox", { name: "Scope" }))
        fireEvent.click(await screen.findByRole("option", { name: /^down/ }))
        await screen.findByRole("treeitem", { name: /Downward/ })
        await hold.release()
        expect(
            screen.getByRole("treeitem", { name: /Downward/ })
        ).toBeInTheDocument()
        expect(screen.queryByRole("treeitem", { name: /Cap C/ })).toBeNull()
        expect(screen.queryByText(/Failed to load/)).toBeNull()
        expect(screen.queryByText(/lists could not be read again/)).toBeNull()
    }
)

test("TCW-246 C17: a save's list read is overtaken as soon as the scope changes", async () => {
    const fetch = serveCaps([200, {}], { scopes: FAMILY })
    renderApp("/capabilities/a")
    fireEvent.click(await screen.findByRole("button", { name: "Edit" }))
    fireEvent.change(screen.getByPlaceholderText("Write Markdown..."), {
        target: { value: "Changed." },
    })
    failingUntil(fetch, /^\/api\/capabilities$/, true)
    const lists = holdRequest("GET", /^\/api\/capabilities$/)
    fireEvent.click(screen.getByRole("button", { name: "Save" }))
    await lists.reached
    // The new scope's lists wait for the project, which is read first.
    const projectRead = holdRequest("GET", /^\/api\/project$/)
    fireEvent.click(screen.getByRole("combobox", { name: "Scope" }))
    fireEvent.click(await screen.findByRole("option", { name: /^down/ }))
    await projectRead.reached
    await lists.release()
    expect(screen.queryByText(/Failed to load/)).toBeNull()
    expect(screen.queryByText(/lists could not be read again/)).toBeNull()
    await projectRead.release()
    expect(screen.queryByText(/Failed to load/)).toBeNull()
})

test("TCW-246 C18: the notice says what is limited, and is red only when something is unread", async () => {
    const box = () => document.querySelector(".unread")
    // The capabilities are suggested as ever: only the terms are limited.
    serve({}, [["/api/taxonomy?scope=up$", 503, { error: "no core" }]])
    const { unmount } = renderApp("/work")
    await screen.findByText(
        "Only this project's own taxonomy entries are suggested: no core"
    )
    expect(screen.queryByText(/own capabilities are suggested/)).toBeNull()
    expect(box()).toHaveAttribute("data-accent-color", "amber")
    unmount()
    // Under another scope the project's own list is read in their place.
    // When that fails too, nothing of its own is suggested.
    serve({ scopes: FAMILY }, [
        ["/api/taxonomy?scope=up$", 503, { error: "no core" }],
        ["/api/taxonomy$", 500, { error: "own broke" }],
    ])
    renderApp("/work?scope=down")
    await screen.findByText("Failed to load: own broke")
    expect(screen.queryByText(/are suggested/)).toBeNull()
    expect(box()).toHaveAttribute("data-accent-color", "red")
})

// --- TCW-249: Back and Forward across a scope, as the scope control does it --

/** The app on Alpha under `down`, with the same page under `back`'s query
 * behind it in the browser's history. */
function alphaAcrossScopes(back = "", here = "?scope=down") {
    const fetch = serve({ scopes: FAMILY }, [
        [
            /^GET \/api\/work\/2026-10-01-a(\?|$)/,
            200,
            workDetail("2026-10-01-a"),
        ],
        [
            /^PATCH \/api\/work\/2026-10-01-a/,
            200,
            { revision: "r2", warnings: [] },
        ],
    ])
    renderApp([`/work/2026-10-01-a${back}`, `/work/2026-10-01-a${here}`], 1)
    return fetch
}

const titleField = () => screen.queryByRole("textbox", { name: "Title" })

async function openProperties() {
    fireEvent.click(await screen.findByRole("button", { name: "Edit" }))
    await screen.findByRole("textbox", { name: "Title" })
}

/** Presses a browser button and waits for the address's query to be
 * `search`, answering the leave question with `answer`. Returns how often it
 * was asked. */
async function browserMove(
    button: "Browser back" | "Browser forward",
    search: string,
    answer = true
) {
    const confirm = vi.spyOn(window, "confirm").mockReturnValue(answer)
    try {
        fireEvent.click(screen.getByRole("button", { name: button }))
        await act(async () => {
            await new Promise((resolve) => setTimeout(resolve, 0))
        })
        await waitFor(() =>
            expect(screen.getByTestId("search").textContent).toBe(search)
        )
        return confirm.mock.calls.length
    } finally {
        confirm.mockRestore()
    }
}

test("TCW-249 C1: Back across a scope closes a form with nothing typed, and asks nothing", async () => {
    alphaAcrossScopes()
    await openProperties()
    expect(await browserMove("Browser back", "")).toBe(0)
    expect(titleField()).toBeNull()
    expect(
        await screen.findByRole("button", { name: "Edit" })
    ).toBeInTheDocument()
})

test("TCW-249 C2: Back across a scope asks about typed text, and obeys the answer", async () => {
    alphaAcrossScopes()
    await openProperties()
    fireEvent.change(titleField()!, { target: { value: "Typed" } })
    expect(await browserMove("Browser back", "?scope=down", false)).toBe(1)
    expect(titleField()).toHaveValue("Typed")
    expect(await browserMove("Browser back", "", true)).toBe(1)
    expect(titleField()).toBeNull()
    // Nothing is unsaved any more, so the next move asks nothing.
    expect(await browserMove("Browser forward", "?scope=down")).toBe(0)
})

test("TCW-249 C2: a comment typed before such a move is gone with its unsaved mark", async () => {
    alphaAcrossScopes()
    const box = () => screen.findByRole("textbox", { name: /comment/i })
    fireEvent.change(await box(), { target: { value: "Typed" } })
    expect(await browserMove("Browser back", "?scope=down", false)).toBe(1)
    expect(await box()).toHaveValue("Typed")
    expect(await browserMove("Browser back", "", true)).toBe(1)
    expect(await box()).toHaveValue("")
})

test("TCW-249 C2: so is a declaration edited before such a move", async () => {
    alphaAcrossScopes()
    const section = () => screen.findByRole("region", { name: "Declaration" })
    fireEvent.click(
        await within(await section()).findByRole("button", { name: "Create" })
    )
    const added = within(await section()).getByRole("combobox", {
        name: "Capabilities: new",
    })
    fireEvent.change(added, { target: { value: "web/x" } })
    fireEvent.keyDown(added, { key: "Enter" })
    expect(await browserMove("Browser back", "?scope=down", false)).toBe(1)
    expect(within(await section()).getByText("web/x")).toBeInTheDocument()
    expect(await browserMove("Browser back", "", true)).toBe(1)
    expect(within(await section()).queryByText("web/x")).toBeNull()
})

test("TCW-249 C3: so do Forward, a move that changes only the project, and an editor", async () => {
    alphaAcrossScopes("?scope=down&project=p")
    await browserMove("Browser back", "?scope=down&project=p")
    await openProperties()
    fireEvent.change(titleField()!, { target: { value: "Typed" } })
    expect(await browserMove("Browser forward", "?scope=down")).toBe(1)
    expect(titleField()).toBeNull()
})

test("TCW-249 C3: a capability's editor closes on Back across a scope", async () => {
    const record = capability("x", { name: "X", status: "Supported" })
    serve({ scopes: FAMILY }, [
        [
            /^GET \/api\/capabilities\/x(\?|$)/,
            200,
            { capability: record, coreRevision: "r1", declaredDescription: "" },
        ],
        [/^GET \/api\/capabilities(\?|$)/, 200, { capabilities: [record] }],
    ])
    renderApp(["/capabilities/x", "/capabilities/x?scope=down"], 1)
    fireEvent.click(await screen.findByRole("button", { name: "Edit" }))
    const body = screen.getByPlaceholderText("Write Markdown...")
    fireEvent.change(body, { target: { value: "Typed" } })
    expect(await browserMove("Browser back", "", false).catch(() => -1)).toBe(
        -1
    )
    expect(screen.getByPlaceholderText("Write Markdown...")).toHaveValue(
        "Typed"
    )
    expect(await browserMove("Browser back", "")).toBe(1)
    expect(screen.queryByPlaceholderText("Write Markdown...")).toBeNull()
})

test("TCW-249 C4: a save answering after Back across a scope leaves no form open", async () => {
    const fetch = alphaAcrossScopes()
    await openProperties()
    fireEvent.change(titleField()!, { target: { value: "Saved title" } })
    const hold = holdRequest("PATCH", /\/api\/work\/2026-10-01-a/)
    fireEvent.click(screen.getByRole("button", { name: "Save" }))
    await hold.reached
    await browserMove("Browser back", "")
    const reads = () =>
        fetch.calls.filter(
            (call) =>
                call.method === "GET" && call.path === "/api/work/2026-10-01-a"
        ).length
    await waitFor(() => expect(reads()).toBeGreaterThan(0))
    const before = reads()
    await hold.release()
    await waitFor(() => expect(reads()).toBeGreaterThan(before))
    expect(titleField()).toBeNull()
})

test("TCW-249 C5: an address that differs only in an unknown parameter is the same scope", async () => {
    alphaAcrossScopes("?scope=down&other=1")
    await openProperties()
    fireEvent.change(titleField()!, { target: { value: "Typed" } })
    expect(await browserMove("Browser back", "?scope=down&other=1")).toBe(0)
    expect(titleField()).toHaveValue("Typed")
})

// --- TCW-126: an entry is read again for its lists, not for the board --------

const ENTRY = {
    taxonomy: {
        list: {
            terms: [term("thing", { name: "Thing", kind: "Vocabulary" })],
        },
        detail: {
            term: term("thing", { name: "Thing", kind: "Vocabulary" }),
            coreRevision: "r1",
        },
    },
    capabilities: {
        list: {
            capabilities: [capability("thing", { name: "Thing", body: "" })],
        },
        detail: {
            capability: capability("thing", { name: "Thing", body: "" }),
            coreRevision: "r1",
            declaredDescription: "",
        },
    },
}

/** An axis whose list holds the one entry `thing`. */
function serveEntry(axis: "taxonomy" | "capabilities", status = 200) {
    const fetch = serve({}, [
        [`/api/${axis}$`, 200, ENTRY[axis].list],
        [
            new RegExp(`^GET /api/${axis}/thing`),
            status,
            status === 200 ? ENTRY[axis].detail : { error: "broke" },
        ],
        [new RegExp(`^PATCH /api/${axis}/thing`), 200, ENTRY[axis].detail],
    ])
    const reads = () =>
        fetch.calls.filter(
            (call) =>
                call.method === "GET" && call.path === `/api/${axis}/thing`
        ).length
    return { fetch, reads }
}

const totals = () => screen.findByText(/· 1 work items$/)

test.each(["taxonomy", "capabilities"] as const)(
    "TCW-126 C1: a board that answers after the lists does not read a %s entry twice",
    async (axis) => {
        const { reads } = serveEntry(axis)
        const board = holdRequest("GET", /^\/api\/work(\?|$)/)
        renderApp(`/${axis}/thing`)
        await screen.findByRole("button", { name: "Edit" })
        expect(reads()).toBe(1)
        await board.release()
        await totals()
        expect(reads()).toBe(1)
    }
)

test("TCW-126 C2: a board read again reads no entry again", async () => {
    const { fetch, reads } = serveEntry("capabilities")
    renderApp(["/capabilities/thing", "/work"], 1)
    await screen.findByText("Alpha")
    const board = holdRequest("GET", /^\/api\/work\?all=1/)
    fireEvent.click(screen.getByRole("button", { name: /^Stage/ }))
    fireEvent.click(await screen.findByRole("checkbox", { name: "done" }))
    await board.reached
    fireEvent.click(screen.getByText("Browser back"))
    await screen.findByRole("button", { name: "Edit" })
    expect(reads()).toBe(1)
    await board.release()
    expect(boardPaths(fetch)).toContain("/api/work?all=1")
    expect(reads()).toBe(1)
})

test("TCW-126 C3: a saved entry is read again, also when its list cannot be", async () => {
    const { fetch, reads } = serveEntry("capabilities")
    const answers = failingUntil(fetch, /^\/api\/capabilities$/, false)
    renderApp("/capabilities/thing")
    fireEvent.click(await screen.findByRole("button", { name: "Edit" }))
    const before = reads()
    answers.failing = true
    fireEvent.change(screen.getByPlaceholderText("Write Markdown..."), {
        target: { value: "New." },
    })
    fireEvent.click(screen.getByRole("button", { name: "Save" }))
    await screen.findByText("Failed to load: broke")
    await waitFor(() => expect(reads()).toBeGreaterThan(before))
})

test("TCW-126 C4: a board that answers keeps an entry's error, and reads it no second time", async () => {
    const { reads } = serveEntry("capabilities", 500)
    const board = holdRequest("GET", /^\/api\/work(\?|$)/)
    renderApp("/capabilities/thing")
    await screen.findByText("Failed to load: broke")
    await board.release()
    await totals()
    expect(screen.getByText("Failed to load: broke")).toBeInTheDocument()
    expect(reads()).toBe(1)
})

// --- TCW-127: an unavailable project's gap, in the command line's words ------

test.each([
    ["work", "its work items are not listed"],
    ["taxonomy", "its taxonomy entries are not listed"],
    ["capabilities", "its capabilities are not listed"],
])("TCW-127 C1: the %s page says that %s", async (axis, words) => {
    const projects = [
        { id: "p", relation: "current" },
        { id: "mobile", relation: "descendant", unavailable: "not here" },
    ]
    serve({ scopes: FAMILY }, [
        [
            /^GET \/api\/work\?/,
            200,
            { items: [], people: {}, fallback: false, projects },
        ],
        [/^GET \/api\/taxonomy\?scope=down/, 200, { terms: [], projects }],
        [
            /^GET \/api\/capabilities\?scope=down/,
            200,
            { capabilities: [], projects },
        ],
    ])
    renderApp(`/${axis}?scope=down`)
    expect(
        await screen.findByText(/Project mobile could not be read/)
    ).toHaveTextContent(
        `Project mobile could not be read, so ${words}: not here`
    )
    expect(screen.queryByText(/its objects are not listed/)).toBeNull()
})

// --- TCW-249 D3: a save answering under another scope refreshes what shows --

test("TCW-249 C7: a late work save reads the board again under the scope now shown", async () => {
    const fetch = alphaAcrossScopes()
    await openProperties()
    fireEvent.change(titleField()!, { target: { value: "Saved title" } })
    const hold = holdRequest("PATCH", /\/api\/work\/2026-10-01-a/)
    fireEvent.click(screen.getByRole("button", { name: "Save" }))
    await hold.reached
    await browserMove("Browser back", "")
    await waitFor(() => expect(boardPaths(fetch)).toContain("/api/work"))
    // The board's own reads: `?all=1` is what the item's page suggests.
    const boards = () =>
        boardPaths(fetch).filter((path) => path === "/api/work")
    const before = boards().length
    await hold.release()
    await waitFor(() => expect(boards()).toHaveLength(before + 1))
})

test("TCW-249 C8: an entry edited again at once starts from what was saved", async () => {
    const fetch = serveCaps([
        200,
        {
            capability: { ...CAPS[0], status: "Missing", body: "Changed." },
            coreRevision: "r2",
            declaredDescription: "Changed.",
        },
    ])
    const save = await saveAHeld()
    const read = holdRequest("GET", /\/api\/capabilities\/a$/)
    await save.release()
    // The page shows the saved record while its next read is still under way.
    fireEvent.click(await screen.findByRole("button", { name: "Edit" }))
    const body = screen.getByPlaceholderText("Write Markdown...")
    expect(body).toHaveValue("Changed.")
    fireEvent.change(body, { target: { value: "Changed again." } })
    fireEvent.click(screen.getByRole("button", { name: "Save" }))
    const saves = () => fetch.calls.filter((call) => call.method === "PATCH")
    await waitFor(() => expect(saves()).toHaveLength(2))
    expect(saves()[1]!.body).toMatchObject({ revision: "r2" })
    await read.release()
})

test("TCW-249 C8: a read begun before the second save does not put the first one back", async () => {
    const saved = (body: string, revision: string) => ({
        capability: { ...CAPS[0], status: "Missing", body },
        coreRevision: revision,
        declaredDescription: body,
    })
    serveCaps([200, saved("First.", "r2")], {}, [
        [/^GET \/api\/capabilities\/a$/, 200, saved("First.", "r2")],
    ])
    const save = await saveAHeld()
    const read = holdRequest("GET", /\/api\/capabilities\/a$/)
    await save.release()
    const type = async (text: string) => {
        fireEvent.click(await screen.findByRole("button", { name: "Edit" }))
        fireEvent.change(screen.getByPlaceholderText("Write Markdown..."), {
            target: { value: text },
        })
    }
    await type("Second.")
    // From the second save on, the server answers with what it saved.
    const inner = globalThis.fetch
    let second = false
    globalThis.fetch = (async (input: unknown, init?: RequestInit) => {
        if (init?.method === "PATCH") second = true
        return second && /\/api\/capabilities\/a$/.test(String(input))
            ? new Response(JSON.stringify(saved("Second.", "r3")), {
                  status: 200,
                  headers: { "Content-Type": "application/json" },
              })
            : inner(input as RequestInfo, init)
    }) as unknown as typeof globalThis.fetch
    const lists = holdRequest("GET", /\/api\/capabilities$/)
    fireEvent.click(screen.getByRole("button", { name: "Save" }))
    await screen.findByText("Second.")
    // The read that began after the first save answers only now.
    await read.release()
    expect(screen.getByText("Second.")).toBeInTheDocument()
    expect(screen.queryByText("First.")).toBeNull()
    await lists.release()
})

test("TCW-249 C8: an item edited again at once starts from what was saved", async () => {
    const shown = workDetail("2026-10-01-a")
    const item = shown.item as ReturnType<typeof workItem>
    const fetch = serve({}, [
        [
            /^GET \/api\/work\/2026-10-01-a(\?|$)/,
            200,
            {
                ...shown,
                item: {
                    ...item,
                    children: ["kid.work/kid-b"],
                    blocks: ["kid.work/kid-c"],
                },
            },
        ],
        [
            /^PATCH \/api\/work\/2026-10-01-a/,
            200,
            { item: { ...item, title: "First", children: [], blocks: [] } },
        ],
    ])
    renderApp("/work/2026-10-01-a")
    await openProperties()
    fireEvent.change(titleField()!, { target: { value: "First" } })
    const read = holdRequest("GET", /\/api\/work\/2026-10-01-a(\?|$)/)
    fireEvent.click(screen.getByRole("button", { name: "Save" }))
    // The page shows the saved title while its next read is under way, and
    // keeps what only that read can tell.
    await screen.findByRole("heading", { name: "First" })
    expect(screen.getAllByText(/kid-b/)).not.toHaveLength(0)
    expect(screen.getAllByText(/kid-c/)).not.toHaveLength(0)
    await openProperties()
    expect(titleField()).toHaveValue("First")
    fireEvent.change(titleField()!, { target: { value: "Second" } })
    fireEvent.click(screen.getByRole("button", { name: "Save" }))
    const saves = () => fetch.calls.filter((call) => call.method === "PATCH")
    await waitFor(() => expect(saves()).toHaveLength(2))
    expect(saves()[1]!.body).toMatchObject({ expected: { title: "First" } })
    await read.release()
})

test("TCW-249 C7: a late capability save reads its lists and its page again under the scope now shown", async () => {
    const fetch = serveCaps([200, {}], { scopes: FAMILY }, [
        [/^GET \/api\/capabilities\?scope=down/, 200, { capabilities: CAPS }],
        [
            /^GET \/api\/capabilities\/a\?scope=down/,
            200,
            {
                capability: CAPS[0],
                coreRevision: "r1",
                declaredDescription: "",
            },
        ],
    ])
    const hold = await saveAHeld()
    const confirm = vi.spyOn(window, "confirm").mockReturnValue(true)
    try {
        fireEvent.click(screen.getByRole("combobox", { name: "Scope" }))
        fireEvent.click(await screen.findByRole("option", { name: /^down/ }))
    } finally {
        confirm.mockRestore()
    }
    const entry = "/api/capabilities/a?scope=down"
    const reads = () => fetch.calls.filter((call) => call.path === entry).length
    // Read for the new scope, and again for that scope's lists.
    await waitFor(() => expect(reads()).toBe(2))
    const before = listPaths(fetch).length
    await hold.release()
    await waitFor(() => expect(reads()).toBe(3))
    const after = listPaths(fetch).slice(before)
    expect(after).toContain("/api/capabilities?scope=down")
    expect(after).not.toContain("/api/capabilities")
})

// --- TCW-253: a form for a new entry has the address of the page it opened on --

/** The app on an entry, or at `here`, with the list behind it in the
 * browser's history. `axis` decides which of the two kinds of entry. */
function entryAfterList(
    axis: "taxonomy" | "capabilities",
    here = `/${axis}/a`,
    behind = `/${axis}`
) {
    const term = {
        ...LEDGER,
        name: "Cap A",
        slug: "a",
        "full-id": "p.taxonomy/a",
    }
    const made =
        axis === "taxonomy"
            ? { term: LEDGER, coreRevision: "r" }
            : { capability: CAPS[1], coreRevision: "r" }
    const fetch = serveCaps([200, {}], { scopes: FAMILY }, [
        [/^GET \/api\/taxonomy\/a(\?|$)/, 200, { term, coreRevision: "r" }],
        [/^GET \/api\/taxonomy\/ledger(\?|$)/, 200, made],
        [/^GET \/api\/taxonomy(\?|$)/, 200, { terms: [term, LEDGER] }],
        [
            /^GET \/api\/capabilities\/a\?/,
            200,
            {
                capability: CAPS[0],
                coreRevision: "r1",
                declaredDescription: "",
            },
        ],
        [/^GET \/api\/capabilities\?/, 200, { capabilities: CAPS }],
        [new RegExp(`^POST /api/${axis}$`), 201, made],
    ])
    renderApp([behind, here], 1)
    return fetch
}

const KINDS = [
    ["taxonomy", "Taxonomy", "Name"],
    ["capabilities", "Capabilities", "Path"],
] as const

/** Opens the form for a new entry, and types into `field` when given text. */
async function openCreate(label: string, field: string, text = "") {
    fireEvent.click(
        await screen.findByRole("button", { name: `+ Create ${label}` })
    )
    const box = await screen.findByLabelText(field)
    if (text) fireEvent.change(box, { target: { value: text } })
    return box
}

const entryShown = () => screen.findByRole("heading", { name: "Cap A" })
const address = () => screen.getByTestId("where").textContent

/** Presses Back, answering the leave question with `answer`; how often it
 * was asked. */
async function pressBack(answer = true) {
    const confirm = vi.spyOn(window, "confirm").mockReturnValue(answer)
    try {
        fireEvent.click(screen.getByRole("button", { name: "Browser back" }))
        await act(async () => {
            await new Promise((resolve) => setTimeout(resolve, 0))
        })
        return confirm.mock.calls.length
    } finally {
        confirm.mockRestore()
    }
}

test.each(KINDS)(
    "TCW-253 C1: Back to the list leaves the form for a new entry (%s)",
    async (axis, label, field) => {
        entryAfterList(axis)
        await entryShown()
        await openCreate(label, field, "typed")
        expect(await pressBack(false)).toBe(1)
        expect(screen.getByLabelText(field)).toHaveValue("typed")
        expect(address()).toBe(`/${axis}/a`)
        expect(await pressBack(true)).toBe(1)
        expect(address()).toBe(`/${axis}`)
        expect(screen.queryByLabelText(field)).toBeNull()
        expect(screen.getByText("Select an entry.")).toBeInTheDocument()
    }
)

test.each(KINDS)(
    "TCW-253 C2: Cancel shows the page that the address names (%s)",
    async (axis, label, field) => {
        entryAfterList(axis)
        await entryShown()
        await openCreate(label, field)
        fireEvent.click(screen.getByRole("button", { name: "Cancel" }))
        expect(await entryShown()).toBeInTheDocument()
        expect(address()).toBe(`/${axis}/a`)
        // From the list, it is the list.
        await pressBack()
        await openCreate(label, field)
        fireEvent.click(screen.getByRole("button", { name: "Cancel" }))
        expect(await screen.findByText("Select an entry.")).toBeInTheDocument()
        expect(address()).toBe(`/${axis}`)
    }
)

test.each(KINDS)(
    "TCW-253 C3: a change of scope shows the page that the address names (%s)",
    async (axis, label, field) => {
        entryAfterList(axis, `/${axis}/a?scope=down`, `/${axis}/a`)
        await entryShown()
        await openCreate(label, field)
        await browserMove("Browser back", "")
        expect(screen.queryByLabelText(field)).toBeNull()
        expect(await entryShown()).toBeInTheDocument()
        await openCreate(label, field)
        fireEvent.click(screen.getByRole("combobox", { name: "Scope" }))
        fireEvent.click(await screen.findByRole("option", { name: /^down/ }))
        await waitFor(() =>
            expect(screen.getByTestId("search").textContent).toBe("?scope=down")
        )
        expect(screen.queryByLabelText(field)).toBeNull()
        expect(await entryShown()).toBeInTheDocument()
    }
)

test("TCW-253 C4: a saved new entry opens, and Back goes to the entry before it", async () => {
    entryAfterList("taxonomy")
    await entryShown()
    await openCreate("Taxonomy", "Name", "Ledger")
    fireEvent.click(screen.getByRole("button", { name: "Save" }))
    expect(
        await screen.findByRole("heading", { name: "Ledger" })
    ).toBeInTheDocument()
    await waitFor(() => expect(address()).toBe("/taxonomy/ledger"))
    expect(await pressBack()).toBe(0)
    expect(address()).toBe("/taxonomy/a")
    expect(await entryShown()).toBeInTheDocument()
})

/** An item whose title a save changes, and whose read after that is held:
 * what the page shows then is not what it has read again. */
async function lateTitleUnderAForm(overrides: Partial<TProject> = {}) {
    const shown = workDetail("2026-10-01-a")
    const item = shown.item as ReturnType<typeof workItem>
    const fetch = serve(overrides, [
        [/^GET \/api\/work\/2026-10-01-a(\?|$)/, 200, shown],
        [
            /^PATCH \/api\/work\/2026-10-01-a/,
            200,
            { item: { ...item, title: "Saved title" } },
        ],
    ])
    renderApp("/work/2026-10-01-a")
    await openProperties()
    fireEvent.change(titleField()!, { target: { value: "Saved title" } })
    const save = holdRequest("PATCH", /\/api\/work\/2026-10-01-a/)
    fireEvent.click(screen.getByRole("button", { name: "Save" }))
    await save.reached
    const cancel = () => {
        const confirm = vi.spyOn(window, "confirm").mockReturnValue(true)
        try {
            fireEvent.click(screen.getByRole("button", { name: "Cancel" }))
        } finally {
            confirm.mockRestore()
        }
    }
    cancel()
    await openProperties()
    const reads = () =>
        fetch.calls.filter(
            (call) =>
                call.method === "GET" &&
                /^\/api\/work\/2026-10-01-a(\?|$)/.test(call.path)
        ).length
    return { save, cancel, reads }
}

test("TCW-253 C5: a save that answered under an open form shows when the form closes", async () => {
    const { save, cancel, reads } = await lateTitleUnderAForm()
    const before = reads()
    await save.release()
    // Not under the form, which was filled from what the page held.
    expect(reads()).toBe(before)
    const read = holdRequest("GET", /\/api\/work\/2026-10-01-a(\?|$)/)
    cancel()
    expect(
        await screen.findByRole("heading", { name: "Saved title" })
    ).toBeInTheDocument()
    await read.reached
    expect(titleField()).toBeNull()
    await read.release()
})

test("TCW-253 C5: the item's own row in the list closes the form to such a save too", async () => {
    const { save, reads } = await lateTitleUnderAForm()
    await save.release()
    const before = reads()
    fireEvent.click(await screen.findByRole("treeitem", { name: /Alpha/ }))
    expect(
        await screen.findByRole("heading", { name: "Saved title" })
    ).toBeInTheDocument()
    await waitFor(() => expect(reads()).toBe(before + 1))
})

test("TCW-253 C5: such a save is forgotten when the scope changes", async () => {
    const { save, cancel, reads } = await lateTitleUnderAForm({
        scopes: FAMILY,
    })
    await save.release()
    fireEvent.click(screen.getByRole("combobox", { name: "Scope" }))
    fireEvent.click(await screen.findByRole("option", { name: /^down/ }))
    await waitFor(() =>
        expect(screen.getByTestId("search").textContent).toBe("?scope=down")
    )
    await openProperties()
    const before = reads()
    cancel()
    await act(async () => {
        await new Promise((resolve) => setTimeout(resolve, 0))
    })
    expect(screen.queryByRole("heading", { name: "Saved title" })).toBeNull()
    expect(reads()).toBe(before)
})

test("TCW-253 C5: such a save is forgotten when its page is left", async () => {
    const { save, cancel, reads } = await lateTitleUnderAForm()
    await save.release()
    fireEvent.click(screen.getByRole("button", { name: "Taxonomy" }))
    await waitFor(() => expect(address()).toBe("/taxonomy"))
    await pressBack()
    // Read again on coming back, so this says what the project says now.
    await screen.findByRole("button", { name: "Edit" })
    await openProperties()
    const before = reads()
    cancel()
    await act(async () => {
        await new Promise((resolve) => setTimeout(resolve, 0))
    })
    expect(screen.queryByRole("heading", { name: "Saved title" })).toBeNull()
    expect(reads()).toBe(before)
})

test.each(["Cancel", "Save"])(
    "TCW-253 C5: %s uses up such a save, so a later Cancel reads nothing",
    async (button) => {
        const { save, cancel, reads } = await lateTitleUnderAForm()
        await save.release()
        const before = reads()
        if (button === "Save") {
            fireEvent.change(titleField()!, { target: { value: "Again" } })
            fireEvent.click(screen.getByRole("button", { name: "Save" }))
        } else cancel()
        await waitFor(() => expect(reads()).toBe(before + 1))
        await openProperties()
        cancel()
        await act(async () => {
            await new Promise((resolve) => setTimeout(resolve, 0))
        })
        expect(reads()).toBe(before + 1)
    }
)

test("TCW-253 C6: an entry's save that answers under the form for a new one shows when that closes", async () => {
    let status = "Supported"
    const fetch = serveCaps([200, ONE_WARNING])
    const inner = globalThis.fetch
    globalThis.fetch = (async (input: unknown, init?: RequestInit) => {
        const answer = await inner(input as RequestInfo, init)
        if (init?.method === "PATCH") status = "Partial"
        const path = String(input)
        if (path !== "/api/capabilities/a" || (init?.method ?? "GET") !== "GET")
            return answer
        const found = (await answer.json()) as Record<string, unknown>
        return new Response(
            JSON.stringify({
                ...found,
                capability: {
                    ...CAPS[0],
                    name: `Cap A (${status})`,
                },
            }),
            { status: 200 }
        )
    }) as unknown as typeof globalThis.fetch
    const hold = await saveAHeld()
    const confirm = vi.spyOn(window, "confirm").mockReturnValue(true)
    try {
        fireEvent.click(
            screen.getByRole("button", { name: "+ Create Capabilities" })
        )
    } finally {
        confirm.mockRestore()
    }
    await screen.findByLabelText("Path")
    const reads = () =>
        fetch.calls.filter(
            (call) =>
                call.method === "GET" && call.path === "/api/capabilities/a"
        ).length
    const before = reads()
    await hold.release()
    await waitFor(() => expect(reads()).toBeGreaterThan(before))
    fireEvent.click(screen.getByRole("button", { name: "Cancel" }))
    expect(
        await screen.findByRole("heading", { name: "Cap A (Partial)" })
    ).toBeInTheDocument()
    expect(address()).toBe("/capabilities/a")
})
test("TCW-253 C6: an entry's save that answers after its page was left reads the lists again", async () => {
    const fetch = serveCaps([200, ONE_WARNING])
    const hold = await saveAHeld()
    await leaveTo(/Cap B/)
    await waitFor(() => expect(address()).toBe("/capabilities/b"))
    const before = listPaths(fetch).length
    await hold.release()
    await waitFor(() =>
        expect(listPaths(fetch).slice(before)).toContain("/api/capabilities")
    )
    // Not the project, whose read brings the board's with it, which a Jira
    // project takes from Jira.
    await act(async () => {
        await new Promise((resolve) => setTimeout(resolve, 50))
    })
    expect(
        fetch.calls.filter((call) => call.path === "/api/project")
    ).toHaveLength(1)
})
