import {
    useContext,
    useEffect,
    useLayoutEffect,
    useMemo,
    useRef,
    useState,
    type CSSProperties,
    type ReactNode,
} from "react"
import {
    Badge,
    Button,
    Callout,
    Card,
    Dialog,
    Flex,
    Heading,
    IconButton,
    Popover,
    RadioGroup,
    Select,
    Text,
    TextArea,
    TextField,
    Tooltip,
} from "@radix-ui/themes"
import { GearIcon } from "@radix-ui/react-icons"
import { marked } from "marked"
import { requestJson } from "../model/api"
import { rankReferenceOptions, typedLink } from "../model/reference-search"
import { LinkContext } from "./link-context"
import { ProjectIdContext } from "./project-context"
import type {
    Axis,
    AxisItem,
    CapabilityItem,
    TaxonomyItem,
    TreeNode,
    WorkItem,
} from "../model/types"
import { statusSummary } from "../model/scope"
import { personName } from "../model/work"
import { CreatedAt, ModifiedAt } from "./modified-at"
import { useThemePreference } from "../theme-context"
import { parseThemePreference } from "../theme-preference"
import {
    inherited,
    itemKey,
    itemTitle,
    pathFor,
    statusInheritedFrom,
} from "./route-utils"
import { beginResize } from "./ui-state"

/** What `POST /api/resolve` answers for one `tcw://` link. */
export type TResolution = {
    ok: boolean
    axis?: Axis
    key?: string
    reason?: string
    project?: string
    detail?: string
}

/** An id no element in the document already claims. `marked` passes authored
 * HTML through, so a document may hold the id we would otherwise mint. Counting
 * from zero on each call rather than from a module global makes this a function
 * of the document alone — each note is inserted before the next id is minted, so
 * the search terminates one past the ids already in use, and a test can state
 * exactly which id a given document forces. */
function freeNoteId() {
    let n = 0
    while (document.getElementById(`tcw-other-project-${n}`)) n += 1
    return `tcw-other-project-${n}`
}

/** Stop an unopenable reference from behaving like a link. The anchor keeps its
 * text and its `<a>` semantics, but not its `href`: the click handler navigates
 * only on `data-nav-key` (`app.tsx`), so a leftover `tcw://` href would hand the
 * click to the browser's protocol handling — a "non-link" the user can still
 * click. The address stays readable in `data-tcw-ref`. */
function neutralize(anchor: HTMLAnchorElement, uri: string) {
    anchor.dataset.tcwRef = uri
    anchor.removeAttribute("href")
}

/** A sound reference to another project's object. This page serves one
 * project, so the link cannot open here: it keeps its text, is labelled with
 * the project it belongs to, and carries that sentence as an accessible
 * description (a `title` alone is announced inconsistently). Inserted DOM,
 * matching how the inert class is applied to this same `marked` output.
 *
 * No guard against inserting twice, because the caller cannot reach the same
 * anchor twice: it selects the anchors whose href has the tcw:// scheme
 * (`tcwAnchors`) from the live DOM, and every anchor treated here has had its
 * href removed. */
function markOtherProject(anchor: HTMLAnchorElement, project: string) {
    anchor.classList.add("tcw-other-project")
    anchor.title = `In project ${project}; open it there`
    const badge = document.createElement("span")
    badge.className = "tcw-project-badge"
    badge.textContent = project
    const note = document.createElement("span")
    note.className = "tcw-sr-only"
    note.id = freeNoteId()
    note.textContent = anchor.title
    anchor.setAttribute("aria-describedby", note.id)
    anchor.after(badge)
    badge.after(note)
}

/** Every anchor under `root` whose href starts with the tcw:// scheme in any
 * case: URI schemes are case-insensitive, and the server reads `TCW://` as
 * `tcw://` (TCW-155). Compared here rather than with a CSS selector, whose
 * attribute match is case-sensitive. */
function tcwAnchors(root: ParentNode): HTMLAnchorElement[] {
    return [...root.querySelectorAll<HTMLAnchorElement>("a[href]")].filter(
        (anchor) =>
            anchor.getAttribute("href")!.slice(0, 6).toLowerCase() === "tcw://"
    )
}

