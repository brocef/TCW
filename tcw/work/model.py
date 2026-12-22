"""TCW 3.0's work model: what a work item is, and the stages it moves through.

This module is the only place a stage is named (see `STAGES`). Everything else
reads the table's columns, so a project that disables a stage, or a later
version that adds one, changes behavior here and nowhere else.

It imports nothing from the 2.x work store, which TCW-70 removes.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field, replace
from datetime import date
from typing import Any, Callable, Iterable

from tcw.errors import UsageError
from tcw.ids import ID_LIMIT, FullId, parse_stored, sort_input
from tcw.store.base import normalize_tag

# ---------------------------------------------------------------------------
# Identity

FOLDER_LIMIT = 128
# Room left for the prefix a backend puts before the title words: a date, or a
# Jira key such as `TCW-1234`, and the `-` that joins them.
PREFIX_ALLOWANCE = 20
FOLDER_PATTERN = re.compile(r"^[A-Za-z0-9][A-Za-z0-9-]*$")


class Slug(FullId):
    """A work item's full identifier, `<project>.work/<folder>` (TCW-110):
    the project it belongs to, and its folder name, which is its id-path.

    A `FullId` with namespace `work`, so it equals, hashes and sorts with a
    `FullId` parsed from text for the same item, and prints the same. It
    carries no dataclass decorator of its own, which would generate equality
    again and undo that.

    The folder pattern allows upper case so that a Jira key can lead it
    (`TCW-67-…`); each backend narrows the pattern for the names it creates.
    """

    def __init__(self, project: str, folder: str):
        object.__setattr__(self, "project", project)
        object.__setattr__(self, "namespace", "work")
        object.__setattr__(self, "id_path", folder)

    @property
    def folder(self) -> str:
        return self.id_path

    @classmethod
    def of(cls, full_id: FullId) -> Slug:
        return full_id if isinstance(full_id, Slug) else cls(full_id.project,
                                                             full_id.id_path)

    @classmethod
    def stored(cls, value: Any) -> Slug:
        """A work reference read from a file or a ticket: a full identifier,
        or a `ThreeXReference` / `MalformedId` (Design 5.2)."""
        return cls.of(parse_stored(value, "work"))

    @classmethod
    def typed(cls, text: Any, current_project: str) -> Slug:
        """A work item named on a command line or in a request: its full
        identifier, its address, or its folder name in `current_project`."""
        found = sort_input(text, "work")
        if found.form == "d":
            # An id-path of any depth, each part already checked by
            # `sort_input` (TCW-111: a nested item is named by its whole
            # id-path). Whether it names an item is the backend's question.
            return cls(current_project, found.id_path)
        return cls.of(found.full_id)


def title_words(title: str, limit: int = FOLDER_LIMIT - PREFIX_ALLOWANCE) -> str:
    """The part of a folder name that comes from the title.

    Lowercase; every run of characters outside `[a-z0-9]` becomes one `-`;
    ends trimmed; cut back to the last `-` within `limit` (or cut hard when a
    single word is longer than that). `untitled` when nothing is left. Each
    backend adds its own prefix.
    """
    words = re.sub(r"[^a-z0-9]+", "-", title.lower()).strip("-")
    if len(words) > limit:
        cut = words[:limit + 1]
        boundary = cut.rfind("-")
        words = cut[:boundary] if boundary > 0 else words[:limit]
        words = words.strip("-")
    return words or "untitled"


#: The fewest characters of title words a new item's folder may be given
#: (TCW-111 Design 4.3): `untitled`'s length, so every refusal is about room
#: and never about a title.
MIN_TITLE_WORDS = 8


def words_room(project: str, parent: str | None, prefix: int) -> int:
    """How many characters of title words fit in a new item's full
    identifier (TCW-111 Design 4.3): `ID_LIMIT`, less the project ID and
    `.work/`, the parent's id-path and its `/` when the item is nested in
    `parent`, and `prefix`, the backend's prefix with its `-`."""
    room = ID_LIMIT - len(project) - len(".work/") - prefix
    if parent:
        room -= len(parent) + 1
    return room


