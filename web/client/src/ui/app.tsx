import {
    useCallback,
    useEffect,
    useLayoutEffect,
    useMemo,
    useRef,
    useState,
    type CSSProperties,
    type KeyboardEvent as ReactKeyboardEvent,
} from "react"
import {
    Button,
    Callout,
    Card,
    Flex,
    Heading,
    IconButton,
    Text,
    TextField,
} from "@radix-ui/themes"
import {
    NavigationType,
    useBeforeUnload,
    useBlocker,
    useLocation,
    useNavigate,
    type BlockerFunction,
} from "react-router"
import {
    encodePath,
    encodeRef,
    fetchJson,
    findingLines,
    isStaleWrite,
    isUnavailable,
    requestJson,
} from "../model/api"
import {
    buildWorkTree,
    pathTreeAncestors,
    pruneTree,
    sortWorkTree,
    workAncestors,
    type TSortDirection,
    type TWorkSortKey,
} from "../model/tree"
import {
    NO_STAGE,
    boardQuery,
    boardRows,
    defaultStageFilter,
    knownAssignees,
    needsAll,
    personName,
    stageShown,
} from "../model/work"
import {
    DetailView,
    EditorView,
    FacetPopover,
    SortControl,
} from "./content-views"
import { SettingsControl, Tree } from "./shared-components"
import { ScopeControl } from "./scope-control"
import {
    detailScope,
    scopeParams,
    scopeSearch,
    withScope,
    type TScopeChoice,
} from "../model/scope"
import { RefusalContext, useRefusals } from "./refusals"
import {
    labelChanges,
    labelPairs,
    labelsToRows,
    parseChoice,
    rowMatches,
    rowsToLabels,
    type TLabelRow,
} from "../model/labels"
import { beginResize, loadExpanded } from "./ui-state"
import { ProjectIdContext } from "./project-context"
import {
    AXES,
    LABELS,
    buildRecordTree,
    itemKey,
    parsePath,
    pathFor,
} from "./route-utils"
import type {
    TClientData as Data,
    TDetail as Detail,
    TDraft as Draft,
    TEditorSession as Editor,
} from "./ui-types"
import type {
    Axis,
    AxisItem,
    CapabilityDetail,
    CapabilityItem,
    CapabilityList,
    JsonRecord,
    TBoard,
    TFileContent,
    TProject,
    TScopeProject,
    TaxonomyDetail,
    TaxonomyItem,
    TaxonomyList,
    TreeNode,
    WorkDetail,
    WorkItem,
} from "../model/types"
import { WorkPage } from "./work-views"
import { LinkContext } from "./link-context"
import { tcwLinkOptions } from "../model/reference-search"
import { fullIdText, parseFullId } from "../model/identifier"
import {
    CommentBox,
    FileEditor,
    NewItemForm,
    PropertiesForm,
    TicketsView,
    type TFileSession,
} from "./work-forms"
import { DeclarationSection } from "./declaration-form"
import type { TNewFileKind } from "./work-document-tabs"

/** What the work detail pane shows in place of the item page. */
type TWorkMode =
    | null
    | { mode: "file"; session: TFileSession }
    | { mode: "properties" }
    | { mode: "new" }
    | { mode: "tickets" }

type TBoardState = {
    people: Record<string, string>
    fallback: boolean
    unavailable?: string
    projects?: TScopeProject[]
}

/** A detail read's answer and the page it was read for (`pageKey`).
 * `against`, when set, is the read of the lists (`listsRead`) it answered
 * for: the answer stops counting once they are read again, since that reads
 * it again. */
type TAnswer<T> = {
    page: string
    detail: T | null
    message: string
    against?: number
}

/** A page whose read failed. One already shown is kept, with what was typed
 * on it or in a form over it, and the notice gives the reason (TCW-246 D7).
 * Otherwise `message` is shown where the page would be. */
function failedAnswer<T>(
    page: string,
    reason: string,
    message = reason,
    against?: number
) {
    return (old: TAnswer<T> | null): TAnswer<T> =>
        old?.page === page && old.detail !== null
            ? { page, detail: old.detail, message: reason }
            : { page, detail: null, message, against }
}

/** The entry shown, with what the answer to its save says of it. What only a
 * read under a scope gives, such as `statuses`, stays until the next read. */
function savedDetail(shown: Detail, answer: JsonRecord | null): Detail {
    if (typeof answer?.coreRevision !== "string") return shown
    const noun = "term" in shown ? "term" : "capability"
    return {
        ...shown,
        ...answer,
        [noun]: {
            ...((shown as unknown as JsonRecord)[noun] as JsonRecord),
            ...(answer[noun] as JsonRecord | undefined),
        },
    } as Detail
}

/** The item shown, with the properties the answer to its save gives. What the
 * item's links to others say is kept until the next read, which counts the
 * projects the scope covers; the save's answer knows this project's alone. */
function savedItem(shown: WorkDetail, answer: unknown): WorkDetail {
    const saved = (answer as { item?: WorkItem } | null)?.item
    const item = shown.item
    if (!saved || isUnavailable(item) || saved["full-id"] !== item["full-id"])
        return shown
    return {
        ...shown,
        item: { ...saved, blocks: item.blocks, children: item.children },
    }
}

/** `shown` with the item its save's `answer` gives, when it is `page`'s. */
const withSavedItem = (
    shown: TAnswer<WorkDetail> | null,
    page: string,
    answer: unknown
) =>
    shown?.page === page && shown.detail
        ? { ...shown, detail: savedItem(shown.detail, answer) }
        : shown

/** The reads the whole page rests on. Each keeps its own failure, which
 * only its own success clears, so that the order the answers arrive in
 * decides nothing (TCW-246 D1). `Suggested` is what an axis's forms offer;
 * `Limited` is why that is the project's own entries alone. */
type TRead =
    | "project"
    | "board"
    | "taxonomy"
    | "taxonomySuggested"
    | "taxonomyLimited"
    | "capabilities"
    | "capabilitiesSuggested"
    | "capabilitiesLimited"

/** A read that has answered: what it found, or why it failed. */
type TOutcome<T> = { found: T } | { failure: string }

/** One axis's two lists: the one shown, and what the forms suggest, with why
 * only the served project's own entries are suggested, if so. */
type TAxisRead<T> = {
    shown: TOutcome<T>
    suggested: TOutcome<T>
    limited: string
}

/** Reads an axis's lists. Each is settled alone, so one that fails takes
 * nothing from the other (TCW-246 D2). When the suggestions cannot be read,
 * the served project's own list stands in for them (D3): the list shown when
 * it is that one, and otherwise a read of it. */
async function readAxis<T>(
    list: string,
    choice: TScopeChoice
): Promise<TAxisRead<T>> {
    const path = withScope(list, choice)
    const [shown, upward] = await Promise.all([
        outcome(fetchJson<T>(path)),
        outcome(fetchJson<T>(`${list}?scope=up`)),
    ])
    const limited = failureOf(upward)
    if (!limited) return { shown, suggested: upward, limited }
    const own = path === list ? shown : await outcome(fetchJson<T>(list))
    return { shown, suggested: own, limited: failureOf(own) ? "" : limited }
}

async function outcome<T>(read: Promise<T>): Promise<TOutcome<T>> {
    try {
        return { found: await read }
    } catch (error) {
        return { failure: errorText(error) }
    }
}

/** Why a read failed, or "" when it did not. */
function failureOf(read: TOutcome<unknown>): string {
    return "failure" in read ? read.failure : ""
}

/** The reasons given, each once, without the empty ones. */
function reasons(given: Array<string | undefined>): string[] {
    return [...new Set(given)].filter(
        (reason) => reason !== undefined && reason !== ""
    ) as string[]
}

/** What a read found, or null when it failed. */
function foundIn<T>(read: TOutcome<T>): T | null {
    return "found" in read ? read.found : null
}

/** The key of one page: its axis and its selection. */
function pageKey(axis: Axis, key: string): string {
    return `${axis}\u0000${key}`
}

/** A save's toast: its message, with the count of the validation issues
 * its answer carries. */
function saveMessage(message: string, response: unknown): string {
    const count = findingLines(response).length
    return count
        ? `${message} with ${count} validation issue${count === 1 ? "" : "s"}`
        : message
}

/** What an unavailable project leaves out of each axis's list, in the words
 * of the command line (`LEFT_OUT` in `tcw/tree_scope.py`, and
 * `tcw/work/cli.py`). */
const LEFT_OUT: Record<Axis, string> = {
    work: "its work items are not listed",
    taxonomy: "its taxonomy entries are not listed",
    capabilities: "its capabilities are not listed",
}

/** The scope and project a query string names, as the page writes them, so
 * that two addresses with the same one compare equal. */
function scopeOf(search: string): string {
    return scopeSearch(scopeParams(search))
}

/** What a failed read says, for the page's error line. */
function errorText(error: unknown): string {
    return error instanceof Error ? error.message : String(error)
}