export function Markdown({
    source,
    resolveLinks = false,
}: {
    source: string
    resolveLinks?: boolean
}) {
    const container = useRef<HTMLElement>(null)
    const html = useMemo(() => marked.parse(source || "") as string, [source])
    useEffect(() => {
        if (!resolveLinks || !container.current) return
        const anchors = tcwAnchors(container.current)
        if (!anchors.length) return
        const uris = anchors.map((anchor) => anchor.getAttribute("href")!)
        // Superseded by the next render: React runs this cleanup before the next
        // effect, so a response that arrives after the source changed is dropped
        // rather than applied to a document it never asked about. Without it, a
        // slow response for source A re-queries source B's anchors, finds no
        // answer for B's uris, and marks them all unresolved — and B's own
        // response then finds nothing left to repair, because that pass already
        // stripped their hrefs.
        let superseded = false
        void requestJson<Record<string, TResolution>>("/api/resolve", "POST", {
            uris,
        }).then((result) => {
            if (superseded) return
            // Re-query instead of reusing the anchors captured above. A render
            // between the request and the response can replace this content with
            // identical HTML, which leaves those nodes detached while the effect
            // does not re-run — its deps never changed. Writing to detached nodes
            // is a silent no-op, and it is why every reference on a work item's
            // document tab stayed unmarked (`work-document-tabs.tsx` resets state
            // in a mount effect, which runs after this one and re-renders).
            const live = container.current ? tcwAnchors(container.current) : []
            for (const anchor of live) {
                const uri = anchor.getAttribute("href")!
                const resolved = result.data?.[uri]
                if (resolved?.ok && resolved.axis && resolved.key) {
                    anchor.href = pathFor(resolved.axis, resolved.key)
                    anchor.dataset.navAxis = resolved.axis
                    anchor.dataset.navKey = resolved.key
                } else if (
                    resolved?.reason === "other-project" &&
                    resolved.project
                ) {
                    neutralize(anchor, uri)
                    markOtherProject(anchor, resolved.project)
                } else {
                    // The diagnosis is the part the reader could not get; `||`
                    // rather than `??` because a store exception can carry an
                    // empty message, and an empty tooltip says less than the URI.
                    neutralize(anchor, uri)
                    anchor.classList.add("tcw-inert")
                    anchor.title = resolved?.detail || uri
                }
            }
        })
        return () => {
            superseded = true
        }
    }, [html, resolveLinks])
    return (
        <article
            ref={container}
            className="body"
            dangerouslySetInnerHTML={{ __html: html }}
        />
    )
}

/** The badge of another project's object, on its page and its row
 * (TCW-113 Design 6.7). */
export function OwnedBy({ owner }: { owner: string }) {
    return (
        <Badge color="amber" title={`Edit it in project ${owner}`}>
            owned by {owner}
        </Badge>
    )
}

export function Fields({ children }: { children: ReactNode }) {
    return <div className="fields">{children}</div>
}
export function Field({ name, value }: { name: string; value: unknown }) {
    return (
        <Card className="field" size="1">
            <Text as="div" color="gray" size="1">
                {name}
            </Text>
            <Text as="div" size="2">
                {String(value ?? "-")}
            </Text>
        </Card>
    )
}
export function Errors({ errors }: { errors: string[] }) {
    return errors.length ? (
        <Callout.Root color="red" role="alert">
            <Callout.Text>
                <strong>Validation errors</strong>
                <ul>
                    {errors.map((error) => (
                        <li key={error}>{error}</li>
                    ))}
                </ul>
            </Callout.Text>
        </Callout.Root>
    ) : null
}

export function Modal({
    title,
    children,
    onClose,
}: {
    title: string
    children: ReactNode
    onClose: () => void
}) {
    return (
        <Dialog.Root
            open
            onOpenChange={(open) => {
                if (!open) onClose()
            }}
        >
            <Dialog.Content className="modal-box" maxWidth="560px">
                <Flex justify="between" align="center" mb="3">
                    <Dialog.Title>{title}</Dialog.Title>
                    <Dialog.Close>
                        <IconButton
                            className="modal-dismiss"
                            variant="ghost"
                            type="button"
                            aria-label="Close"
                        >
                            ×
                        </IconButton>
                    </Dialog.Close>
                </Flex>
                {children}
            </Dialog.Content>
        </Dialog.Root>
    )
}