def fitted_words(title: str, *, project: str, parent: str | None, prefix: int,
                 refuse: bool = True) -> str | None:
    """`title_words` cut to the smaller of today's limit and `words_room`.

    With `refuse`, a room under `MIN_TITLE_WORDS` is a `UsageError`, said
    before anything is written: naming the parent's full identifier when there
    is one, else the project ID. Without it, the rule for after a ticket
    exists (Design 4.3), it never raises: the words are cut to the room
    however short, `untitled` included, and None means no character is left."""
    room = words_room(project, parent, prefix)
    if refuse and room < MIN_TITLE_WORDS:
        if parent:
            raise UsageError(
                f"{FullId(project, 'work', parent)} leaves room for {max(room, 0)} "
                f"characters of title words under it, and an item needs "
                f"{MIN_TITLE_WORDS}, since no full identifier is longer than "
                f"{ID_LIMIT}; nest the item higher, or not at all (pass --flat)")
        raise UsageError(
            f"the project ID {project!r} leaves room for {max(room, 0)} characters "
            f"of title words, and an item needs {MIN_TITLE_WORDS}, since no full "
            f"identifier is longer than {ID_LIMIT}: it leaves no room for any item")
    if room < 1:
        return None
    limit = min(FOLDER_LIMIT - PREFIX_ALLOWANCE, room)
    words = title_words(title, limit)
    if len(words) > limit:                       # `untitled` in a smaller room
        words = words[:limit].strip("-") or words[:limit]
    return words


# ---------------------------------------------------------------------------
# Properties

PRIORITIES = ("highest", "high", "medium", "low", "lowest")
SIZES = ("low", "medium", "high", "very-high")  # effort and complexity
DEFAULT_PRIORITY = "medium"


@dataclass(frozen=True)
class Item:
    """One work item as a backend reports it.

    `stage` is None when the backend reports no stage (a Jira ticket in a
    status no stage maps to). `priority` is None when the backend has none to
    report. `untracked` holds the backend names of linked records that have no
    item (in Jira, ticket keys); it is always empty in filesystem mode.
    `key` is the name only the backend uses for the item, which `lookup` turns
    back into it (in Jira, its ticket's key); None when the backend has none.
    """

    slug: Slug
    title: str
    stage: str | None
    created: date
    priority: str | None
    effort: str | None
    complexity: str | None
    tags: tuple[str, ...]
    assignee: str | None
    parent: Slug | None
    blocked_by: tuple[Slug, ...]
    untracked: tuple[str, ...] = ()
    key: str | None = None


class _Unset:
    def __repr__(self) -> str:
        return "UNSET"


UNSET: Any = _Unset()


@dataclass(frozen=True)
class Changes:
    """A partial update. `UNSET` leaves a property alone and None clears it.

    Slugs may be given as `Slug` or as text; text is parsed against the item's
    project. There is no `stage`: only `advance` moves an item.
    """

    title: Any = UNSET
    priority: Any = UNSET
    effort: Any = UNSET
    complexity: Any = UNSET
    assignee: Any = UNSET
    parent: Any = UNSET
    add_tags: tuple[str, ...] = field(default=())
    remove_tags: tuple[str, ...] = field(default=())
    add_blocked_by: tuple[Any, ...] = field(default=())
    remove_blocked_by: tuple[Any, ...] = field(default=())


def _as_slug(value: Any, current_project: str, what: str) -> Slug:
    if isinstance(value, Slug):
        return value
    try:
        return Slug.typed(value, current_project)
    except UsageError as error:
        raise UsageError(f"{what}: {error}") from None


def _check_scale(value: Any, scale: tuple[str, ...], what: str) -> None:
    if value is UNSET or value is None:
        return
    if not isinstance(value, str) or value not in scale:
        raise UsageError(f"{what} must be one of {', '.join(scale)}; got {value!r}")


def _tag(value: str) -> str:
    try:
        return normalize_tag(value)
    except (ValueError, AttributeError):
        raise UsageError(f"{value!r} is not a tag") from None


def check_encodable(text: str, what: str) -> None:
    """Refuse text that cannot be written as UTF-8 — an undecodable byte on
    the command line arrives as a lone surrogate — before anything is
    written, since every later read of it would fail."""
    try:
        text.encode("utf-8")
    except UnicodeEncodeError:
        raise UsageError(f"{what} holds a byte that is not valid UTF-8") from None