export function App() {
    const location = useLocation()
    const navigate = useNavigate()
    // The scope and the project the page covers, kept in the URL's query
    // string on every path (TCW-113 Design 6.6, plan choice 14).
    const scopeKey = scopeOf(location.search)
    const scopeChoice = useMemo(() => scopeParams(scopeKey), [scopeKey])
    // Seeded from the path the page loaded with; later paths are adopted
    // where `shownPath` is compared below.
    const [axis, setAxis] = useState<Axis>(
        () => parsePath(location.pathname).axis
    )
    const [selected, setSelected] = useState<string | null>(
        () => parsePath(location.pathname).key
    )
    const [project, setProject] = useState<TProject | null>(null)
    const projectId = project?.id ?? ""
    const [data, setData] = useState<Data>({
        work: [],
        taxonomy: [],
        capabilities: [],
    })
    const [board, setBoard] = useState<TBoardState>({
        people: {},
        fallback: false,
    })
    const [filter, setFilter] = useState("")
    const [stageFilter, setStageFilter] = useState<Record<string, boolean>>({})
    const [tagFilter, setTagFilter] = useState<string[]>([])
    const [assigneeFilter, setAssigneeFilter] = useState<string[]>([])
    const [kindFilter, setKindFilter] = useState<string[]>([])
    // The Labels facet's `key = value` choices (TCW-179 spec D9.3).
    const [labelFilter, setLabelFilter] = useState<string[]>([])
    const [workSortKey, setWorkSortKey] = useState<TWorkSortKey>("name")
    const [workSortDirection, setWorkSortDirection] =
        useState<TSortDirection>("ascending")
    const [expanded, setExpanded] =
        useState<Record<Axis, Set<string>>>(loadExpanded)
    const [seenPaths, setSeenPaths] = useState<Record<Axis, Set<string>>>(
        () => ({
            work: new Set(),
            taxonomy: new Set(),
            capabilities: new Set(),
        })
    )
    const [listWidth, setListWidth] = useState(() => {
        const stored = Number.parseFloat(
            localStorage.getItem("tcw.listWidth") ?? ""
        )
        return Number.isFinite(stored) && stored >= 0.12 && stored <= 0.6
            ? stored
            : 0.28
    })
    // The last answer read for a page, one slot per axis: the page's detail
    // or why it could not be read. Storing either replaces the other, and
    // what is shown is worked out below by comparing `page` with the page
    // now shown, so an answer for another page is never drawn.
    const [workAnswer, setWorkAnswer] = useState<TAnswer<WorkDetail> | null>(
        null
    )
    const [recordAnswer, setRecordAnswer] = useState<TAnswer<Detail> | null>(
        null
    )
    const [detailVersion, setDetailVersion] = useState(0)
    const [editor, setEditor] = useState<Editor | null>(null)
    // What holds unsaved work: "form" for the open editor or form, and a
    // part of the item page each (the declaration, blocks, a comment), so
    // one part saving does not forget another.
    const [dirtyParts, setDirtyParts] = useState<ReadonlySet<string>>(
        () => new Set()
    )
    const dirty = dirtyParts.size > 0
    const markDirty = useCallback((part: string, value: boolean) => {
        setDirtyParts((old) => {
            if (old.has(part) === value) return old
            const next = new Set(old)
            if (value) next.add(part)
            else next.delete(part)
            return next
        })
    }, [])
    /** true: the open editor or form has unsaved work; false: nothing on
     * the page has any (it was saved, discarded, or left). */
    const setDirty = useCallback(
        (value: boolean) => {
            if (value) markDirty("form", true)
            else setDirtyParts((old) => (old.size ? new Set() : old))
        },
        [markDirty]
    )
    const declarationDirty = useCallback(
        (value: boolean) => markDirty("declaration", value),
        [markDirty]
    )
    const commentDirty = useCallback(
        (value: boolean) => markDirty("comment", value),
        [markDirty]
    )
    const editorRefusals = useRefusals()
    // The editor whose save is running (TCW-245 D5): an editor is saving
    // only while it is that one, so closing or replacing it ends its saving
    // state, and a late answer leaves another editor's alone.
    const [savingEditor, setSavingEditor] = useState<number | null>(null)
    // Each opening of the editor is numbered (TCW-245 D7). Written only in
    // the event handlers that open one.
    const nextEditor = useRef(1)
    const saving = editor !== null && savingEditor === editor.id
    const [errors, setErrors] = useState<string[]>([])
    const [conflict, setConflict] = useState<unknown>(null)
    const [warnings, setWarnings] = useState<string[]>([])
    const [toast, setToast] = useState("")
    // A problem after an action that otherwise succeeded, shown until the
    // page moves on: a ticket adopted whose post hook failed.
    const [problem, setProblem] = useState("")
    const [workMode, setWorkMode] = useState<TWorkMode>(null)
    // Every item, whatever the board's filters, for the fields that suggest
    // items and for `tcw://` links. Read only while something offers them.
    const [allWork, setAllWork] = useState<WorkItem[] | null>(null)
    // The taxonomy and capabilities a reference may name: the served
    // project's view, apart from the lists shown (plan choice 15).
    // Each list's `projects`, under a scope other than `own`, for the
    // notices of unavailable projects (Design 6.8).
    const [listProjects, setListProjects] = useState<{
        taxonomy?: TScopeProject[]
        capabilities?: TScopeProject[]
    }>({})
    const [pickable, setPickable] = useState<{
        taxonomy: TaxonomyItem[]
        capabilities: CapabilityItem[]
    }>({ taxonomy: [], capabilities: [] })
    // Why each read that failed did, "" or absent for one that did not.
    const [failures, setFailures] = useState<Partial<Record<TRead, string>>>({})
    const settle = useCallback(
        (answered: Partial<Record<TRead, string>>) =>
            setFailures((old) => ({ ...old, ...answered })),
        []
    )

    const showToast = useCallback((message: string) => {
        setToast(message)
        window.setTimeout(() => setToast(""), 2800)
    }, [])
    const showSaveResult = useCallback(
        (message: string, response: unknown) => {
            setWarnings(findingLines(response))
            showToast(saveMessage(message, response))
        },
        [showToast]
    )
    const confirmLeave = useCallback(
        () =>
            !dirty ||
            window.confirm("You have unsaved changes. Leave without saving?"),
        [dirty]
    )
    useBeforeUnload(
        useCallback(
            (event) => {
                if (dirty) event.preventDefault()
            },
            [dirty]
        )
    )

    const stages = useMemo(() => project?.stages ?? [], [project])
    const query = useMemo(
        () => boardQuery(needsAll(stageFilter, stages), tagFilter),
        [stageFilter, stages, tagFilter]
    )

    // Each list is read by a reader, which sets no state, and stored by an
    // applier. An answer is applied only while it is still the one asked for,
    // so a read the scope has moved past is dropped.
    const readProject = useCallback(
        () => fetchJson<TProject>("/api/project"),
        []
    )
    const applyProject = useCallback(
        (found: TProject) => {
            setProject(found)
            // A project that keeps no work has no board to fail.
            settle(
                found.axes.work ? { project: "" } : { project: "", board: "" }
            )
            setStageFilter((current) =>
                Object.keys(current).length
                    ? current
                    : defaultStageFilter(found.stages)
            )
        },
        [settle]
    )
    const readBoard = useCallback(
        (search: string) =>
            fetchJson<TBoard>(withScope(`/api/work${search}`, scopeChoice)),
        [scopeChoice]
    )
    const applyBoard = useCallback((found: TBoard) => {
        setData((old) => ({ ...old, work: boardRows(found) }))
        setBoard({
            people: found.people,
            fallback: found.fallback,
            unavailable: found.unavailable,
            projects: found.projects,
        })
    }, [])
    // The lists shown, and apart from them what the pickers offer: the
    // served project's view, `scope=up`, whatever the lists show (TCW-113
    // Design 6.6, plan choice 15).
    const readRecords = useCallback(
        async (found: TProject) => {
            const none = <T,>(empty: T): TAxisRead<T> => ({
                shown: { found: empty },
                suggested: { found: empty },
                limited: "",
            })
            const [taxonomy, capabilities] = await Promise.all([
                found.axes.taxonomy
                    ? readAxis<TaxonomyList>("/api/taxonomy", scopeChoice)
                    : none<TaxonomyList>({ terms: [] }),
                found.axes.capabilities
                    ? readAxis<CapabilityList>("/api/capabilities", scopeChoice)
                    : none<CapabilityList>({ capabilities: [] }),
            ])
            return { taxonomy, capabilities }
        },
        [scopeChoice]
    )
    // How often the two lists were read. An entry's page is read again for
    // it: not for `data`, which a board's answer replaces too, nor for its
    // list, which stays the same when it could not be read again (TCW-126).
    const [listsRead, setListsRead] = useState(0)
    const applyRecords = useCallback(
        ({
            taxonomy,
            capabilities,
        }: Awaited<ReturnType<typeof readRecords>>) => {
            // What a failed read would have replaced is left as it was.
            const terms = foundIn(taxonomy.shown)
            const records = foundIn(capabilities.shown)
            setListsRead((count) => count + 1)
            setData((old) => ({
                ...old,
                taxonomy: terms ? terms.terms : old.taxonomy,
                capabilities: records ? records.capabilities : old.capabilities,
            }))
            setListProjects((old) => ({
                taxonomy: terms ? terms.projects : old.taxonomy,
                capabilities: records ? records.projects : old.capabilities,
            }))
            setPickable((old) => ({
                taxonomy: foundIn(taxonomy.suggested)?.terms ?? old.taxonomy,
                capabilities:
                    foundIn(capabilities.suggested)?.capabilities ??
                    old.capabilities,
            }))
            settle({
                taxonomy: failureOf(taxonomy.shown),
                capabilities: failureOf(capabilities.shown),
                taxonomySuggested: failureOf(taxonomy.suggested),
                capabilitiesSuggested: failureOf(capabilities.suggested),
                taxonomyLimited: taxonomy.limited,
                capabilitiesLimited: capabilities.limited,
            })
        },
        [settle]
    )
    // The number of the newest read of the lists. One that a newer read has
    // overtaken is dropped, so a save's read cannot put back an older scope's
    // lists, or their failure (TCW-246 D1).
    const newestRecords = useRef(0)
    /** Reads the lists again, and says why one of them could not be read,
     * or "". Suggestions that could not be read are no list (TCW-246 D6). */
    const loadRecords = useCallback(
        async (found: TProject) => {
            const mine = (newestRecords.current += 1)
            const read = await readRecords(found)
            if (mine !== newestRecords.current) return ""
            applyRecords(read)
            return (
                failureOf(read.taxonomy.shown) ||
                failureOf(read.capabilities.shown)
            )
        },
        [readRecords, applyRecords]
    )

    // Asking for a read again raises its number, which the effects below
    // answer to: they drop an answer once a newer read has started.
    const [projectReads, setProjectReads] = useState(0)
    const [boardReads, setBoardReads] = useState(0)
    const reloadBoard = useCallback(
        () => setBoardReads((count) => count + 1),
        []
    )

    // The project and its lists, again whenever the scope changes.
    useEffect(() => {
        let stale = false
        // Overtakes a read of the lists now running, whoever started it.
        newestRecords.current += 1
        readProject()
            .then((found) => {
                if (stale) return
                applyProject(found)
                return loadRecords(found)
            })
            .catch((error: unknown) => {
                if (!stale) settle({ project: errorText(error) })
            })
        return () => {
            stale = true
        }
    }, [readProject, applyProject, loadRecords, settle, projectReads])
    // The board, again when its query changes: a terminal stage ticked or
    // unticked, or the ticked tags, which the backend matches.
    useEffect(() => {
        if (!project?.axes.work) return
        let stale = false
        readBoard(query)
            .then((found) => {
                if (stale) return
                applyBoard(found)
                settle({ board: "" })
            })
            .catch((error: unknown) => {
                if (!stale) settle({ board: errorText(error) })
            })
        return () => {
            stale = true
        }
    }, [readBoard, applyBoard, project, query, settle, boardReads])
    useEffect(() => {
        localStorage.setItem(
            "tcw.treeExpanded",
            JSON.stringify(
                Object.fromEntries(
                    AXES.map((candidate) => [
                        candidate,
                        [...expanded[candidate]],
                    ])
                )
            )
        )
    }, [expanded])
    useEffect(() => {
        localStorage.setItem("tcw.listWidth", String(listWidth))
    }, [listWidth])
    // The browser's back and forward buttons. With unsaved work they are
    // held before they happen and asked about; `navigateTo` asks before its
    // own moves, so only a move from history (`POP`) is held here. Refusing
    // undoes nothing, since nothing has moved.
    const blocker = useBlocker(
        useCallback<BlockerFunction>(
            ({ currentLocation, nextLocation, historyAction }) =>
                dirty &&
                historyAction === NavigationType.Pop &&
                (currentLocation.pathname !== nextLocation.pathname ||
                    scopeOf(currentLocation.search) !==
                        scopeOf(nextLocation.search)),
            [dirty]
        )
    )
    useEffect(() => {
        if (blocker.state !== "blocked") return
        if (confirmLeave()) blocker.proceed()
        else blocker.reset()
    }, [blocker, confirmLeave])
    // The stage of the file last opened in the editor, so that the item's
    // page comes back on that stage's tab rather than on the item's own.
    const [fileStage, setFileStage] = useState<{
        folder: string
        stage: string
    } | null>(null)

    // A path the page did not move to itself (back, forward, a held move let
    // through) is adopted while rendering: the page it names is shown, and
    // what belonged to the page left is dropped, the remembered file stage
    // among it, as `navigateTo` drops it. A path `navigateTo` pushed
    // already matches `axis` and `selected`, so only `shownPath` moves.
    const [shownPath, setShownPath] = useState(location.pathname)
    // The scope is adopted the same way (TCW-249): a form or an editor open
    // under another one is closed, as the scope control closes it before it
    // moves.
    const [shownScope, setShownScope] = useState(scopeKey)
    if (scopeKey !== shownScope) {
        setShownScope(scopeKey)
        setEditor(null)
        setWorkMode(null)
        setDirty(false)
    }
    if (location.pathname !== shownPath) {
        setShownPath(location.pathname)
        const route = parsePath(location.pathname)
        if (route.axis !== axis || route.key !== selected) {
            setFileStage(null)
            setProblem("")
            setWarnings([])
            setEditor(null)
            setWorkMode(null)
            setDirty(false)
            setAxis(route.axis)
            setSelected(route.key)
        }
    }

    // The visit: a number that goes up whenever the page shown changes (its
    // axis, its selection or its scope), whatever changed it, and whenever
    // a work form opens on it or closes (TCW-245 D7): a work form's
    // callbacks, and a read that opens one, must not act on a form opened
    // after them, even one opened in its place on the same page. A
    // request's answer changes the page only while the visit it started in
    // is still the current one (TCW-245 D1, D2). Adopted while rendering, as
    // `shownPath` is, so no render is applied with the new page and the old
    // number; copied into `current` by a layout effect for the code that
    // runs after an `await`, since a ref may not be written while rendering.
    const objectNow = pageKey(axis, selected ?? "")
    const pageNow = `${objectNow}\u0000${scopeKey}`
    const [shownPage, setShownPage] = useState(pageNow)
    // `workMode` is a new object each time a form opens (`enterWorkMode`),
    // so a form closed and opened again is a change too.
    const [shownForm, setShownForm] = useState(workMode)
    const [visit, setVisit] = useState(0)
    // The answer to a save of the item shown, when it came while a form was
    // open over the item. The page takes it when that form closes, whatever
    // closed it, and reads the item again. Not before, since the form was
    // filled from the page (TCW-253 D3). Another page or scope reads its own.
    const [lateSave, setLateSave] = useState<{ response: unknown } | null>(null)
    if (lateSave && pageNow !== shownPage) setLateSave(null)
    else if (lateSave && workMode === null) {
        setLateSave(null)
        setWorkAnswer((current) =>
            withSavedItem(current, objectNow, lateSave.response)
        )
        setDetailVersion((count) => count + 1)
    }
    if (pageNow !== shownPage || workMode !== shownForm) {
        setShownPage(pageNow)
        setShownForm(workMode)
        setVisit((count) => count + 1)
    }
    const openEditor = editor?.id ?? null
    const formOpen = workMode !== null
    const current = useRef({
        visit,
        object: objectNow,
        formOpen,
        scope: scopeKey,
        editor: openEditor,
    })
    useLayoutEffect(() => {
        current.current = {
            visit,
            object: objectNow,
            formOpen,
            scope: scopeKey,
            editor: openEditor,
        }
    })
    /** Whether the page shown is still the one of the visit `started`, and,
     * when `editorId` is given, that editor is still the one open (D7). */
    const isCurrent = (started: number, editorId?: number) =>
        current.current.visit === started &&
        (editorId === undefined || current.current.editor === editorId)

    // A work item is read by its folder whether or not the board holds it:
    // the filters may hide it, and a Jira key in the URL names it too. The
    // answer carries the folder, and a key is replaced by it.
    useEffect(() => {
        if (axis !== "work" || !selected) return
        let stale = false
        // The scope decides its `children` and `blocks` (Design 3.3).
        void fetchJson<WorkDetail>(
            withScope(
                `/api/work/${encodeRef(selected)}`,
                detailScope(
                    scopeChoice,
                    parseFullId(selected)?.project ?? projectId
                )
            )
        )
            .then((found) => {
                if (stale) return
                // The key the page is kept at: the folder of this project's
                // item, the full identifier of another's (Design 6.3). The
                // answer is stored under it, so the page shows it at once.
                const owner = parseFullId(selected)?.project ?? projectId
                const key =
                    owner === projectId
                        ? found.folder
                        : fullIdText(owner, "work", found.folder)
                setWorkAnswer({
                    page: pageKey("work", key),
                    detail: found,
                    message: "",
                })
                if (key !== selected) {
                    setSelected(key)
                    navigate(pathFor("work", key) + scopeKey, {
                        replace: true,
                    })
                }
            })
            .catch((error: unknown) => {
                if (stale) return
                setWorkAnswer(
                    failedAnswer(pageKey("work", selected), errorText(error))
                )
            })
        return () => {
            stale = true
        }
    }, [axis, selected, detailVersion, scopeChoice]) // eslint-disable-line react-hooks/exhaustive-deps

    // What an unavailable project leaves out of the list shown (Design
    // 1.8). On the board, one the project filter does not keep is read only
    // for the kept items' children and blocks (Design 3.3).
    const leftOut = (id: string) =>
        axis === "work" && scopeChoice.project && scopeChoice.project !== id
            ? "its items are not counted in children and blocks"
            : LEFT_OUT[axis]

    // A term or capability of the served project is read when the list
    // shown holds it, and its page is cleared when the list no longer does.
    // When the list could not be read it cannot say, so the entry is read:
    // another entry's broken file does not hide this one (TCW-252).
    // Another project's is read by its full identifier whether or not the
    // list holds it: under `down` the list shows an override's original,
    // and a status line links to the override (Design 6.4, 6.9).
    const selectedOwner = selected ? parseFullId(selected)?.project : undefined
    const elsewhere = Boolean(
        projectId && selectedOwner && selectedOwner !== projectId
    )
    const listed =
        axis !== "work" &&
        selected !== null &&
        (data[axis] as AxisItem[]).some(
            (item) => itemKey(axis, item, projectId) === selected
        )
    const entryRead =
        listed ||
        elsewhere ||
        (axis !== "work" && selected !== null && Boolean(failures[axis]))
    // The page a detail is read for, or none: a work item whenever one is
    // chosen; a term or capability by the rule above.
    const detailPage =
        selected === null
            ? null
            : axis === "work"
              ? pageKey("work", selected)
              : entryRead
                ? pageKey(axis, selected)
                : null
    const shownAnswer =
        detailPage === null
            ? null
            : axis === "work"
              ? workAnswer?.page === detailPage
                  ? workAnswer
                  : null
              : recordAnswer?.page === detailPage &&
                  (recordAnswer.against === undefined ||
                      recordAnswer.against === listsRead)
                ? recordAnswer
                : null
    const workDetail =
        axis === "work" ? ((shownAnswer?.detail as WorkDetail) ?? null) : null
    const detail =
        axis !== "work" ? ((shownAnswer?.detail as Detail) ?? null) : null
    const detailError = shownAnswer?.message ?? ""
    // The page shown stands though its last read failed (TCW-246 D7).
    const outdated = shownAnswer?.detail ? detailError : ""
    // What the page says could not be read (D4), each reason once.
    const unread = reasons([
        failures.project,
        failures.board,
        failures.taxonomy,
        failures.capabilities,
        failures.taxonomySuggested,
        failures.capabilitiesSuggested,
    ])
    const failed = unread.length > 0 || outdated !== ""
    const listUnread = Boolean(
        failures.project || failures[axis === "work" ? "board" : axis]
    )
    const loadingDetail = detailPage !== null && shownAnswer === null
    const listRead = elsewhere ? null : listsRead
    useEffect(() => {
        if (axis === "work" || !selected || !entryRead) return
        let stale = false
        const page = pageKey(axis, selected)
        void fetchJson<Detail>(
            withScope(
                `/api/${axis}/${encodeRef(selected)}`,
                detailScope(scopeChoice, selectedOwner ?? projectId)
            )
        )
            .then((found) => {
                if (stale) return
                setRecordAnswer({ page, detail: found, message: "" })
            })
            .catch((error: unknown) => {
                if (stale) return
                // Said on the entry's own page, and nowhere else (TCW-246
                // D5). A listed entry's is tied to the read of the lists it
                // answered for: a newer one reads the entry again, and the
                // page shows that read loading.
                const reason = errorText(error)
                setRecordAnswer(
                    listed
                        ? failedAnswer(
                              page,
                              reason,
                              `Failed to load: ${reason}`,
                              elsewhere ? undefined : listsRead
                          )
                        : failedAnswer(page, reason)
                )
            })
        return () => {
            stale = true
        }
        // A list reload reads the served project's entry again, after a
        // save; another project's, which nothing here writes, is read once.
        // `detailVersion` is the page's own Retry, or a save's.
        // eslint-disable-next-line react-hooks/exhaustive-deps
    }, [
        axis,
        selected,
        entryRead,
        listRead,
        projectId,
        scopeChoice,
        detailVersion,
    ])

    // Only views that offer items to choose read every item: the forms
    // and editors, and an item page whose record is edited here. The
    // tickets view offers none.
    const wantsAll = Boolean(
        axis === "work" &&
        project?.axes.work &&
        (workMode !== null
            ? workMode.mode !== "tickets"
            : workDetail !== null && project.recordOwner === "local")
    )
    useEffect(() => {
        if (!wantsAll || allWork !== null) return
        let stale = false
        fetchJson<TBoard>("/api/work?all=1")
            .then((found) => {
                if (!stale) setAllWork(boardRows(found))
            })
            .catch(() => {
                // The board's rows of the served project alone: under a
                // scope the board holds other projects' items too.
                if (!stale)
                    setAllWork(
                        data.work.filter((item) => item.owner === projectId)
                    )
            })
        return () => {
            stale = true
        }
    }, [wantsAll, allWork]) // eslint-disable-line react-hooks/exhaustive-deps
    const links = useMemo(
        () =>
            tcwLinkOptions({
                projectId,
                work: allWork ?? data.work,
                ...pickable,
            }),
        [allWork, data, pickable, projectId]
    )

    const readFile = useCallback(
        (path: string) =>
            fetchJson<TFileContent>(
                `/api/work/${encodeRef(selected ?? "")}/files/${encodePath(path)}`
            ),
        [selected]
    )

    // False when the user chose to stay on a page with unsaved changes.
    // `saved` is for a form that has just saved its work: the `dirty` this
    // render holds is still the form's, so asking would offer to discard
    // what is already saved.
    const navigateTo = (
        nextAxis: Axis,
        key: string | null,
        saved = false
    ): boolean => {
        if (!saved && !confirmLeave()) return false
        setFileStage(null)
        setProblem("")
        // A save's warnings belong to the page saved (TCW-219); a move
        // that should show them on the page it goes to sets them after it.
        setWarnings([])
        setEditor(null)
        setWorkMode(null)
        setDirty(false)
        setErrors([])
        setConflict(null)
        setAxis(nextAxis)
        setSelected(key)
        navigate(pathFor(nextAxis, key) + scopeKey)
        if (key) {
            const ancestors =
                nextAxis === "work"
                    ? workAncestors(
                          data.work.find(
                              (item) => itemKey("work", item, projectId) === key
                          )?.["full-id"] ?? "",
                          data.work
                      )
                    : pathTreeAncestors(
                          buildRecordTree(
                              nextAxis,
                              data[nextAxis] as AxisItem[],
                              projectId
                          ),
                          key
                      )
            setExpanded((old) => ({
                ...old,
                [nextAxis]: new Set([...old[nextAxis], ...ancestors]),
            }))
        }
        return true
    }

    // Leaving the page is asked about once, by navigateTo; staying keeps
    // both the unsaved work and the filter as they were.
    const updateFilter = (value: string) => {
        if (navigateTo(axis, null)) setFilter(value)
    }

    const visible = useCallback(
        (item: AxisItem) => {
            if (axis === "work") {
                const work = item as WorkItem
                if (!stageShown(work, stageFilter)) return false
                if (
                    assigneeFilter.length &&
                    !assigneeFilter.includes(work.assignee ?? "")
                )
                    return false
            }
            if (
                axis === "taxonomy" &&
                kindFilter.length &&
                !kindFilter.includes((item as TaxonomyItem).kind ?? "")
            )
                return false
            if (
                axis === "taxonomy" &&
                labelFilter.length &&
                !rowMatches(item as TaxonomyItem, labelFilter.map(parseChoice))
            )
                return false
            return (
                !filter ||
                JSON.stringify(item)
                    .toLowerCase()
                    .includes(filter.toLowerCase())
            )
        },
        [axis, assigneeFilter, filter, kindFilter, labelFilter, stageFilter]
    )

    const currentItems = data[axis] as AxisItem[]
    // A choice still ticked is always offered, so it can be unticked when
    // the terms carrying it are no longer listed.
    const labelOptions = useMemo(
        () =>
            [
                ...new Set([
                    ...labelPairs(data.taxonomy as TaxonomyItem[]),
                    ...labelFilter,
                ]),
            ].sort(),
        [data.taxonomy, labelFilter]
    )
    const tree = useMemo(() => {
        const built =
            axis === "work"
                ? sortWorkTree(
                      buildWorkTree(data.work),
                      workSortKey,
                      workSortDirection,
                      stages.map((row) => row.name),
                      project?.scales.priority ?? []
                  )
                : buildRecordTree(axis, currentItems, projectId)
        const filtering = Boolean(
            filter ||
            kindFilter.length ||
            (axis === "taxonomy" && labelFilter.length) ||
            (axis === "work" &&
                (assigneeFilter.length ||
                    Object.values(stageFilter).some((ticked) => !ticked)))
        )
        if (!filtering)
            return {
                nodes: built as Array<TreeNode<AxisItem>>,
                forced: new Set<string>(),
            }
        const pruned = pruneTree(built as Array<TreeNode<AxisItem>>, visible)
        return {
            nodes: pruned.nodes,
            forced: filter ? pruned.forceExpand : new Set<string>(),
        }
    }, [
        axis,
        assigneeFilter.length,
        currentItems,
        data.work,
        filter,
        kindFilter.length,
        labelFilter.length,
        project,
        projectId,
        stageFilter,
        stages,
        visible,
        workSortDirection,
        workSortKey,
    ])
    const effectiveExpanded = useMemo(
        () => new Set([...expanded[axis], ...tree.forced]),
        [axis, expanded, tree.forced]
    )
    // A parent row opens the first time it appears, and is remembered as
    // seen so a later collapse sticks. Done while rendering, so the tree is
    // never drawn with it closed; the next render finds nothing unseen.
    const unseenParents = useMemo(() => {
        const parents: string[] = []
        const collect = (nodes: Array<TreeNode<AxisItem>>) =>
            nodes.forEach((node) => {
                if (node.children.length) {
                    parents.push(node.path)
                    collect(node.children)
                }
            })
        collect(tree.nodes)
        return parents.filter((path) => !seenPaths[axis].has(path))
    }, [axis, seenPaths, tree.nodes])
    if (unseenParents.length) {
        setSeenPaths((old) => ({
            ...old,
            [axis]: new Set([...old[axis], ...unseenParents]),
        }))
        setExpanded((old) => ({
            ...old,
            [axis]: new Set([...old[axis], ...unseenParents]),
        }))
    }

    const stageKind = useMemo(
        () => new Map(stages.map((row) => [row.name, row.kind])),
        [stages]
    )
    const workRowClass = useCallback(
        (item: AxisItem) => {
            const work = item as WorkItem
            const kind = work.stage ? stageKind.get(work.stage) : undefined
            return `st-${work.unread || !kind ? "none" : kind}`
        },
        [stageKind]
    )

    const setDraft = (key: string, value: unknown) => {
        setEditor((current) =>
            current
                ? ({
                      ...current,
                      draft: { ...current.draft, [key]: value },
                  } as Editor)
                : current
        )
        setDirty(true)
    }

    const enterCreate = () => {
        if (axis === "work") return
        // Like every other way of leaving, it asks first (TCW-245 D6).
        if (!confirmLeave()) return
        const draft =
            axis === "taxonomy"
                ? {
                      name: "",
                      kind: "Vocabulary",
                      slug: "",
                      parent: "",
                      vocabulary: [],
                      description: "",
                      body: "",
                  }
                : { path: "", name: "", status: "Missing", body: "" }
        // The entry shown stays selected: the form has that page's address,
        // and closes to it (TCW-253 D1).
        setEditor({ mode: "create", id: nextEditor.current++, axis, draft })
        setDirty(false)
        setErrors([])
        setConflict(null)
        // As `enterWorkMode` does: the last save's warnings end with its
        // page (TCW-219).
        setWarnings([])
    }

    const enterCore = () => {
        if (!detail || axis === "work") return
        let draft: Draft
        let ref: string
        let revision: string
        let bodyNote = false
        if (axis === "taxonomy") {
            const payload = detail as TaxonomyDetail
            const term = payload.term
            draft = {
                name: term.name ?? "",
                kind: term.kind ?? "Vocabulary",
                relates_to: term.relates_to ?? [],
                vocabulary: term.vocabulary ?? [],
                labels: labelsToRows(term.labels),
                body: term.description ?? "",
            }
            ref = itemKey("taxonomy", term, projectId)
            revision = payload.coreRevision
        } else {
            const payload = detail as CapabilityDetail
            const capability = payload.capability
            // The declared description, not the combined body, which also
            // holds attached documents or an inherited description: sending
            // that back would write them into this one (TCW-112 Design 4.5).
            const declared = payload.declaredDescription ?? ""
            draft = {
                ...(capability.fields ?? {}),
                body: declared,
            }
            bodyNote = (capability.body ?? "") !== declared
            ref = itemKey("capabilities", capability, projectId)
            revision = payload.coreRevision
        }
        setEditor({
            mode: "core",
            id: nextEditor.current++,
            axis,
            ref,
            revision,
            draft,
            original: structuredClone(draft),
            bodyNote,
        })
        setDirty(false)
        setErrors([])
        setConflict(null)
        setWarnings([]) // as in enterCreate
    }

    const cancelEditor = () => {
        if (dirty && !window.confirm("You have unsaved changes. Discard them?"))
            return
        setEditor(null)
        setDirty(false)
        setErrors([])
        setConflict(null)
    }

    const save = async () => {
        if (!editor || saving) return
        if (editorRefusals.pending.length) {
            setErrors(editorRefusals.pending)
            return
        }
        // The answer belongs to this visit and this opening of the editor
        // (TCW-245 D2, D7); `opened` is the editor as Save found it.
        const opened = editor
        const started = visit
        const startScope = scopeKey
        const readLists = async () => {
            const failure = project && (await loadRecords(project))
            if (failure)
                showToast(
                    `Saved, but the lists could not be read again: ${failure}`
                )
        }
        setSavingEditor(opened.id)
        setErrors([])
        setConflict(null)
        // Whether the save succeeded and the lists should be read again.
        let saved = false
        try {
            let path: string
            let method: "POST" | "PATCH"
            let body: JsonRecord
            let label: string
            if (opened.mode === "create") {
                const draft = opened.draft
                method = "POST"
                label = `${LABELS[opened.axis]} created`
                if (opened.axis === "taxonomy") {
                    if (!String(draft.name ?? "").trim()) {
                        setErrors(["Name is required"])
                        return
                    }
                    path = "/api/taxonomy"
                    body = compact({
                        name: String(draft.name).trim(),
                        kind: draft.kind,
                        slug: draft.slug,
                        parent: draft.parent,
                        // Only a Feature has a vocabulary.
                        vocabulary:
                            draft.kind === "Feature"
                                ? draft.vocabulary
                                : undefined,
                        description: draft.body,
                        labels: (draft.labels as TLabelRow[] | undefined)
                            ?.length
                            ? rowsToLabels(draft.labels as TLabelRow[])
                            : undefined,
                    })
                } else {
                    if (!String(draft.path ?? "").trim()) {
                        setErrors(["Path is required"])
                        return
                    }
                    path = "/api/capabilities"
                    body = compact({
                        path: String(draft.path).trim(),
                        name: draft.name,
                        status: draft.status,
                        body: draft.body,
                    })
                }
            } else {
                const fields: JsonRecord = {}
                for (const [key, value] of Object.entries(opened.draft)) {
                    if (
                        key !== "body" &&
                        key !== "labels" &&
                        JSON.stringify(value) !==
                            JSON.stringify(opened.original[key])
                    )
                        fields[key] = value
                }
                if (opened.axis === "taxonomy" && opened.draft.labels) {
                    // Only the keys that changed, a removed one as null
                    // (TCW-179 spec D9.2).
                    const changes = labelChanges(
                        rowsToLabels(
                            (opened.original.labels as TLabelRow[]) ?? []
                        ),
                        rowsToLabels(opened.draft.labels as TLabelRow[])
                    )
                    if (Object.keys(changes).length) fields.labels = changes
                }
                if (opened.axis === "capabilities") {
                    for (const key of [
                        "Feature",
                        "Blocked by",
                        "Superseded by",
                    ])
                        if (fields[key] === "") fields[key] = null
                }
                method = "PATCH"
                label = "Saved"
                path = `/api/${opened.axis}/${encodeRef(opened.ref)}`
                body = { revision: opened.revision, fields }
                if (opened.draft.body !== opened.original.body)
                    body.body = opened.draft.body
            }
            const result = await requestJson<JsonRecord>(path, method, body)
            // Taken once, before any state changes: a page left, or this
            // editor closed, since Save was clicked gets only the toast and
            // the lists (TCW-245 D2).
            if (!isCurrent(started, opened.id)) {
                if (!result.ok) return
                showToast(saveMessage(label, result.data))
                // The entry shown is read again with the lists. Under another
                // scope they are read as it shows them, since `readLists` is
                // the old scope's. Its own read of them may have been
                // answered before the save was (TCW-249 D3).
                if (current.current.scope === startScope) void readLists()
                else setProjectReads((count) => count + 1)
                return
            }
            if (opened.mode === "core" && isStaleWrite(result)) {
                setConflict({ local: structuredClone(opened.draft) })
                return
            }
            if (!result.ok) {
                setErrors([
                    result.error ||
                        `${opened.mode === "create" ? "Create" : "Save"} failed (${result.status})`,
                ])
                return
            }
            saved = true
            const record =
                opened.mode !== "create"
                    ? null
                    : opened.axis === "taxonomy"
                      ? (result.data?.term as TaxonomyItem | undefined)
                      : (result.data?.capability as CapabilityItem | undefined)
            if (record?.["full-id"]) {
                // A new record's page opens (TCW-245 D4). After moving,
                // which clears the warnings, so they show on that page, as
                // a new work item's do (TCW-219 D3).
                navigateTo(
                    opened.axis,
                    itemKey(opened.axis, record, projectId),
                    true
                )
                showSaveResult(label, result.data)
            } else {
                // The saved record and its revision at once, not only when
                // the page is read again: an editor opened before that would
                // start from the old text and be refused as stale (TCW-249
                // D4). A read of it under way may have been answered before
                // this save, and would put the old record back, so it is
                // dropped and the record read again.
                if (opened.mode === "core") {
                    setDetailVersion((count) => count + 1)
                    const page = pageKey(opened.axis, opened.ref)
                    setRecordAnswer((current) =>
                        current?.page === page && current.detail
                            ? {
                                  ...current,
                                  detail: savedDetail(
                                      current.detail,
                                      result.data
                                  ),
                              }
                            : current
                    )
                }
                showSaveResult(label, result.data)
                setEditor(null)
                setDirty(false)
            }
        } catch (error) {
            if (isCurrent(started, opened.id)) setErrors([errorText(error)])
        } finally {
            setSavingEditor((running) =>
                running === opened.id ? null : running
            )
        }
        // Read outside the save's own error handling (TCW-245 D4): a list
        // read that fails is not a failed save, and must not leave a create
        // form open for a second Save.
        if (saved) await readLists()
    }

    const refreshConflict = async () => {
        if (!editor) return
        if (
            !window.confirm(
                "Replace your draft with the current server version?"
            )
        )
            return
        setEditor(null)
        setDirty(false)
        setConflict(null)
        if (project) await loadRecords(project)
    }

    const retryDetail = () => setDetailVersion((count) => count + 1)
    /** The notice's Retry: everything it may be speaking of. */
    const reloadAll = () => {
        setProjectReads((count) => count + 1)
        reloadBoard()
        if (outdated) retryDetail()
    }
    const kept = project ? project.axes[axis] : true
    const assignees = knownAssignees(data.work, project?.user ?? null)
    const people = { ...(project?.people ?? {}), ...board.people }
    const references = {
        projectId,
        ...data,
        ...pickable,
        work: allWork ?? data.work,
        people,
        user: project?.user ?? null,
    }
    // In filesystem mode the item record is the files' own and editable;
    // when the backend owns it, only the stage files are edited here.
    // Another project's item is read here and changed nowhere (TCW-113
    // Design 6.7): its owner is the project its key names.
    const ownsItem =
        (parseFullId(selected ?? "")?.project ?? projectId) === projectId
    const ownsRecord = project?.recordOwner === "local" && ownsItem

    const leaveWorkMode = () => {
        if (!confirmLeave()) return
        setWorkMode(null)
        setDirty(false)
    }
    const workSaved = (message: string, response: unknown) => {
        showSaveResult(message, response)
        setLateSave(null)
        // As a saved entry's record is (TCW-249 D4).
        setWorkAnswer((current) => withSavedItem(current, objectNow, response))
        // A form that replaced the page is done; a part of the page (the
        // declaration, blocks, a comment) clears its own unsaved state, and
        // the other parts keep theirs.
        if (workMode !== null) setDirty(false)
        setWorkMode(null)
        // Something was saved, so the full list may have changed.
        setAllWork(null)
        retryDetail()
        reloadBoard()
    }
    /** What a save, create or adoption that answers after its page was left
     * still does (TCW-245 D2): its toast, and the item lists read again,
     * under the scope now shown. That scope's own read may have been
     * answered before the save was (TCW-249 D3). */
    const lateWorkAnswer = (
        toast: string,
        startObject?: string,
        response?: unknown
    ) => {
        showToast(toast)
        setAllWork(null)
        reloadBoard()
        // A save whose form was closed, or whose page part (a comment, the
        // declaration) was hidden by a form since closed, while its item
        // stayed on the page, under whatever scope: read it again to show
        // what was saved. Not while another form is open over it: then the
        // answer waits for that form to close.
        if (startObject === undefined || current.current.object !== startObject)
            return
        if (current.current.formOpen) setLateSave({ response })
        else retryDetail()
    }
    /** `onCurrent` while visit `bound` is still the current one, else
     * `onLate`. A work form closed, or replaced by another, ends its visit
     * (D7), so its late callbacks take `onLate` even on the same page. For the callbacks a form calls after its own request
     * (TCW-245 D3): each is an arrow made while rendering, holding that
     * render's visit, and calls this only when the form calls it. */
    const onVisit = (
        bound: number,
        onCurrent: () => void,
        onLate?: () => void
    ) => (current.current.visit === bound ? onCurrent : onLate)?.()
    const workSavedIn = (
        bound: number,
        startObject: string,
        message: string,
        response: unknown
    ) =>
        onVisit(
            bound,
            () => workSaved(message, response),
            () =>
                lateWorkAnswer(
                    saveMessage(message, response),
                    startObject,
                    response
                )
        )
    /** Replace the item page with a form, after asking when anything on
     * the page is unsaved, since the page's drafts go with it. */
    const enterWorkMode = (mode: TWorkMode, asked = false) => {
        if (!asked && !confirmLeave()) return false
        setWorkMode(mode)
        setDirty(false)
        setWarnings([])
        setProblem("")
        return true
    }
    const openFile = async (stage: string, path: string) => {
        if (!selected || !confirmLeave()) return
        const started = visit
        try {
            const found = await readFile(path)
            // A page left meanwhile gets no form (TCW-245 D2).
            if (!isCurrent(started)) return
            const row = stages.find((candidate) => candidate.name === stage)
            // Asked above, before the read.
            enterWorkMode(
                {
                    mode: "file",
                    session: {
                        folder: selected,
                        stage,
                        path,
                        revision: found.revision,
                        content: found.content,
                        verdict:
                            Boolean(row?.verdict) &&
                            /\/round-\d+\.md$/.test(path),
                    },
                },
                true
            )
            setFileStage({ folder: selected, stage })
        } catch (error) {
            showToast(`Could not open ${path}: ${errorText(error)}`)
        }
    }
    const newFile = async (stage: string, kind: TNewFileKind) => {
        if (!selected || !confirmLeave()) return
        const started = visit
        const result = await requestJson<{ path: string; template: string }>(
            `/api/work/${encodeRef(selected)}/files`,
            "POST",
            { stage, kind }
        )
        if (!result.ok || !result.data) {
            showToast(result.error || `Could not start a new ${kind}`)
            return
        }
        // A page left meanwhile gets no form (TCW-245 D2).
        if (!isCurrent(started)) return
        const row = stages.find((candidate) => candidate.name === stage)
        // Asked above, before the request.
        enterWorkMode(
            {
                mode: "file",
                session: {
                    folder: selected,
                    stage,
                    path: result.data.path,
                    revision: null,
                    content: result.data.template,
                    verdict: kind === "round" && Boolean(row?.verdict),
                },
            },
            true
        )
        setFileStage({ folder: selected, stage })
    }
    // The header's buttons stay shown while their own form is open. A
    // second click does not open it again: that would end the running
    // create's or adoption's visit while the user stays on its form
    // (TCW-245 D7), and keep the draft of a form the user agreed to discard.
    const openNewItem = () => {
        if (workMode?.mode !== "new") enterWorkMode({ mode: "new" })
    }
    const openTickets = () => {
        if (workMode?.mode !== "tickets") enterWorkMode({ mode: "tickets" })
    }

    return (
        <ProjectIdContext.Provider value={projectId}>
            <LinkContext.Provider value={links}>
                <header className="topbar">
                    <div>
                        <Heading as="h1" size="6">
                            TCW{project ? ` · ${project.id}` : ""}
                        </Heading>
                        <Text as="p" color="gray" size="2">
                            {data.taxonomy.length} taxonomy ·{" "}
                            {data.capabilities.length} capabilities ·{" "}
                            {data.work.length} work items
                        </Text>
                    </div>
                    <nav className="tabs" aria-label="TCW views">
                        {AXES.map((candidate) => (
                            <Button
                                type="button"
                                key={candidate}
                                className={`tab${axis === candidate ? " active" : ""}`}
                                variant={axis === candidate ? "solid" : "soft"}
                                onClick={() => navigateTo(candidate, null)}
                            >
                                {LABELS[candidate]}
                            </Button>
                        ))}
                        {project && (
                            <ScopeControl
                                scopes={project.scopes}
                                choice={scopeChoice}
                                onChange={(next) => {
                                    if (!confirmLeave()) return
                                    setDirty(false)
                                    setEditor(null)
                                    setWorkMode(null)
                                    navigate(
                                        location.pathname + scopeSearch(next)
                                    )
                                }}
                            />
                        )}
                        <SettingsControl />
                    </nav>
                </header>
                <main
                    className="shell"
                    style={
                        {
                            "--list-width": `${listWidth * 100}%`,
                        } as CSSProperties
                    }
                >
                    <section className="list-pane">
                        <div className="list-head">
                            <Heading as="h2" size="3">
                                {LABELS[axis]}
                            </Heading>
                            <TextField.Root
                                type="search"
                                placeholder="Filter"
                                value={filter}
                                onChange={(event) =>
                                    updateFilter(event.target.value)
                                }
                            >
                                {filter && (
                                    <TextField.Slot side="right">
                                        <IconButton
                                            type="button"
                                            size="1"
                                            variant="ghost"
                                            aria-label="Clear filter"
                                            onClick={() => updateFilter("")}
                                        >
                                            ×
                                        </IconButton>
                                    </TextField.Slot>
                                )}
                            </TextField.Root>
                        </div>
                        {axis === "work" && project && (
                            <Flex
                                className="status-filters"
                                role="group"
                                aria-label="Filters"
                                align="center"
                                gap="2"
                                wrap="wrap"
                            >
                                <FacetPopover
                                    label="Stage"
                                    options={[
                                        ...stages.map((row) => row.name),
                                        ...(project.recordOwner === "backend"
                                            ? [NO_STAGE]
                                            : []),
                                    ]}
                                    value={Object.keys(stageFilter).filter(
                                        (name) => stageFilter[name]
                                    )}
                                    onChange={(ticked) =>
                                        setStageFilter(
                                            Object.fromEntries(
                                                [
                                                    ...stages.map(
                                                        (row) => row.name
                                                    ),
                                                    NO_STAGE,
                                                ].map((name) => [
                                                    name,
                                                    ticked.includes(name) ||
                                                        (name === NO_STAGE &&
                                                            project.recordOwner !==
                                                                "backend"),
                                                ])
                                            )
                                        )
                                    }
                                />
                                <FacetPopover
                                    label="Tags"
                                    options={
                                        isUnavailable(project.tags)
                                            ? []
                                            : project.tags
                                    }
                                    unavailable={
                                        isUnavailable(project.tags)
                                            ? project.tags.unavailable
                                            : undefined
                                    }
                                    value={tagFilter}
                                    onChange={setTagFilter}
                                />
                                <FacetPopover
                                    label="Assignee"
                                    options={assignees}
                                    value={assigneeFilter}
                                    onChange={setAssigneeFilter}
                                    display={(id) =>
                                        id === project.user
                                            ? `${personName(id, people)} (me)`
                                            : personName(id, people)
                                    }
                                />
                                <SortControl
                                    sortKey={workSortKey}
                                    direction={workSortDirection}
                                    onSortKeyChange={setWorkSortKey}
                                    onDirectionChange={setWorkSortDirection}
                                />
                            </Flex>
                        )}
                        {axis === "taxonomy" && kept && (
                            <Flex
                                className="status-filters"
                                role="group"
                                aria-label="Filters"
                                align="center"
                                gap="2"
                            >
                                <FacetPopover
                                    label="Kind"
                                    options={["Feature", "Vocabulary"]}
                                    value={kindFilter}
                                    onChange={setKindFilter}
                                />
                                {labelOptions.length > 0 && (
                                    <FacetPopover
                                        label="Labels"
                                        options={labelOptions}
                                        value={labelFilter}
                                        onChange={setLabelFilter}
                                    />
                                )}
                            </Flex>
                        )}
                        {(axis === "work" ? board.projects : listProjects[axis])
                            ?.filter((entry) => entry.unavailable)
                            .map((entry) => (
                                <Callout.Root
                                    className="unavailable-project"
                                    color="amber"
                                    role="status"
                                    key={entry.id}
                                >
                                    <Callout.Text>
                                        Project {entry.id} could not be read, so{" "}
                                        {leftOut(entry.id)}: {entry.unavailable}
                                    </Callout.Text>
                                </Callout.Root>
                            ))}
                        {axis === "work" && board.fallback && (
                            <Callout.Root
                                className="fallback-banner"
                                color="amber"
                                role="status"
                            >
                                <Callout.Text>
                                    The board could not be read:{" "}
                                    {board.unavailable}. Showing the item
                                    folders only.{" "}
                                    <Button
                                        size="1"
                                        variant="soft"
                                        type="button"
                                        onClick={() => reloadBoard()}
                                    >
                                        Retry
                                    </Button>
                                </Callout.Text>
                            </Callout.Root>
                        )}
                        {axis === "work" && kept && project && (
                            <Flex className="create-row" gap="2">
                                <Button
                                    className="create-btn"
                                    variant="outline"
                                    type="button"
                                    onClick={openNewItem}
                                >
                                    + New item
                                </Button>
                                {project.recordOwner === "backend" && (
                                    <Button
                                        variant="outline"
                                        type="button"
                                        onClick={openTickets}
                                    >
                                        Tickets
                                    </Button>
                                )}
                            </Flex>
                        )}
                        {axis !== "work" && kept && (
                            <div className="create-row">
                                <Button
                                    className="create-btn"
                                    variant="outline"
                                    type="button"
                                    onClick={enterCreate}
                                    // Not while a create saves: a second
                                    // create form would be discarded by the
                                    // first one's move (TCW-245 D6).
                                    disabled={
                                        saving && editor?.mode === "create"
                                    }
                                >
                                    + Create {LABELS[axis]}
                                </Button>
                            </div>
                        )}
                        <div
                            className="list"
                            role="tree"
                            aria-label="Objects"
                            onKeyDown={handleTreeKeyboard}
                        >
                            {!kept ? (
                                <Text className="empty" color="gray">
                                    This project keeps no{" "}
                                    {axis === "work"
                                        ? "work"
                                        : LABELS[axis].toLowerCase()}
                                    .
                                </Text>
                            ) : tree.nodes.length ? (
                                <Tree
                                    nodes={tree.nodes}
                                    axis={axis}
                                    selected={selected}
                                    expanded={effectiveExpanded}
                                    visible={visible}
                                    rowClass={
                                        axis === "work"
                                            ? workRowClass
                                            : undefined
                                    }
                                    people={people}
                                    onSelect={(key) => navigateTo(axis, key)}
                                    onToggle={(path) => {
                                        if (filter) return
                                        setExpanded((old) => {
                                            const next = new Set(old[axis])
                                            if (next.has(path))
                                                next.delete(path)
                                            else next.add(path)
                                            return { ...old, [axis]: next }
                                        })
                                    }}
                                />
                            ) : (
                                <Text className="empty" color="gray">
                                    No {LABELS[axis].toLowerCase()} entries.
                                </Text>
                            )}
                        </div>
                    </section>
                    <div
                        className="col-resizer"
                        role="separator"
                        aria-orientation="vertical"
                        aria-label="Resize list column"
                        onPointerDown={(event) =>
                            beginResize(
                                event,
                                event.currentTarget.parentElement!,
                                0.12,
                                0.6,
                                setListWidth
                            )
                        }
                    />
                    <section
                        className="detail-pane"
                        aria-live="polite"
                        onClick={(event) => {
                            const anchor = (
                                event.target as HTMLElement
                            ).closest<HTMLAnchorElement>("a[data-nav-key]")
                            if (anchor) {
                                event.preventDefault()
                                navigateTo(
                                    anchor.dataset.navAxis as Axis,
                                    anchor.dataset.navKey!
                                )
                            }
                        }}
                    >
                        {problem && (
                            <Callout.Root color="red" role="alert">
                                <Callout.Text>{problem}</Callout.Text>
                            </Callout.Root>
                        )}
                        {warnings.length > 0 && (
                            <Callout.Root color="amber" role="alert">
                                <Callout.Text>
                                    <strong>
                                        Saved with validation issues
                                    </strong>
                                    <ul>
                                        {warnings.map((warning) => (
                                            <li key={warning}>{warning}</li>
                                        ))}
                                    </ul>
                                </Callout.Text>
                            </Callout.Root>
                        )}
                        {(failed ||
                            failures.taxonomyLimited ||
                            failures.capabilitiesLimited) && (
                            <Callout.Root
                                className="unread"
                                mb="3"
                                color={failed ? "red" : "amber"}
                                role="status"
                            >
                                {unread.map((reason) => (
                                    <Callout.Text key={reason}>
                                        Failed to load: {reason}
                                    </Callout.Text>
                                ))}
                                {outdated && (
                                    <Callout.Text>
                                        This page could not be read again, and
                                        shows what was read before: {outdated}
                                    </Callout.Text>
                                )}
                                {failures.taxonomyLimited && (
                                    <Callout.Text>
                                        Only this project&apos;s own taxonomy
                                        entries are suggested:{" "}
                                        {failures.taxonomyLimited}
                                    </Callout.Text>
                                )}
                                {failures.capabilitiesLimited && (
                                    <Callout.Text>
                                        Only this project&apos;s own
                                        capabilities are suggested:{" "}
                                        {failures.capabilitiesLimited}
                                    </Callout.Text>
                                )}
                                <Callout.Text>
                                    <Button
                                        size="1"
                                        variant="soft"
                                        type="button"
                                        onClick={reloadAll}
                                    >
                                        Retry
                                    </Button>
                                </Callout.Text>
                            </Callout.Root>
                        )}
                        {editor ? (
                            <RefusalContext.Provider
                                value={editorRefusals.report}
                            >
                                <EditorView
                                    editor={editor}
                                    scales={
                                        project?.capabilityScales ?? {
                                            status: [],
                                            priority: [],
                                            lifecycle: [],
                                        }
                                    }
                                    setDraft={setDraft}
                                    saving={saving}
                                    errors={errors}
                                    conflict={conflict}
                                    data={{
                                        ...data,
                                        ...pickable,
                                        work: references.work,
                                    }}
                                    onSave={() => void save()}
                                    onCancel={cancelEditor}
                                    onRefreshConflict={() =>
                                        void refreshConflict()
                                    }
                                />
                            </RefusalContext.Provider>
                        ) : loadingDetail && !workDetail && !detail ? (
                            <Text className="empty" color="gray">
                                Loading...
                            </Text>
                        ) : axis === "work" &&
                          project &&
                          workMode?.mode === "new" ? (
                            <NewItemForm
                                project={project}
                                references={references}
                                onCreated={(folder, message, response) =>
                                    onVisit(
                                        visit,
                                        () => {
                                            setWorkMode(null)
                                            setDirty(false)
                                            setAllWork(null)
                                            reloadBoard()
                                            if (folder)
                                                navigateTo("work", folder, true)
                                            // After navigating, which clears the
                                            // warnings: they show on the new
                                            // item's page (TCW-125, TCW-219).
                                            showSaveResult(message, response)
                                        },
                                        () =>
                                            lateWorkAnswer(
                                                saveMessage(message, response)
                                            )
                                    )
                                }
                                onCancel={leaveWorkMode}
                                onDirty={(value) =>
                                    onVisit(visit, () => setDirty(value))
                                }
                            />
                        ) : axis === "work" && workMode?.mode === "tickets" ? (
                            <TicketsView
                                onAdopted={(folder, message, failed) =>
                                    onVisit(
                                        visit,
                                        () => {
                                            showToast(message)
                                            setWorkMode(null)
                                            setAllWork(null)
                                            reloadBoard()
                                            navigateTo("work", folder)
                                            // After navigating, which clears it: the
                                            // item is made, but say what failed.
                                            if (failed) setProblem(failed)
                                        },
                                        () => lateWorkAnswer(message)
                                    )
                                }
                            />
                        ) : axis === "work" && workMode?.mode === "file" ? (
                            <FileEditor
                                session={workMode.session}
                                onSaved={(message, response) =>
                                    workSavedIn(
                                        visit,
                                        objectNow,
                                        message,
                                        response
                                    )
                                }
                                onCancel={leaveWorkMode}
                                onDirty={(value) =>
                                    onVisit(visit, () => setDirty(value))
                                }
                            />
                        ) : axis === "work" &&
                          project &&
                          workDetail &&
                          workMode?.mode === "properties" &&
                          !isUnavailable(workDetail.item) ? (
                            <PropertiesForm
                                project={project}
                                item={workDetail.item}
                                folder={workDetail.folder}
                                references={references}
                                onSaved={(message, response) =>
                                    workSavedIn(
                                        visit,
                                        objectNow,
                                        message,
                                        response
                                    )
                                }
                                onCancel={leaveWorkMode}
                                onDirty={(value) =>
                                    onVisit(visit, () => setDirty(value))
                                }
                                onReload={() => {
                                    setWorkMode(null)
                                    setDirty(false)
                                    retryDetail()
                                }}
                            />
                        ) : axis === "work" && workDetail && project ? (
                            <WorkPage
                                project={project}
                                detail={workDetail}
                                readFile={readFile}
                                onRetry={retryDetail}
                                editing={{
                                    openStage:
                                        fileStage?.folder === workDetail.folder
                                            ? fileStage.stage
                                            : undefined,
                                    onEditFile: ownsItem
                                        ? (stage, path) =>
                                              void openFile(stage, path)
                                        : undefined,
                                    onNewFile: ownsItem
                                        ? (stage, kind) =>
                                              void newFile(stage, kind)
                                        : undefined,
                                    onEditProperties: ownsRecord
                                        ? () => {
                                              enterWorkMode({
                                                  mode: "properties",
                                              })
                                          }
                                        : undefined,
                                    commentBox: ownsRecord ? (
                                        <CommentBox
                                            // A scope change drops the unsaved
                                            // mark, so it drops the text too
                                            // (TCW-249 D2); the declaration
                                            // below likewise.
                                            key={`comment:${workDetail.folder}:${scopeKey}`}
                                            folder={workDetail.folder}
                                            onSaved={(message, response) =>
                                                workSavedIn(
                                                    visit,
                                                    objectNow,
                                                    message,
                                                    response
                                                )
                                            }
                                            onDirty={(value) =>
                                                onVisit(visit, () =>
                                                    commentDirty(value)
                                                )
                                            }
                                        />
                                    ) : undefined,
                                    declaration: (
                                        <DeclarationSection
                                            // Prefixed: WorkDocumentTabs, a sibling in
                                            // WorkPage, is keyed on the folder.
                                            key={`declaration:${
                                                ownsItem
                                                    ? workDetail.folder
                                                    : (selected ?? "")
                                            }:${scopeKey}`}
                                            folder={
                                                ownsItem
                                                    ? workDetail.folder
                                                    : (selected ?? "")
                                            }
                                            references={references}
                                            editable={ownsItem}
                                            onSaved={(message, response) =>
                                                workSavedIn(
                                                    visit,
                                                    objectNow,
                                                    message,
                                                    response
                                                )
                                            }
                                            onDirty={(value) =>
                                                onVisit(visit, () =>
                                                    declarationDirty(value)
                                                )
                                            }
                                        />
                                    ),
                                }}
                            />
                        ) : detailError && !outdated ? (
                            <>
                                <Text className="empty" color="gray">
                                    {detailError}
                                </Text>
                                <Button
                                    variant="soft"
                                    type="button"
                                    onClick={retryDetail}
                                >
                                    Retry
                                </Button>
                            </>
                        ) : axis !== "work" && detail ? (
                            <DetailView
                                axis={axis}
                                detail={detail}
                                onEdit={enterCore}
                            />
                        ) : listUnread ? null : (
                            <Text className="empty" color="gray">
                                Select an entry.
                            </Text>
                        )}
                    </section>
                </main>
                {toast && (
                    <Card className="toast">
                        <Text size="2">{toast}</Text>
                    </Card>
                )}
            </LinkContext.Provider>
        </ProjectIdContext.Provider>
    )
}