export function Tree<T extends AxisItem>({
    nodes,
    axis,
    selected,
    expanded,
    onToggle,
    onSelect,
    visible,
    rowClass = () => "",
    people = {},
}: {
    nodes: Array<TreeNode<T>>
    axis: Axis
    selected: string | null
    expanded: Set<string>
    onToggle: (path: string) => void
    onSelect: (key: string) => void
    visible: (item: T) => boolean
    /** An extra class for a row, such as a work row's stage kind. */
    rowClass?: (item: T) => string
    people?: Record<string, string>
}) {
    const projectId = useContext(ProjectIdContext)
    const renderNodes = (
        current: Array<TreeNode<T>>,
        depth: number
    ): ReactNode => (
        <div className="tree-children" role={depth === 0 ? "none" : "group"}>
            {current.map((node) => {
                const hasChildren = node.children.length > 0
                const isExpanded = expanded.has(node.path)
                const key = node.item
                    ? itemKey(axis, node.item, projectId)
                    : node.path
                return (
                    <div className="tree-node" key={node.path} role="none">
                        <div className="tree-row" role="none">
                            {Array.from({ length: depth }, (_, index) => (
                                <span className="tree-indent" key={index} />
                            ))}
                            {hasChildren ? (
                                <IconButton
                                    className="tree-toggle"
                                    variant="ghost"
                                    type="button"
                                    tabIndex={-1}
                                    aria-label={
                                        isExpanded
                                            ? `Collapse ${node.name}`
                                            : `Expand ${node.name}`
                                    }
                                    aria-expanded={isExpanded}
                                    onClick={() => onToggle(node.path)}
                                >
                                    {isExpanded ? "▾" : "▸"}
                                </IconButton>
                            ) : (
                                <span className="tree-spacer" />
                            )}
                            {node.item ? (
                                <div className="tree-item-content">
                                    <Button
                                        type="button"
                                        variant="soft"
                                        role="treeitem"
                                        aria-level={depth + 1}
                                        data-tree-path={node.path}
                                        aria-expanded={
                                            hasChildren ? isExpanded : undefined
                                        }
                                        aria-selected={selected === key}
                                        className={`item item-${axis} ${rowClass(node.item)}${selected === key ? " active" : ""}${visible(node.item) ? "" : " ancestor-dim"}`}
                                        onClick={() => onSelect(key)}
                                    >
                                        <div className="item-title">
                                            {itemTitle(axis, node.item)}
                                        </div>
                                        <div className="item-meta">
                                            <ItemMeta
                                                axis={axis}
                                                item={node.item}
                                                people={people}
                                            />
                                        </div>
                                    </Button>
                                    {axis === "work" && (
                                        <Tooltip
                                            content={
                                                <span className="copy-slug-tooltip">
                                                    Copy full identifier
                                                </span>
                                            }
                                        >
                                            <IconButton
                                                className="copy-slug"
                                                variant="ghost"
                                                type="button"
                                                aria-label="Copy full identifier to clipboard"
                                                onClick={() =>
                                                    void navigator.clipboard.writeText(
                                                        (node.item as WorkItem)[
                                                            "full-id"
                                                        ]
                                                    )
                                                }
                                            >
                                                ⎘
                                            </IconButton>
                                        </Tooltip>
                                    )}
                                </div>
                            ) : (
                                <Button
                                    className="tree-folder"
                                    variant="ghost"
                                    type="button"
                                    role="treeitem"
                                    aria-level={depth + 1}
                                    data-tree-path={node.path}
                                    aria-expanded={isExpanded}
                                    onClick={() => onToggle(node.path)}
                                >
                                    {node.name}
                                </Button>
                            )}
                        </div>
                        {hasChildren && isExpanded
                            ? renderNodes(node.children, depth + 1)
                            : null}
                    </div>
                )
            })}
        </div>
    )
    return renderNodes(nodes, 0)
}

export function ItemMeta({
    axis,
    item,
    people = {},
}: {
    axis: Axis
    item: AxisItem
    people?: Record<string, string>
}) {
    const projectId = useContext(ProjectIdContext)
    if (axis === "work") {
        const work = item as WorkItem
        if (work.unread)
            return (
                <div>
                    <span className="work-status">stage unavailable</span>
                </div>
            )
        return (
            <div>
                <span className="work-status">{work.stage ?? "no stage"}</span>
                {work.owner !== projectId && (
                    <>
                        {" "}
                        <OwnedBy owner={work.owner} />
                    </>
                )}
                {[
                    work.priority && `priority ${work.priority}`,
                    work.assignee && personName(work.assignee, people),
                    work.tags.length > 0 && `tags ${work.tags.join(", ")}`,
                ]
                    .filter(Boolean)
                    .map((part) => ` · ${part}`)
                    .join("")}
                <CreatedAt value={work.created} />
            </div>
        )
    }
    if (axis === "taxonomy") {
        const term = item as TaxonomyItem
        return (
            <div>
                <div>
                    {term.kind}
                    {inherited(term, projectId) && (
                        <>
                            {" "}
                            <OwnedBy owner={term.owner} />
                        </>
                    )}
                </div>
                <ModifiedAt value={term.modified} />
            </div>
        )
    }
    const capability = item as CapabilityItem
    return (
        <div>
            {/* Under `down` and `all`, each project's status, counted
                (TCW-113 Design 6.9). */}
            {capability.statuses
                ? statusSummary(capability.statuses)
                : capability.status}
            {!capability.statuses &&
                statusInheritedFrom(capability) !== null &&
                " (inherited)"}
            {inherited(capability, projectId) && (
                <>
                    {" "}
                    <OwnedBy owner={capability.owner} />
                </>
            )}
            <ModifiedAt value={capability.modified} />
        </div>
    )
}