def validate_changes(changes: Changes, *, item_slug: Slug | None,
                     registered_tags: Iterable[str], current_project: str,
                     parent_of: Callable[[Slug], Slug | None]) -> None:
    """Raise `UsageError` for anything both backends must refuse.

    `item_slug` is None for an item not created yet. `parent_of` answers an
    item's current parent from the caller's own reads; the cycle check follows
    it up from the proposed parent within this project only, and stops at a
    slug it has already seen, so a cycle already in the data cannot loop.
    """
    if changes.title is not UNSET and (
            not isinstance(changes.title, str) or not changes.title.strip()):
        raise UsageError("a title must not be empty")
    for what, value in (("the title", changes.title),
                        ("the assignee", changes.assignee)):
        if isinstance(value, str):
            check_encodable(value, what)
    _check_scale(changes.priority, PRIORITIES, "priority")
    _check_scale(changes.effort, SIZES, "effort")
    _check_scale(changes.complexity, SIZES, "complexity")

    if changes.add_tags:
        # Read only when a tag is added: an inherited tag list a missing
        # parent leaves unknown stops only a command that applies a tag
        # (TCW-109 Design 3.4, row b).
        registered = {_tag(t) for t in registered_tags}
        for tag in changes.add_tags:
            if _tag(tag) not in registered:
                raise UsageError(f"tag {tag!r} is not registered for this project")

    for blocker in changes.add_blocked_by:
        if _as_slug(blocker, current_project, "blocked-by") == item_slug:
            raise UsageError(f"{item_slug} cannot block itself")
    for blocker in changes.remove_blocked_by:
        _as_slug(blocker, current_project, "blocked-by")

    if changes.parent is UNSET or changes.parent is None:
        return
    parent = _as_slug(changes.parent, current_project, "parent")
    if parent == item_slug:
        raise UsageError(f"{item_slug} cannot be its own parent")
    if item_slug is None:
        return
    seen: set[Slug] = set()
    ancestor: Slug | None = parent
    while ancestor is not None and ancestor.project == current_project \
            and ancestor not in seen:
        if ancestor == item_slug:
            raise UsageError(
                f"making {parent} the parent of {item_slug} would make a cycle")
        seen.add(ancestor)
        ancestor = parent_of(ancestor)


def _merged(current: tuple, add: Iterable, remove: Iterable) -> tuple:
    removed = set(remove)
    out = [v for v in current if v not in removed]
    for value in add:
        if value not in out and value not in removed:
            out.append(value)
    return tuple(out)


def apply_changes(item: Item, changes: Changes) -> Item:
    """The item with `changes` applied. Pure; validate the changes first."""
    project = item.slug.project
    updates: dict[str, Any] = {}
    for name in ("title", "priority", "effort", "complexity", "assignee"):
        value = getattr(changes, name)
        if value is not UNSET:
            updates[name] = value
    if changes.parent is not UNSET:
        updates["parent"] = (None if changes.parent is None
                             else _as_slug(changes.parent, project, "parent"))
    updates["tags"] = _merged(item.tags, map(_tag, changes.add_tags),
                              map(_tag, changes.remove_tags))
    updates["blocked_by"] = _merged(
        item.blocked_by,
        (_as_slug(s, project, "blocked-by") for s in changes.add_blocked_by),
        (_as_slug(s, project, "blocked-by") for s in changes.remove_blocked_by))
    return replace(item, **updates)


def blocks_of(slug: Slug, items: Iterable[Item]) -> list[Slug]:
    """The items `slug` blocks. Nothing stores this; it is read off blocked-by."""
    return [item.slug for item in items if slug in item.blocked_by]


# ---------------------------------------------------------------------------
# The stage table

# Column values. `kind`: a flow stage is part of the forward path, a terminal
# stage ends it, and a side stage is worked on but never moved into.
FLOW, TERMINAL, SIDE = "flow", "terminal", "side"
# `artifact`: one revised document, numbered rounds, or no files at all.
DOCUMENT, ROUNDS, NO_ARTIFACT = "document", "rounds", "none"
# Built-in gate names, as the `gates` column and `gates_for` give them.
RECORDS_GATE, COMPLETION_GATE = "records", "completion"


@dataclass(frozen=True)
class Stage:
    name: str
    kind: str
    artifact: str
    optional: bool  # may a project disable it
    verdict: bool  # do its rounds carry an accepted/rejected verdict
    on_reject: str | None  # where a rejected round sends the item
    completion: bool  # finished work moves here
    discard: bool  # abandoned work moves here
    prompt: bool  # TCW ships a built-in prompt, tcw/work/prompts/<name>.md
    gates: tuple[str, ...]  # built-in gates that run on a move into it


def _row(name, kind, artifact, optional=False, verdict=False, on_reject=None,
         completion=False, discard=False, prompt=True, gates=()):
    return Stage(name, kind, artifact, optional, verdict, on_reject, completion,
                 discard, prompt, gates)