function compact(record: JsonRecord): JsonRecord {
    return Object.fromEntries(
        Object.entries(record).filter(
            ([, value]) =>
                value !== undefined &&
                value !== "" &&
                (!Array.isArray(value) || value.length > 0)
        )
    )
}

function handleTreeKeyboard(event: ReactKeyboardEvent<HTMLDivElement>) {
    const target = (event.target as HTMLElement).closest<HTMLElement>(
        '[role="treeitem"]'
    )
    if (!target) return
    const keys = [
        "ArrowUp",
        "ArrowDown",
        "ArrowLeft",
        "ArrowRight",
        "Home",
        "End",
    ]
    if (!keys.includes(event.key)) return
    event.preventDefault()
    const items = [
        ...event.currentTarget.querySelectorAll<HTMLElement>(
            '[role="treeitem"]'
        ),
    ]
    const index = items.indexOf(target)
    const focus = (next: number) => items[next]?.focus()
    if (event.key === "ArrowUp") focus(index - 1)
    else if (event.key === "ArrowDown") focus(index + 1)
    else if (event.key === "Home") focus(0)
    else if (event.key === "End") focus(items.length - 1)
    else if (event.key === "ArrowRight") {
        if (target.getAttribute("aria-expanded") === "false") {
            target
                .closest(".tree-row")
                ?.querySelector<HTMLButtonElement>(".tree-toggle")
                ?.click()
        } else if (target.getAttribute("aria-expanded") === "true")
            focus(index + 1)
    } else if (event.key === "ArrowLeft") {
        if (target.getAttribute("aria-expanded") === "true") {
            target
                .closest(".tree-row")
                ?.querySelector<HTMLButtonElement>(".tree-toggle")
                ?.click()
        } else {
            const level = Number(target.getAttribute("aria-level"))
            for (let cursor = index - 1; cursor >= 0; cursor -= 1) {
                if (
                    Number(items[cursor].getAttribute("aria-level")) ===
                    level - 1
                ) {
                    focus(cursor)
                    break
                }
            }
        }
    }
}