export function MarkdownEditor({
    value,
    onChange,
    placeholder = "Write Markdown...",
}: {
    value: string
    onChange: (value: string) => void
    placeholder?: string
}) {
    const [fraction, setFraction] = useState(0.5)
    const links = useContext(LinkContext)
    const area = useRef<HTMLTextAreaElement>(null)
    // The caret wanted after a link is inserted, and the text it belongs to.
    const pendingCaret = useRef<{ text: string; caret: number } | null>(null)
    // The `tcw://` text just before the caret, while one is being typed.
    const [typing, setTyping] = useState<{ text: string; end: number } | null>(
        null
    )
    const [active, setActive] = useState(0)
    const offered = useMemo(
        () =>
            typing
                ? rankReferenceOptions(
                      links,
                      typing.text.slice("tcw://".length) || "tcw://"
                  )
                : [],
        [links, typing]
    )
    /** Offer links while the caret sits at the end of a `tcw://` link
     * being typed, and close the list as soon as it does not: after a
     * selection, an arrow key, Home or End, or a click elsewhere. Text
     * after the caret that continues the link means the caret is inside
     * it, where inserting would leave the rest behind. */
    const track = (text: string, caret: number, selectionEnd = caret) => {
        const found =
            caret === selectionEnd && !/[^\s()[\]<>"']/.test(text[caret] ?? " ")
                ? typedLink(text.slice(0, caret))
                : null
        if (!found) {
            setTyping(null)
            return
        }
        if (typing && typing.text === found && typing.end === caret) return
        setTyping({ text: found, end: caret })
        setActive(0)
    }
    const retrack = () => {
        const element = area.current
        if (!element) return
        track(
            element.value,
            element.selectionStart ?? element.value.length,
            element.selectionEnd ?? element.value.length
        )
    }
    const insert = (uri: string) => {
        if (!typing) return
        const start = typing.end - typing.text.length
        const next = value.slice(0, start) + uri + value.slice(typing.end)
        pendingCaret.current = { text: next, caret: start + uri.length }
        onChange(next)
        setTyping(null)
    }
    // A layout effect, so the caret moves after React has written the new
    // text into the box (which puts the caret at the end) and before the
    // browser draws it. It waits until the box holds the text it was
    // wanted for.
    useLayoutEffect(() => {
        const wanted = pendingCaret.current
        const element = area.current
        if (!wanted || !element || element.value !== wanted.text) return
        pendingCaret.current = null
        element.focus()
        element.setSelectionRange(wanted.caret, wanted.caret)
    })
    return (
        <div
            className="md-editor"
            style={{ "--md-split": `${fraction * 100}%` } as CSSProperties}
        >
            <div className="md-input-wrap">
                <TextArea
                    ref={area}
                    className="md-input"
                    aria-label="Markdown"
                    aria-autocomplete="list"
                    aria-expanded={offered.length > 0}
                    value={value}
                    placeholder={placeholder}
                    onChange={(event) => {
                        // The text has moved on from any inserted link.
                        pendingCaret.current = null
                        onChange(event.target.value)
                        track(
                            event.target.value,
                            event.target.selectionStart ??
                                event.target.value.length,
                            event.target.selectionEnd ??
                                event.target.value.length
                        )
                    }}
                    onKeyDown={(event) => {
                        if (!offered.length) return
                        if (event.key === "ArrowDown") {
                            event.preventDefault()
                            setActive((index) => (index + 1) % offered.length)
                        } else if (event.key === "ArrowUp") {
                            event.preventDefault()
                            setActive(
                                (index) =>
                                    (index - 1 + offered.length) %
                                    offered.length
                            )
                        } else if (
                            event.key === "Enter" &&
                            offered.some(
                                (link) => link.identifier === typing?.text
                            )
                        ) {
                            // The link is typed in full: Enter ends the
                            // line, as it would with no list open.
                            setTyping(null)
                        } else if (
                            event.key === "Enter" ||
                            event.key === "Tab"
                        ) {
                            event.preventDefault()
                            insert(offered[active].identifier)
                        } else if (event.key === "Escape") setTyping(null)
                    }}
                    onKeyUp={(event) => {
                        // The caret may have moved without a change.
                        if (
                            event.key !== "ArrowDown" &&
                            event.key !== "ArrowUp" &&
                            event.key !== "Enter" &&
                            event.key !== "Tab" &&
                            event.key !== "Escape"
                        )
                            retrack()
                    }}
                    onSelect={retrack}
                    onClick={retrack}
                    onBlur={() => setTyping(null)}
                />
                {offered.length > 0 && (
                    <div
                        className="reference-results"
                        role="listbox"
                        aria-label="Links"
                    >
                        {offered.map((link, index) => (
                            <div
                                role="option"
                                aria-selected={index === active}
                                className={`reference-option${index === active ? " active" : ""}`}
                                key={link.identifier}
                                onPointerDown={(event) => {
                                    event.preventDefault()
                                    insert(link.identifier)
                                }}
                            >
                                <Text size="2">{link.displayName}</Text>{" "}
                                <Text color="gray" size="1">
                                    {link.identifier}
                                </Text>
                            </div>
                        ))}
                    </div>
                )}
            </div>
            <div
                className="md-resizer"
                role="separator"
                aria-orientation="vertical"
                aria-label="Resize Markdown editor"
                onPointerDown={(event) =>
                    beginResize(
                        event,
                        event.currentTarget.parentElement!,
                        0.2,
                        0.8,
                        setFraction
                    )
                }
            />
            <div className="md-preview">
                <Markdown source={value} />
            </div>
        </div>
    )
}

export function TextInput({
    label,
    value,
    onChange,
    type = "text",
    placeholder,
}: {
    label: string
    value: string | number
    onChange: (value: string) => void
    type?: "text" | "number"
    placeholder?: string
}) {
    return (
        <label className="field-group">
            <Text color="gray" size="1" weight="bold">
                {label}
            </Text>
            <TextField.Root
                className="field-input"
                aria-label={label}
                type={type}
                value={value}
                placeholder={placeholder}
                onChange={(event) => onChange(event.target.value)}
            />
        </label>
    )
}

export function SelectInput({
    label,
    value,
    options,
    onChange,
    display = (option: string) => option,
}: {
    label: string
    value: string
    options: readonly string[]
    onChange: (value: string) => void
    /** How an option reads, when not as stored. */
    display?: (option: string) => string
}) {
    return (
        <label className="field-group">
            <Text color="gray" size="1" weight="bold">
                {label}
            </Text>
            <Select.Root
                value={value || "__unset__"}
                onValueChange={(next) =>
                    onChange(next === "__unset__" ? "" : next)
                }
            >
                <Select.Trigger aria-label={label} className="field-select" />
                <Select.Content>
                    {options.map((option) => (
                        <Select.Item
                            value={option || "__unset__"}
                            key={option || "__unset__"}
                        >
                            {option ? display(option) : "(unset)"}
                        </Select.Item>
                    ))}
                </Select.Content>
            </Select.Root>
        </label>
    )
}

export function SettingsControl() {
    const { preference, setPreference } = useThemePreference()
    return (
        <Popover.Root>
            <Tooltip content="Settings">
                <Popover.Trigger>
                    <IconButton aria-label="Settings" variant="soft">
                        <GearIcon />
                    </IconButton>
                </Popover.Trigger>
            </Tooltip>
            <Popover.Content align="end" width="220px">
                <Flex direction="column" gap="3">
                    <Heading as="h2" size="3">
                        Appearance
                    </Heading>
                    <RadioGroup.Root
                        value={preference}
                        onValueChange={(value) =>
                            setPreference(parseThemePreference(value))
                        }
                    >
                        <Flex direction="column" gap="2">
                            {(["light", "dark", "system"] as const).map(
                                (value) => (
                                    <Text as="label" key={value} size="2">
                                        <Flex align="center" gap="2">
                                            <RadioGroup.Item value={value} />
                                            {value[0].toUpperCase() +
                                                value.slice(1)}
                                        </Flex>
                                    </Text>
                                )
                            )}
                        </Flex>
                    </RadioGroup.Root>
                </Flex>
            </Popover.Content>
        </Popover.Root>
    )
}