# The only place a stage is named. Order is the order of the lifecycle.
STAGES: tuple[Stage, ...] = (
    _row("inbox", FLOW, NO_ARTIFACT),
    _row("request", FLOW, DOCUMENT),
    _row("spec", FLOW, DOCUMENT, optional=True),
    _row("plan", FLOW, DOCUMENT, optional=True),
    _row("implement", FLOW, ROUNDS),
    _row("review", FLOW, ROUNDS, optional=True, verdict=True,
         on_reject="implement"),
    _row("qa", FLOW, ROUNDS, optional=True, verdict=True, on_reject="implement"),
    _row("completed", TERMINAL, NO_ARTIFACT, completion=True, prompt=False,
         gates=(COMPLETION_GATE,)),
    _row("discarded", TERMINAL, NO_ARTIFACT, discard=True, prompt=False),
    _row("postmortem", SIDE, DOCUMENT, optional=True),
)

_BY_NAME = {s.name: s for s in STAGES}
_INDEX = {s.name: i for i, s in enumerate(STAGES)}


def stage(name: str) -> Stage:
    try:
        return _BY_NAME[name]
    except (KeyError, TypeError):
        raise UsageError(
            f"unknown stage {name!r}; the stages are "
            f"{', '.join(s.name for s in STAGES)}") from None


def is_stage(name: object) -> bool:
    return isinstance(name, str) and name in _BY_NAME


def completion_stage() -> str:
    return next(s.name for s in STAGES if s.completion)


def discard_stage() -> str:
    return next(s.name for s in STAGES if s.discard)


def inbox_stage() -> str:
    """The first flow stage: where a raw entry waits before it is taken on."""
    return next(s.name for s in STAGES if s.kind == FLOW)


def start_stage() -> str:
    """Where `new` puts an item: the first flow stage that has an artifact."""
    return next(s.name for s in STAGES
                if s.kind == FLOW and s.artifact != NO_ARTIFACT)


def flow_order(enabled: frozenset[str]) -> tuple[str, ...]:
    return tuple(s.name for s in STAGES if s.kind == FLOW and s.name in enabled)


def position(name: str) -> int:
    """The stage's place in the table. The completion stage sorts after every
    flow stage because the table lists it after them; `is_skip` relies on it."""
    return _INDEX[stage(name).name]


def next_stage(current: str, enabled: frozenset[str]) -> str:
    """The next enabled flow stage after `current`, or the completion stage.

    Only a flow stage has a next stage. `advance` never asks for one from a
    terminal or side stage, so doing so is a programming error, raised loudly.
    """
    here = stage(current)
    if here.kind != FLOW:
        raise ValueError(f"a {here.kind} stage ({current}) has no next stage")
    for later in STAGES[position(current) + 1:]:
        if later.kind == FLOW and later.name in enabled:
            return later.name
    return completion_stage()


def is_skip(current: str, target: str, enabled: frozenset[str]) -> bool:
    """True when moving forward from `current` to `target` passes over at least
    one enabled flow stage. A backward move, and any move to the discard stage,
    is never a skip."""
    if stage(target).discard:
        return False
    low, high = position(current), position(target)
    return any(s.kind == FLOW and s.name in enabled
               for s in STAGES[low + 1:high])


def implementation_stage(enabled: frozenset[str]) -> str:
    """The last enabled rounds stage whose rounds carry no verdict."""
    return [s.name for s in STAGES if s.kind == FLOW and s.name in enabled
            and s.artifact == ROUNDS and not s.verdict][-1]


def records_gate_stage(enabled: frozenset[str]) -> str:
    """The stage after the implementation. The line the records gate guards
    lies just before it (`passes_records_gate`)."""
    return next_stage(implementation_stage(enabled), enabled)


def passes_records_gate(current: str | None, target: str,
                        enabled: frozenset[str]) -> bool:
    """Whether a move from `current` to `target` is one the records gate
    checks (TCW-255): any move into the stage after the implementation, and
    one to a later stage from before that line. An item with no stage, or a
    discarded one, may never have been checked, so it counts as before it."""
    line = position(records_gate_stage(enabled))
    if stage(target).discard or position(target) < line:
        return False
    return position(target) == line or current is None \
        or stage(current).discard or position(current) < line


def gates_for(current: str | None, target: str,
              enabled: frozenset[str]) -> tuple[str, ...]:
    """The built-in gates of a move from `current` to `target`."""
    gates = stage(target).gates
    if passes_records_gate(current, target, enabled):
        gates += (RECORDS_GATE,)
    return gates


#: What an item folder's last part starts with: its date, in the files
#: backend, or its ticket key, in Jira (TCW-114 Design 5.1).
_ITEM_PREFIX = re.compile(r"^(\d{4}-\d{2}-\d{2}|[A-Z][A-Z0-9_]*-[1-9][0-9]*)-")


def item_prefix(last_part: str) -> str | None:
    """The date or ticket key an item folder's name starts with, or None."""
    found = _ITEM_PREFIX.match(last_part) if isinstance(last_part, str) else None
    return found.group(1) if found else None
