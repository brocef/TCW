"""`tcw validate` — one aggregate soundness pass over the current project.

Passes over the scan roots (the project's taxonomy, capabilities and work
stores wherever each resolves — moved by `<c>.path` or kept in another
repository):

  (a) YAML well-formedness — every ``*.yaml`` loads via the unique-key loader
      (duplicate keys included); a parse error is a problem. Any shape is
      accepted, *except* that a file TCW writes as a record
      (``OWNED_YAML_NAMES``) must be a mapping.
  (b) ``tcw://`` links — every ``*.md`` link-target ``](tcw://…)`` resolves
      (code spans stripped first, so examples that teach the scheme don't fail).
  (c) component ``check()`` — taxonomy + capabilities, unless (a) hit a syntax
      error or a record of the wrong shape (they re-load the file and raise).
  (d) when (a) skipped (c): each tree store's open failure or leftover pre-2.5.0
      store config file, so malformed YAML cannot hide either.
  (e) the work checks (TCW-70 Design 10.1), and an invalid latest verdict
      round in any item (TCW-73 Design 6.1.7).

Every problem is a `Finding` (TCW-73 Design 6.3) with a severity of `error`,
`warning` or `unresolved`; only errors fail the command. What is said about
the run rather than found in it — checks skipped, files not read — goes to
the `notes` list a caller passes, for stderr.
"""

from __future__ import annotations

import errno
from bisect import bisect_right
import os
import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import TYPE_CHECKING, Literal

import yaml

from tcw.errors import InheritedUnavailable, ProjectGraphError, Unreachable
from tcw.findings import Finding, Run, of
from tcw.errors import TcwError
from tcw.front_matter import parse as parse_front_matter
from tcw.object_folders import STATE_FILES, unread_folders, walk
from tcw.project_files import LEGACY_SENTINEL, SENTINEL, legacy_config
from tcw.locate import MISSING, UNRESOLVED
from tcw.ids import FullId
from tcw.refs import parse_address, resolve_address
from tcw.store.yaml_source import DuplicateKey, load as _load_named_yaml, safe_load
from tcw.store.base import StoreLocationUnusable, StoreNotProvisioned
from tcw.store.project import _exists, _is_dir, closed_folder
from tcw.store.fs import (
    OWNED_YAML_NAMES, STORE_CLASSES, FsCapabilitiesStore, FsTaxonomyStore,
    WorkLocation, _UniqueKeyLoader, closed_stores, declared_url, load_yaml,
)
from tcw.links import find_links
from tcw.output import path_text

if TYPE_CHECKING:
    from tcw.work.model import Item

_COMPONENTS = ("taxonomy", "capabilities", "work")
# Fenced block: an opening ``` / ~~~ run (line-start) to a matching closing run.
# A rename reads a file with its line endings as they are, so `\r` may end one.
_FENCE_RE = re.compile(r"^[ \t]*(`{3,}|~{3,})[^\n]*\n.*?^[ \t]*\1[ \t\r]*$",
                       re.MULTILINE | re.DOTALL)
# Inline code span: a backtick run not adjacent to more backticks, closed by an
# equal-length run (CommonMark-ish — handles adjacent runs in scheme-teaching docs).
_INLINE_CODE_RE = re.compile(r"(?<!`)(`+)(?!`).*?(?<!`)\1(?!`)", re.DOTALL)

WORK_STATE_FILE = STATE_FILES["work"]


@dataclass(frozen=True)
class ValidationTarget:
    """Storage-neutral identity of one object to validate.

    For `axis="work"`, `ref` is the item's folder name and `item` the item as
    the caller last read or wrote it, when it has one (TCW-73 Design 6.4)."""

    axis: Literal["taxonomy", "capabilities", "work"]
    ref: str
    item: "Item | None" = field(default=None, compare=False)


def code_spans(md: str) -> list[tuple[int, int]]:
    """`(start, end)` in `md` of each code span, sorted and not overlapping:
    fenced blocks first, then inline spans found in the text the fences
    leave, so a `tcw://` example in code is never read as a link. Located
    rather than deleted, so a rewrite can change the text around them by
    position (TCW-114 Design 6.2)."""
    fences = [m.span() for m in _FENCE_RE.finditer(md)]
    # The text the fences leave, with where each of its characters was.
    kept, where, at = [], [], 0
    for start, end in [*fences, (len(md), len(md))]:
        kept.append(md[at:start])
        where.extend(range(at, start))
        at = end
    rest = "".join(kept)
    spans = list(fences)
    for m in _INLINE_CODE_RE.finditer(rest):
        if m.end() > m.start():
            spans.append((where[m.start()], where[m.end() - 1] + 1))
    merged: list[tuple[int, int]] = []
    for start, end in sorted(spans):
        if merged and start <= merged[-1][1]:
            merged[-1] = (merged[-1][0], max(merged[-1][1], end))
        else:
            merged.append((start, end))
    return merged


def _in_code(md: str):
    """A function that says whether the character at a position of `md` is in a
    code span. The spans are sorted and do not overlap, so one look is enough,
    however many there are."""
    spans = code_spans(md)
    starts = [start for start, _ in spans]

    def inside(at: int) -> bool:
        found = bisect_right(starts, at) - 1
        return found >= 0 and at < spans[found][1]
    return inside


def links_outside_code(md: str):
    """Each `Link` of `md` outside every code span, in any form Markdown has
    for one (`tcw.links`), its scheme in any case and the address as written."""
    in_code = _in_code(md)
    for link in find_links(md):
        if not in_code(link.begin) and not in_code(link.after - 1):
            yield link


#: What marks the link before it as known to lead to nothing (TCW-14).
KNOWN_MISSING = "<!-- tcw: known-missing -->"
# Any comment that starts with `tcw:`; `<!-- tcw-example: … -->` is none.
# One that is never closed is read up to the next comment only, or many of them
# would take a time that grows with the square of their number.
_MARK_RE = re.compile(r"<!--[ \t]*(tcw):((?:(?!-->|<!--).)*)-->", re.IGNORECASE | re.DOTALL)


def known_missing_marks(md: str) -> tuple[set[int], list[tuple[int, str]]]:
    """The links of `md` that a mark directly follows, each by the `end` that
    `links_outside_code` gives, and `(position, message)` for each comment
    that starts with `tcw:` and marks nothing. Spaces and tabs may stand
    between a link and its mark. One inside code is text. A `[ref]: …` line
    takes no mark: with one, Markdown would not read it as a definition."""
    in_code = _in_code(md)
    after = {link.after: link.end for link in links_outside_code(md)}
    marked: set[int] = set()
    wrong: list[tuple[int, str]] = []
    for m in _MARK_RE.finditer(md):
        if in_code(m.start()):
            continue
        if m.group(1) != "tcw" or m.group(2).strip() != "known-missing":
            wrong.append((m.start(), f"`{' '.join(m.group().split())}` is no mark TCW "
                                     f"knows; the one it knows is `{KNOWN_MISSING}`"))
            continue
        at = len(md[:m.start()].rstrip(" \t"))
        if at in after:
            marked.add(after[at])
        else:
            wrong.append((m.start(), f"`{KNOWN_MISSING}` follows no link that is checked; "
                                     f"it stands directly after `[text](tcw://…)`"))
    return marked, wrong


def _rel(f: Path, project_root: Path) -> str:
    try:
        return str(f.relative_to(project_root))
    except ValueError:
        return str(f)


def _read_text(f: Path) -> tuple[str | None, str | None]:
    """`(text, None)`, or `(None, problem)` for a file that cannot be read.
    Never opens anything but a regular file: a named pipe would block the read,
    and no exception rescues that."""
    try:
        if not f.is_file():
            return None, "not a regular file"
        return f.read_text(encoding="utf-8"), None
    except UnicodeDecodeError:
        return None, "not valid UTF-8"
    except OSError as e:
        return None, f"cannot be read ({e.strerror or e.__class__.__name__})"


def _iter(root: Path, pattern: str):
    if root.is_file():
        return [root] if root.match(pattern) else []
    return sorted(root.rglob(pattern))


def _tree_roots(project_root: Path, skip: "set[str] | frozenset[str]" = frozenset()
                ) -> dict[str, "Path | ValueError | InheritedUnavailable"]:
    """Each tree store this project has, at its resolved root — or why it could
    not be opened. Resolved once, so scanning and checking cannot disagree about
    where a store is. A store moved by `<c>.path` or kept in another repository
    is found here; testing for `docs/<c>` found neither.

    The rule `find_component_project` uses: a store that opens is here when its root is a
    directory, and one that will not open is reported — which includes a
    removed `extends` key in a project with no tree of its own.
    """
    roots: dict[str, Path | ValueError] = {}
    for comp in ("taxonomy", "capabilities"):
        if comp in skip:
            continue
        try:
            root = STORE_CLASSES[comp].open(project_root).root
        except ValueError as e:
            roots[comp] = e
            continue
        except InheritedUnavailable as e:
            # Opening reads no other project (TCW-112 Design 1.1), so this
            # is not expected; kept so that a store that ever does is
            # reported by its check rather than stopping the run.
            roots[comp] = e
            continue
        if _is_dir(root):
            roots[comp] = root
    return roots


def _scan_roots(project_root: Path, trees: dict) -> list[Path]:
    roots = [r for r in trees.values() if isinstance(r, Path)]
    try:
        roots.append(WorkLocation.open(project_root).root)
    except (ValueError, Unreachable, ProjectGraphError):
        roots.append(project_root / "docs" / "work")
    return roots


def _under(p: Path, d: Path) -> bool:
    return p == d or d in p.parents


def _claims_work(project_root: Path) -> bool:
    """Whether the project's config asks for a work store at all.

    A `work:` section that configures only tags or documentation entries is not
    a claim about *where* the store is; a `path` or a `repository` is. Read
    permissively — a config too broken to parse is reported by the graph check
    long before this, and answering True there would bury that behind a
    second, worse message.
    """
    try:
        config = load_yaml(project_root / SENTINEL, unique=True)
    except Exception:
        return False
    section = config.get("work") if isinstance(config, dict) else None
    if not isinstance(section, dict):
        return False
    return section.get("path") is not None or section.get("repository") is not None


def _work_root(project_root: Path) -> Path | None:
    try:
        return WorkLocation.open(project_root).root
    except (ValueError, Unreachable, ProjectGraphError):
        return None


def _checks_work(project_root: Path) -> bool:
    """Whether to run the work checks: on a project that has a work store or
    claims one.

    A project that *claims* a work store and cannot open one has to say why — a
    declared-but-unprovisioned board, a `work.path` typo — rather than silently
    skipping the check. But "has a tcw-config.yaml" is true of every project, and a
    project may legitimately keep no board at all: a repository root registered
    purely so its packages can reach each other. Claiming one means a `work:`
    `path` or `repository`, or a tree on disk.
    """
    root = _work_root(project_root)
    return (root is not None or _exists(project_root / "docs" / "work")
            or _claims_work(project_root))


def _configured_path_problem(project_root: Path, comp: str) -> str | None:
    """A configured `<comp>.path` that is present and holds no store, or None.

    **Asked independently of resolution, and that is the whole point.** The
    resolution ladder treats an unusable configured path as a location that did
    not work out and moves on to the declaration, which is right for reading and
    wrong for a command whose entire job is enumerating configuration problems.
    Two faults were reported as one, and `_run_check` collapses any opening
    failure into a single string, so even a compound message still counts once.

    Running this only when resolution fails would miss the user it helps most:
    the one whose declared store provisions fine, so nothing ever tells them the
    path they wrote is wrong and they quietly read a second copy of the board.

    **Silent when the path is absent.** With a declaration present that is the
    ordinary case the declaration exists for, and reporting it would make every
    provisioned project noisy. Presence is tested here rather than inferred from
    the message, because `_open_at` raises the same text for a path that is
    missing and one that is a file.

    Asks the component's own `_open_at` rather than re-listing what a store
    looks like. A third spelling of the store layout is exactly the drift the
    shared ladder exists to prevent.
    """
    from tcw.store.fs import LocationProjectAbsent
    config_path = project_root / SENTINEL
    try:
        config = load_yaml(config_path, unique=True)
    except Exception:
        return None                      # reported by the YAML pass above
    section = config.get(comp) if isinstance(config, dict) else None
    configured = section.get("path") if isinstance(section, dict) else None
    if not isinstance(configured, str) or not configured.strip():
        return None
    store_cls = STORE_CLASSES[comp]
    try:
        # Raises for an address naming a project that is not here: the
        # declaration answers for that one, or the opening itself reports it.
        raw_root = store_cls._local_root(project_root, configured,
                                         url=declared_url(section))
        try:
            raw_root.stat()
            if raw_root.is_dir() and not os.access(raw_root, os.R_OK | os.X_OK):
                return (f"{path_text(config_path)}: {comp}.path cannot be read: "
                        f"{path_text(raw_root)}: {os.strerror(errno.EACCES)}")
        except (FileNotFoundError, NotADirectoryError):
            return None
        except OSError as error:
            if not section.get("repository"):
                return None              # the opening itself reports it
            return (f"{path_text(config_path)}: {comp}.path cannot be read: "
                    f"{path_text(raw_root)}: {error.strerror}")
        store_cls._open_at(raw_root, project_root, config_path,
                           external=True, must_exist=True)
    except LocationProjectAbsent:
        return None                      # not here, which is not wrong
    except StoreLocationUnusable as unusable:
        return str(unusable)
    except Exception:
        # Anything else is either not this check's business or is already
        # reported by the component check beside it. Never swallow it into a
        # second, differently worded copy of the same fault.
        return None
    return None


def _path_findings(project_root: Path, comp: str,
                   findings: list[Finding]) -> list[Finding]:
    """`_configured_path_problem` as a finding, unless an error among
    `findings`, the component's own, already says it."""
    configured = _configured_path_problem(project_root, comp)
    if configured is None:
        return []
    configured = _config_message(ValueError(configured), project_root)
    if any(f.severity == "error" and configured in f.message for f in findings):
        return []
    return [Finding("error", _config_file(project_root), configured)]


def _taxonomy_failure(project_root: Path, said: list[Finding],
                      path_said: bool) -> str | None:
    """Why the project's taxonomy cannot be opened, when that is an error and
    the run has already said it: in `said`, or, with `path_said`, as a
    `taxonomy.path` the configuration checks refuse in their own words. None
    when it opens, when what it needs is only not on this machine, and when
    the reason is another one that nothing has said yet."""
    from tcw.store.fs import LocationProjectAbsent, closed_store
    try:
        store = FsTaxonomyStore.open(project_root)
        closed = closed_store(store)
        if closed is not None and any(
                f.severity == "error" and "cannot be read: " in f.message
                and (f.where in (_rel(store.root, project_root),
                                 # The default, which may be a link elsewhere.
                                 _rel(project_root / "docs" / "taxonomy", project_root))
                     # The path as configured, which may hold `..` or a link.
                     or f.message.startswith("taxonomy.path cannot be read: ")) for f in said):
            return closed
    except (StoreNotProvisioned, LocationProjectAbsent, Unreachable, InheritedUnavailable):
        return None
    except (ValueError, ProjectGraphError) as error:
        reason = _config_message(error, project_root)
        if path_said and reason.startswith("taxonomy.path") \
                or any(f.severity == "error" and reason in f.message for f in said):
            return str(error)
    return None


def _unreadable_defaults(project_root: Path) -> list[Finding]:
    """An error for each store kept at its default `docs/<store>` that this
    user may not read. Such a folder reads as absent or empty, and a project
    may keep no such store, so nothing else would say it was not checked."""
    from tcw.config import STORE_COMPONENTS
    from tcw.store.fs import load_config
    try:
        config = load_config(project_root / SENTINEL)
    except ValueError:
        return []                        # reported where it is read
    found = []
    for comp in STORE_COMPONENTS:
        section = config.get(comp) if isinstance(config, dict) else None
        if isinstance(section, dict) and section.get("path") is not None:
            continue                     # `_configured_path_problem`'s
        root = project_root / "docs" / comp
        if (closed := closed_folder(root)) is not None:
            found.append(Finding("error", _rel(root, project_root),
                                 f"cannot be read: {closed}"))
    return found


def _location_findings(project_root: Path) -> dict[str, "Finding | None"]:
    """Each store whose configured location cannot be used, with the finding
    that says why (TCW-110 Design 7.1, 7.2): None when another finding
    already does (an absolute or `~` path, reported by `config_findings`).
    The store is then left out of the checks that would open it, so the run
    goes on and says it once, at the key.

    A folder address naming a project that is not on this machine is
    `unresolved`, unless the store declares a repository, which then answers
    as it does for any unusable location; an unknown project, a graph problem,
    a malformed address and a loop are errors."""
    from tcw.config import STORE_COMPONENTS, store_location_problem
    from tcw.ids import has_scheme
    from tcw.store.base import StoreDeclarationError
    from tcw.store.fs import LocationProjectAbsent, store_location
    try:
        config = load_yaml(project_root / SENTINEL, unique=True)
    except Exception:
        return {}
    found: dict[str, Finding | None] = {}
    where = _config_file(project_root)
    for comp in STORE_COMPONENTS:
        section = config.get(comp) if isinstance(config, dict) else None
        value = section.get("path") if isinstance(section, dict) else None
        if store_location_problem(None, value) is not None:
            found[comp] = None
        if not isinstance(value, str) or not has_scheme(value):
            continue
        try:
            store_location(project_root, comp, value)
        except LocationProjectAbsent as absent:
            if section.get("repository") is None:
                found[comp] = Finding("unresolved", where, f"{comp}.path: {absent}")
        except (ProjectGraphError, StoreDeclarationError) as error:
            text = _config_message(error, project_root)
            found[comp] = Finding("error", where, text if text.startswith(f"{comp}.path")
                                  else f"{comp}.path: {text}")
    return found


def _config_file(project_root: Path) -> str:
    return _rel(project_root / SENTINEL, project_root)


def _config_message(error: Exception, project_root: Path) -> str:
    """An error about the config file, without the path its finding already
    gives as `where`."""
    text = str(error)
    for prefix in (f"{path_text(project_root / SENTINEL)}: ", f"{project_root / SENTINEL}: "):
        if text.startswith(prefix):
            return text[len(prefix):]
    return text


def _store_severity(error: BaseException | None) -> str:
    """The severity of one of the project's own stores that cannot be opened:
    `unresolved` when it is declared and has not been fetched here, so that a
    fresh clone passes (UC-6), and `error` for anything else (TCW-208)."""
    return "unresolved" if isinstance(error, StoreNotProvisioned) else "error"


#: Why a check did not run, where several places say it.
NOT_INHERITED = "a project it inherits from is not available here"
STORE_UNUSABLE = "its store cannot be opened"


def _store_reason(error: BaseException | None) -> str:
    return ("its store has not been fetched" if isinstance(error, StoreNotProvisioned)
            else STORE_UNUSABLE)


def _run_check(project_root: Path, comp: str, identifier: str | None = None,
               unavailable: list | None = None, run: Run | None = None) -> list[Finding]:
    """One component's `check()`, or the reason its store could not be opened.

    Opening is guarded for every component, not just work. A store that is
    declared-but-unprovisioned or declared-malformed raises rather than
    returning problems, and those are exactly the configuration faults
    `tcw validate` exists to report — so an unguarded `open` would abort the
    whole validation with one component's problem instead of listing it beside
    the others. The project-root `tcw-config.yaml` is also not among the YAML-scan
    roots, so nothing else would catch it.

    A project this store inherits from that is not available here (TCW-108
    Design 6.3) could not be checked: the error goes in `unavailable` when
    given, for `tcw validate` to add to that project's one finding (Design
    6.5 row c), and is otherwise an `unresolved` finding of its own. The
    check itself still runs what needs no inherited content and leaves the
    error on the store (TCW-112 Design 6.5); a store that is there and
    cannot be opened is a finding of its own, naming that store's message.
    Whatever kept the check from running whole is said to `run`.
    """
    run = Run() if run is None else run
    store_cls = {"taxonomy": FsTaxonomyStore,
                 "capabilities": FsCapabilitiesStore}[comp]
    opened = False
    try:
        store = store_cls.open(project_root)
        opened = True
        # Inside the guard too: a check can open another store on the way — the
        # capabilities check opens the taxonomy — and that one can fail as well.
        if comp == "capabilities":
            problems = store.check(identifier=identifier)
        else:
            problems = store.check(identifier)
        # The check ran without inherited content it could not read
        # (TCW-112 Design 6.5): said once, at the project's own file.
        missed = store.view_error
        if missed is not None:
            run.skip(NOT_INHERITED, comp)
            if missed.reason == "store":
                problems.append(Finding(
                    "unresolved", _config_file(project_root),
                    f"could not check the {comp} inherited from '{missed.project}': "
                    f"{missed.detail}"))
            elif unavailable is not None:
                unavailable.append(missed)
            else:
                problems.append(Finding("unresolved", _config_file(project_root),
                                        f"{comp}: {missed}"))
    except (ValueError, yaml.YAMLError) as e:
        # A YAML error is one no scan of the files foresaw: still a finding,
        # never the end of the run (TCW-130).
        run.skip("a problem in its files stops it" if opened else _store_reason(e), comp)
        return [Finding(_store_severity(e), _config_file(project_root),
                        f"{comp}: {_config_message(e, project_root)}",
                        comp if opened else "stores")]
    except InheritedUnavailable as e:
        run.skip(NOT_INHERITED, comp)
        if unavailable is not None:
            unavailable.append(e)
            return []
        return [Finding("unresolved", _config_file(project_root),
                        f"{comp}: {_config_message(e, project_root)}")]
    except Unreachable as e:
        # Another store this check opens is not on this machine (TCW-110
        # Design 7.2): it could not be checked, and the run goes on.
        run.skip("a store it needs is not on this machine", comp)
        return [Finding("unresolved", _config_file(project_root),
                        f"{comp}: {_config_message(e, project_root)}")]
    except ProjectGraphError as e:
        run.skip(_store_reason(e), comp)
        return [Finding("error", _config_file(project_root),
                        f"{comp}: {_config_message(e, project_root)}", "stores")]
    return problems


def _target_roots(project_root: Path, target: ValidationTarget) -> list[Path]:
    """Resolve a taxonomy or capabilities target through the filesystem
    adapter's private view."""
    if target.axis == "taxonomy":
        store = FsTaxonomyStore.open(project_root)
    elif target.axis == "capabilities":
        store = FsCapabilitiesStore.open(project_root)
    else:
        raise ValueError(f"validate cannot target the {target.axis!r} axis")
    return store._validation_resources(target.ref)


def _walked_folders(project_root: Path) -> tuple[list[Path], list[Path]]:
    """Two kinds of folder in this project's stores, resolved. Every object's
    `resources/`: what the YAML scan leaves alone and the link scan reads
    leniently (TCW-111 Design 2.2). And every folder this user may not read:
    the store's check says so once, and a file in it whose name can still be
    listed is not reported too (TCW-256). Found by each store's walk, so a
    folder named `resources` that is no object's is not among them. A store
    that will not open has none here; its own check reports why."""
    found: list[Path] = []
    closed: list[Path] = []

    def add(root: Path, walked) -> None:
        found.extend((root / p).resolve() for p in walked.resources)
        closed.extend((root / p).resolve() for p in unread_folders(root, walked))
        if closed_folder(root) is not None:
            closed.append(root.resolve())
    for comp in ("taxonomy", "capabilities"):
        try:
            store = STORE_CLASSES[comp].open(project_root)
        except (ValueError, TcwError):
            continue
        add(store.root, walk(store.root, comp, layout=store.layout))
    work_root = _work_root(project_root)
    if work_root is not None:
        add(work_root, walk(work_root, "work"))
    return found, closed


def _front_matter_records(project_root: Path) -> set[Path]:
    """Every object's `description.md`, resolved, in this project's stores
    that keep their records' fields as front matter (TCW-183 Design 8.1). A
    store that will not open has none here; its own check reports why."""
    from tcw.object_folders import DESCRIPTION, FRONT_MATTER
    found: set[Path] = set()
    for comp in ("taxonomy", "capabilities"):
        try:
            store = STORE_CLASSES[comp].open(project_root)
        except (ValueError, TcwError):
            continue
        if store.layout != FRONT_MATTER:
            continue
        for id_path in walk(store.root, comp, layout=store.layout).objects:
            file = store.root / id_path / DESCRIPTION
            if file.is_file():
                found.add(file.resolve())
    return found


def _record_files(project_root: Path) -> set[Path]:
    """The files the taxonomy and capabilities checks read, resolved: each
    object's state file, and its `description.md` where that may hold its
    fields. A YAML problem in one of these stops those checks, which would
    read it again and fail; one in any other file stops nothing (TCW-130).
    Named by the folder's place in the store's walk, whatever the file is
    called: a state file loose at the store's root is no object's."""
    from tcw.object_folders import DESCRIPTION, FRONT_MATTER
    found: set[Path] = set()
    for comp in ("taxonomy", "capabilities"):
        try:
            store = STORE_CLASSES[comp].open(project_root)
        except (ValueError, TcwError):
            continue
        names = (STATE_FILES[comp],
                 *((DESCRIPTION,) if store.layout == FRONT_MATTER else ()))
        for id_path in walk(store.root, comp, layout=store.layout).objects:
            found.update((store.root / id_path / name).resolve() for name in names)
    return found


def _on_file_lines(error: yaml.YAMLError, shift: int) -> yaml.YAMLError:
    from tcw.front_matter import on_file_lines
    return on_file_lines(error, shift)


def _front_matter_findings(f: Path, raw: str, project_root: Path
                           ) -> tuple[list[Finding], bool]:
    """The YAML findings for a front-matter record's `description.md` whose
    text is `raw`, as the scan makes them for a state file (TCW-183 Design
    8.1): a syntax error, a duplicate key, or front matter that is not a
    mapping, each at the file. Also whether the component checks must be
    skipped. A file with no front matter is the store's to report."""
    found = parse_front_matter(raw)
    if found is None:
        return [], False
    where = _rel(f, project_root)
    try:
        data = _load_named_yaml(found.yaml_text, f, _UniqueKeyLoader)
    except yaml.YAMLError as e:
        stops = not isinstance(e, DuplicateKey)
        if isinstance(e, yaml.MarkedYAMLError):
            # Counted from the YAML's first line; the opening `---` is above it.
            e = _on_file_lines(e, 1)
        return [Finding("error", where, str(e))], stops
    if data is not None and not isinstance(data, dict):
        return [Finding("error", where,
                        f"expected a mapping, found {type(data).__name__}")], True
    return [], False


def _file_findings(project_root: Path, roots: list[Path], run: Run | None = None
                   ) -> tuple[list[Finding], bool]:
    """(a) and (b) over `roots`: YAML well-formedness, and `tcw://` links. They
    share one list, in the order of the files, so each finding names its check.
    Also whether a YAML problem was found that the component checks would
    raise on re-reading."""
    run = Run() if run is None else run
    problems: list[Finding] = []
    yaml_syntax_error = False
    # (a) YAML well-formedness, and the shape of the files TCW writes
    #
    # Parsed here rather than through `load_yaml`, because this loop must keep
    # accepting *any* shape: an attachment may hold whatever its author wanted. `load_yaml`'s
    # mapping contract belongs to the records TCW owns, and this is where those
    # are held to it — by name, from `OWNED_YAML_NAMES`.
    #
    # This is the half that makes a corrupt record visible at all. The store
    # deliberately degrades one to empty rather than crashing the board, so
    # without a report here an item whose state file is not a state file reads
    # as healthy everywhere.
    work_root = _work_root(project_root)
    # An object's `resources/` holds whatever its author put there, so a YAML
    # file in it is never parsed: a file that is not valid YAML is a resource
    # like any other, and must not switch the component checks off (TCW-111
    # Design 2.2). Its Markdown is still read for `tcw://` links, below.
    resources, closed = _walked_folders(project_root)
    records = _record_files(project_root)
    shut: dict[Path, str | None] = {}
    if closed:
        run.skip(FOLDER_UNREAD, "files", "links")

    def in_resources(f: Path) -> bool:
        resolved = f.resolve()
        return any(_under(resolved, folder) for folder in resources)

    def in_closed(f: Path) -> bool:
        if closed and any(_under(f.parent.resolve(), folder) for folder in closed):
            return True
        # Any other folder that lists its files and lets none be opened, such
        # as a hidden one, which no store's walk enters: said once, here.
        if f.parent not in shut:
            shut[f.parent] = why = closed_folder(f.parent)
            if why is not None:
                run.skip(FOLDER_UNREAD, "files", "links")
                problems.append(Finding("error", _rel(f.parent, project_root),
                                        f"cannot be read: {why}"))
        return shut[f.parent] is not None

    for root in roots:
        for f in _iter(root, "*.yaml"):
            if in_resources(f) or in_closed(f):
                continue
            if f.name == WORK_STATE_FILE and work_root is not None \
                    and _under(f.resolve(), work_root):
                # The work checks read every item's state file and report one that
                # cannot be read with its file and key; a second line here
                # would only repeat it.
                continue
            text, unreadable = _read_text(f)
            if unreadable is not None:
                problems.append(Finding("error", _rel(f, project_root), unreadable))
                # The component checks would re-read a record's file and fail
                # the same way.
                yaml_syntax_error = yaml_syntax_error or f.resolve() in records
                continue
            try:
                data = _load_named_yaml(text, f, _UniqueKeyLoader)
            except yaml.YAMLError as e:
                problems.append(Finding("error", _rel(f, project_root), str(e)))
                if not isinstance(e, DuplicateKey):   # the checks read past that one
                    yaml_syntax_error = yaml_syntax_error or f.resolve() in records
                continue
            if f.name in OWNED_YAML_NAMES and data is not None and not isinstance(data, dict):
                problems.append(Finding("error", _rel(f, project_root),
                                        f"expected a mapping, found "
                                        f"{type(data).__name__}"))
                # Same reason a syntax error skips (c): the component check
                # re-reads this file through `load_yaml`, which now raises on it.
                yaml_syntax_error = yaml_syntax_error or f.resolve() in records

    # (a) again, for records whose fields are a description's front matter
    # (TCW-183 Design 8.1), and (b) tcw:// link resolution, in their bodies only.
    fronts = _front_matter_records(project_root)
    for root in roots:
        for f in _iter(root, "*.md"):
            if in_closed(f):
                continue
            raw, unreadable = _read_text(f)
            above = 0                    # the lines of the file before `raw`
            if unreadable is None and f.resolve() in fronts:
                found, stops = _front_matter_findings(f, raw, project_root)
                problems += found
                yaml_syntax_error = yaml_syntax_error or stops
                parsed = parse_front_matter(raw)
                if parsed is not None:
                    above = raw[:parsed.body_start].count("\n")
                    raw = parsed.body
            if unreadable is not None:
                # A resource that cannot be read as text is still a resource:
                # said, not counted against the project.
                run.skip("a file could not be read", "links")
                if in_resources(f):
                    problems.append(Finding("warning", _rel(f, project_root),
                                            f"not checked for tcw:// links: {unreadable}",
                                            "links"))
                else:
                    problems.append(Finding("error", _rel(f, project_root), unreadable))
                    # A record's own description, as for a state file above.
                    yaml_syntax_error = yaml_syntax_error or f.resolve() in records
                continue
            def at_line(position: int) -> str:
                return f"{_rel(f, project_root)}:{above + raw[:position].count(chr(10)) + 1}"

            marked, wrong = known_missing_marks(raw)
            for link in links_outside_code(raw):
                start, end, uri = link.start, link.end, link.address
                r = resolve_address(project_root, uri)
                if r.ok:
                    if end in marked:
                        # Whether a folder is there is not looked up.
                        why = "and it exists" if isinstance(parse_address(uri), FullId) \
                            else "which only an object's address can be"
                        problems.append(Finding(
                            "warning", at_line(start), f"{uri} is marked as known to be "
                            f"missing, {why}; remove `{KNOWN_MISSING}`", "links"))
                    continue
                if end in marked and r.outcome == MISSING:
                    run.known_missing += 1
                    continue
                # A project declared but not on this machine is reported and
                # not counted (TCW-70 Design 12.1, TCW-110 Design 6.3).
                level = "unresolved" if r.outcome == UNRESOLVED else "error"
                # A message about the address's form already starts with it.
                message = r.reason if r.reason.startswith(uri) else f"{uri} → {r.reason}"
                problems.append(Finding(level, _rel(f, project_root), message, "links",
                                        missing_link=r.outcome == MISSING))
            problems += [Finding("warning", at_line(position), message, "links")
                         for position, message in wrong]
    return of("files", problems), yaml_syntax_error


TRACKED_PERSONAL_FILE = ("tracked; personal configuration should stay out of "
                         "version control (stop tracking it and list it in "
                         ".tcw/.gitignore)")
#: Spec Design 4.3: a 4.0 project still holding a 3.x root file.
LEFTOVER_LEGACY_FILE = ("a TCW 3.x configuration file at the root of a TCW 4 "
                        "project; TCW 4 reads .tcw/tcw-config.yaml only, so delete "
                        "this one")
#: TCW-116 Design 2.7: a `tcw migrate` that stopped, its progress record kept.
UNFINISHED_MIGRATION = ("an unfinished 'tcw migrate': run 'tcw migrate' again in "
                        "this project to finish it")
#: TCW-159: a progress record a re-run would refuse (B17), a file changed
#: since the run stopped; followed by `tcw migrate`'s own B17 line.
STALE_MIGRATION = ("an unfinished 'tcw migrate' whose progress record does not "
                   "match the project: ")


def config_findings(project_root: Path) -> list[Finding]:
    """The layered configuration's problems, each an error naming its file
    with the message starting at the key path, and a warning when a personal
    file, the configuration or the manifest, is tracked (TCW-72 Design 5.5,
    10.3; TCW-107 Design 1.9)."""
    from tcw.config import LOCAL_FILE, effective
    from tcw.project_files import LOCAL_MANIFEST
    from tcw.store.fs import passed_over_stores, personal_file_tracked
    config = effective(project_root)
    problems = config.problems
    if config.unreadable:
        # The project graph's check, which every `validate` run makes, already
        # reports a .tcw/tcw-config.yaml that cannot be read, or whose version
        # this TCW cannot read; say it once.
        problems = [p for p in problems
                    if p.key_path != () or p.file != config.root / SENTINEL]
    findings = [Finding("error", p.where or "environment", p.detail)
                for p in problems]
    # A problem in a value a parent passes, and a value a parent's local
    # file may not set: warnings here, errors in that project (TCW-109 1.6).
    findings += [Finding("warning", str(p.file), p.detail)
                 for p in [*config.inherited_problems, *config.inherited_refusals]]
    # A store path leaving a linked worktree that lands on a checkout whose
    # remotes do not name the repository the store declares (TCW-118).
    findings += [Finding("warning", SENTINEL, line)
                 for line in passed_over_stores(project_root, config.values)]
    if personal_file_tracked(project_root):
        findings.append(Finding("warning", LOCAL_FILE, TRACKED_PERSONAL_FILE))
    if personal_file_tracked(project_root, LOCAL_MANIFEST):         # TCW-107 1.9
        findings.append(Finding("warning", LOCAL_MANIFEST, TRACKED_PERSONAL_FILE))
    findings += _unknown_key_findings(project_root)
    findings += _layout_version_findings(project_root)
    from tcw.migrate.progress import PROGRESS
    if (project_root / PROGRESS).is_file():
        # Every command reads the half-migrated tree as finished, so this is
        # an error; the root files it left are the run's to delete, not the
        # person's.
        findings.append(Finding("error", PROGRESS, _unfinished_migration(project_root)))
    elif legacy_config(project_root):
        findings.append(Finding("warning", LEGACY_SENTINEL, LEFTOVER_LEGACY_FILE))
    return findings


def _unknown_key_findings(project_root: Path) -> list[Finding]:
    """A warning for each key of the shared file TCW does not know (TCW-146).
    None for a file that cannot be read, which is reported as that."""
    from tcw.config import _read, dotted
    from tcw.config_keys import unknown_keys
    mapping, _ = _read(project_root / SENTINEL, True, None)
    if not isinstance(mapping, dict):
        return []
    return [Finding("warning", SENTINEL, f"{dotted(path)}: {message}")
            for path, message in unknown_keys(mapping)]


def _unfinished_migration(project_root: Path) -> str:
    """The finding for a progress record: today's, unless a re-run would
    refuse with B17 (a file changed since the run stopped), when it repeats
    that refusal and its advice word for word (TCW-159 Design 3). A record
    that cannot be read keeps today's finding; `tcw migrate` reports it."""
    from tcw.migrate import execute, progress, report
    try:
        record = progress.load(project_root)
        blocker = execute.refusal(record.steps, project_root) if record else None
    except (progress.ProgressUnreadable, OSError):
        blocker = None
    if blocker is None:
        return UNFINISHED_MIGRATION
    return STALE_MIGRATION + report.blocker_line(blocker)[len(f"{blocker.code} "):]


def _layout_version_findings(project_root: Path) -> list[Finding]:
    """TCW-183 Design 6.2: `record-layout: front-matter` in a shared file
    whose `tcw-version` is older than the first TCW that reads the key, which
    an older TCW would read as a project with no records. A file that cannot
    be read, or a value that is neither layout, is reported elsewhere."""
    from tcw.object_folders import FRONT_MATTER, LAYOUT_KEY, LAYOUT_SINCE, layout_of
    from tcw.project_files import VERSION_KEY, _pair
    from tcw.store.fs import load_config
    path = project_root / SENTINEL
    try:
        layout = layout_of(load_config(path))
        # `load_config` leaves out the version, which is about the file.
        raw = safe_load(path.read_text(encoding="utf-8"))
        version = raw.get(VERSION_KEY) if isinstance(raw, dict) else None
        older = isinstance(version, str) and _pair(version) < _pair(LAYOUT_SINCE)
    except (ValueError, OSError, yaml.YAMLError):
        return []
    if layout != FRONT_MATTER or not older:
        return []
    return [Finding("error", SENTINEL,
                    f"{LAYOUT_KEY} is {FRONT_MATTER}, but {VERSION_KEY} is {version}: "
                    f"a TCW older than {LAYOUT_SINCE} would read this project as having "
                    f"no taxonomy or capabilities; run 'tcw project convert-records', "
                    f"which records the version that reads them")]


PROJECTS_STOP = "a problem with the projects stops it"
FOLDER_UNREAD = "a folder could not be read"


def _kept_stores(project_root: Path) -> tuple[str, ...]:
    """The stores this project keeps or says it keeps, read without opening
    any: for a run that stops before they are opened."""
    from tcw.config import STORE_COMPONENTS
    from tcw.store.fs import load_config
    try:
        config = load_config(project_root / SENTINEL)
    except (ValueError, OSError):
        config = None
    kept = []
    for comp in STORE_COMPONENTS:
        section = config.get(comp) if isinstance(config, dict) else None
        default = project_root / "docs" / comp
        if isinstance(section, dict) and (section.get("path") or section.get("repository")) \
                or _exists(default) or closed_folder(default) is not None:
            kept.append(comp)
    return tuple(kept)


def stopped_at_projects(project_root: Path, run: Run) -> None:
    """Tell `run` what a problem in the project graph keeps from running, and
    that a configuration file nothing could read was not checked: the graph
    reports it, so `config_findings` does not."""
    from tcw.store.fs import load_config
    run.did("configuration", "projects")
    try:
        load_config(project_root / SENTINEL)
    except (ValueError, OSError):
        run.skip(f"{SENTINEL} cannot be read", "configuration")
    run.skip(PROJECTS_STOP, "stores", "files", "links", *_kept_stores(project_root))


def _stores_unread(project_root: Path, unusable: dict, closed: list, trees: dict
                   ) -> list[str]:
    """The stores whose files the scan of files and links cannot see, since
    they are closed, not fetched, or not where the configuration says."""
    unread = {*unusable, *(comp for *_, comp in closed),
              *(comp for comp, root in trees.items() if not isinstance(root, Path))}
    try:
        WorkLocation.open(project_root)
    except (ValueError, Unreachable, ProjectGraphError):
        if _checks_work(project_root):           # it keeps one, or claims to
            unread.add("work")
    return [comp for comp in _COMPONENTS if comp in unread]


def validate(project_root: Path, *, target: ValidationTarget | None = None,
             notes: list[str] | None = None,
             unavailable: list | None = None, work: bool = True,
             run: Run | None = None) -> list[Finding]:
    """Every finding for the project ([] = clean). Lines about the run itself
    are appended to `notes` when given; an inherited project a store check
    could not reach goes in `unavailable` when given (see `_run_check`).
    `work=False` leaves out the work checks (e), and nothing else: `tcw
    migrate --no-jira` checks a Jira-backed project so, since those checks
    open the Jira backend (TCW-116 Design 1.1). Each finding names its check,
    and `run`, when given, is told which checks ran and why any did not."""
    notes = [] if notes is None else notes
    run = Run() if run is None else run
    from tcw.store.project import FsProjectRegistry

    # The configuration first: every layer's problems, and a personal file
    # that version control is tracking (TCW-72 Design 5.5, 10.3). A check of
    # one object leaves them to the whole-project run.
    configured = of("configuration", config_findings(project_root)) if target is None else []
    run.did("configuration", "projects")
    graph_problems = FsProjectRegistry.open(project_root).check()
    if graph_problems:
        stopped_at_projects(project_root, run)
        return [*configured, *of("projects", graph_problems)]
    registry = FsProjectRegistry.open(project_root).require_valid()
    # Over the projects this checkout can open. A partial graph makes this scan
    # narrower, never wrong: it can miss a collision a complete checkout would
    # catch, and cannot invent one. The unreachable edges themselves are reported
    # by `tcw validate`'s caller, so they are not silently dropped here.
    from tcw.locate import Locator
    shared = of("stores", _store_overlaps(Locator.of(project_root)))
    run.did("stores")
    if shared:
        run.skip("a problem with the stores stops it", "files", "links",
                 *_kept_stores(project_root))
        return [*configured, *shared]
    if target is not None and target.axis == "work":
        return _work_target_findings(project_root, registry, target)
    unusable = _location_findings(project_root)
    closed: list = []
    if target is None:
        for comp, said in unusable.items():
            run.skip("its store is not on this machine"
                     if said is not None and said.severity == "unresolved"
                     else STORE_UNUSABLE, comp)
        closed = closed_stores(project_root)
        # It opens and reads as empty, so its check would find nothing.
        run.skip("its store cannot be read", *(comp for *_, comp in closed))
        configured = [*configured, *of("stores", [
            *(f for f in unusable.values() if f is not None),
            *_unreadable_defaults(project_root),
            # One at its local path is reported above, or at its key.
            *(Finding("error", _rel(root, project_root), f"cannot be read: {why}")
              for root, why, said, _ in closed if not said)])]
    trees = _tree_roots(project_root, skip=set(unusable)) if target is None else {}
    if target is None:
        unread = _stores_unread(project_root, unusable, closed, trees)
        if unread:
            run.skip(f"the {' and '.join(unread)} store{'s were' if unread[1:] else ' was'} "
                     f"not read", "files", "links")
    if target is not None:
        roots = _target_roots(project_root, target)
        if not roots:
            return [Finding("error", target.ref, f"no such {target.axis} object")]
    else:
        roots = [r for r in _scan_roots(project_root, trees) if _exists(r)]
    problems, yaml_syntax_error = _file_findings(project_root, roots, run)
    run.did("files", "links")
    problems = [*configured, *problems]

    # (c) component checks — skipped when (a) found a file they'd re-raise on
    if yaml_syntax_error:
        notes.append("taxonomy and capabilities checks skipped: a YAML problem "
                     "above stops them")
        run.skip("a YAML problem stops it", *trees)
    else:
        # Every tree store, one that cannot open included, so `_run_check`
        # says why. The work store is not among them: its checks are (e).
        components = [target.axis] if target is not None else list(trees)
        for comp in components:
            if comp in unusable:
                continue            # reported once, at its key
            # Before the component's own check, so a project reads "your path is
            # broken" ahead of whatever the store it fell back to has to say.
            run.did(comp)
            findings = _run_check(project_root, comp, target.ref if target else None,
                                  unavailable, run)
            if any(f.message.startswith("Subject and Feature not checked: ")
                   for f in findings):
                run.skip("the taxonomy its records name was not read", comp)
            if comp == "capabilities" and target is None \
                    and (failure := _taxonomy_failure(
                        project_root, problems,
                        path_said="taxonomy" in unusable
                        and unusable["taxonomy"] is None)) is not None:
                # Said at the taxonomy; here it is only what went unchecked
                # (TCW-254 D4). A check of one object said nothing above.
                kept = [f for f in findings
                        if f.message != f"Subject and Feature not checked: {failure}"]
                if len(kept) < len(findings):
                    notes.append("Subject and Feature of the capabilities not checked: "
                                 "the taxonomy cannot be opened, as said above")
                findings = kept
            problems += of("stores", _path_findings(project_root, comp, findings))
            problems += of(comp, findings)

    # (d) With the component checks skipped by a YAML problem, each tree store
    # still says whether it can open, whether a pre-2.5.0 store config is left
    # in it, and what is wrong with the shape of its folders, which is found
    # from names (TCW-130). Only that much: a message that malformed YAML
    # elsewhere could hide would be found only after fixing something unrelated.
    if yaml_syntax_error and target is None:
        for comp, root in trees.items():
            if isinstance(root, ValueError):
                problems.append(Finding(_store_severity(root), _config_file(project_root),
                                        f"{comp}: {root}", "stores"))
                continue
            try:
                store = STORE_CLASSES[comp].open(project_root)
            except InheritedUnavailable as e:
                if unavailable is not None:
                    unavailable.append(e)
                else:
                    problems.append(Finding("unresolved", _config_file(project_root),
                                            f"{comp}: {e}", "stores"))
                continue
            problems += of("stores", store._legacy_config_problems())
            problems += of(comp, store._shape_findings())

    # (e) The work checks. Not skipped after a YAML problem: they read only the
    # work store, and an unreadable item is one of their own findings.
    if not work:
        run.skip("it was not asked for", "work")
    elif target is None and "work" not in unusable and _checks_work(project_root):
        run.did("work")
        findings, note = _work_findings(project_root, registry, run)
        # A path that cannot be used, when the store it falls back to opens or
        # is only not fetched; any other failure to open already names it.
        problems += of("stores", _path_findings(project_root, "work", findings))
        problems += of("work", findings)
        if note is not None:
            notes.append(note)

    return problems


# ---------------------------------------------------------------------------
# The work checks (TCW-70 Design 10.1).


def _names_folder(finding: Finding, work_path: Path, name: str) -> bool:
    """Whether a finding located at the work store itself is about the folder
    `name`: Jira mode's "the key X names N folders: a, b" lists them after
    its last colon."""
    if Path(finding.where) != work_path:
        return False
    return name in finding.message.rsplit(": ", 1)[-1].split(", ")


def _work_target_findings(project_root: Path, registry,
                          target: ValidationTarget) -> list[Finding]:
    """The checks of one work item that need no network in either mode
    (TCW-73 Design 6.4): YAML and `tcw://` links over its folder, the
    backend's offline check of that folder, and an invalid latest round.

    Two checks need the item's stage or links: the records check on its
    `capabilities.yaml` (when the stage is not terminal) and its `parent` and
    `blocked-by` within this project. They use `target.item` when given; in
    filesystem mode they read its state file otherwise; in Jira mode, with no
    item, they are skipped, so this never contacts Jira. In Jira mode, whenever
    the records check does not run (no item, or a terminal stage), whether
    `capabilities.yaml` parses is still checked, as a full `tcw validate`
    checks it offline whatever the stage. References into other projects are
    left to a full `tcw validate`."""
    from tcw.errors import TcwError
    from tcw.work.fs_backend import FsWorkBackend, work_store_problems
    from tcw.work.gates import (problem_level, project_reader, records_problems,
                                starts_file_problem)
    from tcw.work.jira.backend import JiraBackend, jira_store_problems
    from tcw.work.model import TERMINAL, Slug, stage as table_stage
    from tcw.work.open import open_backend

    from tcw.errors import InheritedUnavailable
    config_file = _config_file(project_root)
    try:
        backend = open_backend(project_root)
    except InheritedUnavailable:
        # Never stopped by an undecided key (TCW-109 Design 3.6).
        return []
    except TcwError as error:
        return [Finding(_store_severity(error.__cause__), config_file,
                        _config_message(error, project_root))]
    folder = Path(backend.work_path) / target.ref
    # An id-path at any depth (TCW-111 Design 5); a folder that is no item of
    # this backend's is no target, whatever is on the disk.
    if not backend.is_item_folder(target.ref):
        return [Finding("error", target.ref, "no such work object")]
    # The items nested in the target's folder are objects of their own, so
    # what is found in their folders is theirs, not the target's.
    nested = [Path(backend.work_path) / p for p in backend.layout.item_folders()
              if p.startswith(target.ref + "/")]

    resolved_folder = folder.resolve()
    resolved_nested = [n.resolve() for n in nested]

    def own(where: str) -> bool:
        path = Path(where.rsplit(":", 1)[0] if re.search(r":\d+$", where) else where)
        path = (path if path.is_absolute() else project_root / path).resolve()
        return _under(path, resolved_folder) and \
            not any(_under(path, n) for n in resolved_nested)
    # (a) leaves the state file to the backend's own check, below.
    problems, _ = _file_findings(project_root, [folder])
    problems = [p for p in problems if own(p.where)]
    if isinstance(backend, JiraBackend):
        store = jira_store_problems(backend.work_path, backend.jira, backend.project)
    elif isinstance(backend, FsWorkBackend):
        store = work_store_problems(backend.work_path, backend.project, backend.config)
    else:
        store = []
    problems += [p for p in store if own(p.where)
                 or _names_folder(p, Path(backend.work_path), target.ref)]
    layout = backend.layout
    problems += round_findings(backend.work_path, backend.project, layout,
                               folders={target.ref}, is_item=backend.is_item_folder)

    item = target.item
    if item is None and isinstance(backend, FsWorkBackend):
        try:
            item = backend.read(target.ref)
        except TcwError:
            item = None              # the backend's check above has said why
    if item is None:
        if isinstance(backend, JiraBackend):
            problems += _declaration_findings(layout, backend.project,
                                              folders={target.ref})
        return problems
    active = item.stage is not None and table_stage(item.stage).kind != TERMINAL
    if active and layout.capabilities_file(item.slug).exists():
        reader = project_reader(project_root, registry)
        problems += [Finding(problem_level(message),
                             str(layout.capabilities_file(item.slug)), message)
                     for message in records_problems(layout, item.slug, reader,
                                                     finished=False)]
    elif isinstance(backend, JiraBackend):
        active = False               # what follows reads the starts file too
        # A finished item's records are not checked, but in Jira mode a full
        # `tcw validate` reports a malformed file whatever the stage, so this
        # does too.
        problems += _declaration_findings(layout, backend.project,
                                          folders={target.ref})
    if active and (problem := starts_file_problem(layout, item.slug)):
        problems.append(Finding("error", str(layout.starts_file(item.slug)), problem))
    refs = ([("parent", item.parent)] if item.parent else []) + \
        [("blocked-by", ref) for ref in item.blocked_by]
    for name, ref in refs:
        if ref.project != backend.project:
            continue
        if not backend.is_item_folder(ref.folder):
            problems.append(Finding("warning", str(layout.item_dir(item.slug) / WORK_STATE_FILE),
                                    f"{name} references a missing item, {ref}"))
    return problems


def _work_findings(project_root: Path, registry, run: Run | None = None
                   ) -> "tuple[list, str | None]":
    """Every work finding for a filesystem-mode project, and a note for stderr
    naming the files whose references could not be checked, or None.

    Unreadable items do not stop the checks: they come from `read_all`, each
    is one error, and every other check runs over the readable items."""
    from tcw.errors import BackendError, ConfigError, InheritedUnavailable
    from tcw.findings import Finding
    from tcw.work.fs_backend import FsWorkBackend, read_all, work_store_problems
    from tcw.work.jira.backend import JiraBackend, jira_store_problems
    from tcw.work.gates import (problem_level, project_reader, records_problems,
                                starts_file_problem)
    from tcw.work.model import TERMINAL, stage as table_stage
    from tcw.work.open import open_backend, reference_resolver
    from tcw.work.references import reference_problems, stage_problems

    run = Run() if run is None else run
    config_file = _config_file(project_root)
    try:
        backend = open_backend(project_root)
    except InheritedUnavailable:
        # A key the store needs is undecided: its checks are skipped, and the
        # gap's own finding says so (TCW-109 Design 3.6).
        run.skip("a setting it needs is not available here", "work")
        return [], None
    except ConfigError:
        # Already reported, file by file, by `config_findings`; a key a
        # parent passes with a problem, as a warning there (TCW-109 1.6).
        run.skip("a problem in the configuration stops it", "work")
        return [], None
    except BackendError as error:
        run.skip(_store_reason(error.__cause__), "work")
        return [Finding(_store_severity(error.__cause__), config_file,
                        _config_message(error, project_root), "stores")], None
    if isinstance(backend, JiraBackend):
        # Offline: nothing Jira owns is checked here (TCW-71 Design 9.1).
        # Rounds and declarations are files in both modes, so they are
        # checked here too.
        from tcw.work.jira.backend import recorded_problems
        return [*jira_store_problems(backend.work_path, backend.jira, backend.project),
                *recorded_problems(backend, reference_resolver(project_root)),
                *round_findings(backend.work_path, backend.project, backend.layout,
                                is_item=backend.is_item_folder),
                *_declaration_findings(backend.layout, backend.project)], None
    if not isinstance(backend, FsWorkBackend):
        return [], None
    layout = backend.layout
    findings = [*work_store_problems(backend.work_path, backend.project,
                                     backend.config),
                *round_findings(backend.work_path, backend.project, layout,
                                is_item=backend.is_item_folder)]
    items, unreadable = read_all(backend.work_path, backend.project, backend.enabled)

    def item_file(slug) -> str:
        return str(layout.item_dir(slug) / WORK_STATE_FILE)

    resolve = reference_resolver(project_root)

    for problem in reference_problems(items, backend.project, resolve):
        findings.append(Finding(problem.level, item_file(problem.slug), problem.message))
    for problem in stage_problems(items, layout):
        findings.append(Finding(problem.level, item_file(problem.slug),
                                f"stage {problem.message}"))
    from tcw.work.backend import folder_disagreement
    for item in items:
        if (warning := folder_disagreement(backend, item)):
            findings.append(Finding("warning", item_file(item.slug), warning))
    reader = None
    for item in items:
        if item.stage is None or table_stage(item.stage).kind == TERMINAL:
            continue
        if (problem := starts_file_problem(layout, item.slug)):
            findings.append(Finding("error", str(layout.starts_file(item.slug)), problem))
        path = layout.capabilities_file(item.slug)
        if not path.exists():
            continue
        if reader is None:
            reader = project_reader(project_root, registry)
        for message in records_problems(layout, item.slug, reader, finished=False):
            findings.append(Finding(problem_level(message), str(path), message))
    note = None
    if unreadable:
        run.skip("a file could not be read", "work")
        note = ("references in these files were not checked, because the files "
                "could not be read: " + ", ".join(path_text(u.path) for u in unreadable))
    return findings, note


def _declaration_findings(layout, project: str, folders=None) -> list[Finding]:
    """Jira mode, offline: an error for each item folder's `capabilities.yaml`
    or `capabilities-start.yaml` that cannot be read or is malformed, worded
    as the records gate words it. Every key-named folder is read, finished or not, since the stage that
    says an item is finished is kept in Jira and a malformed file is wrong
    whatever the stage; a folder not named for a key is
    `jira_store_problems`'s to report. The records the file declares are
    checked only under `--remote`, which then skips a file that does not
    parse, so it is reported once. `folders` narrows the check to those item
    folders' names."""
    from tcw.work.gates import parse_declarations, starts_file_problem
    from tcw.work.jira.backend import folder_key
    from tcw.work.model import Slug

    findings = []
    for name in layout.item_folders():
        if folder_key(name) is None or (folders is not None and name not in folders):
            continue
        slug = Slug(project, name)
        path = layout.capabilities_file(slug)
        declared = parse_declarations(path)
        if isinstance(declared, str):
            findings.append(Finding("error", str(path), f"{path.name}: {declared}"))
        if (problem := starts_file_problem(layout, slug)):
            findings.append(Finding("error", str(layout.starts_file(slug)), problem))
    return findings


def round_findings(work_path: Path, project: str, layout, folders=None,
                   is_item=None) -> list[Finding]:
    """A warning for each verdict stage whose latest round is invalid, naming
    the round file (TCW-73 Design 6.1.7). Older rounds are history and are not
    read. Every item folder the walk finds is read, at any depth (TCW-111),
    narrowed by `is_item`, the backend's naming rule, when given. `folders`
    narrows the check to those item folders' id-paths. A stage
    the backend keeps (`layout.external`) is skipped, as `completion_gate`
    skips it: its folder is ignored, and `jira_store_problems` says so."""
    from tcw.work.layout import INVALID
    from tcw.work.model import STAGES, Slug

    stages = [s.name for s in STAGES if s.verdict and s.name in layout.enabled
              and s.name not in layout.external]
    work_path = Path(work_path)
    if not stages or not work_path.is_dir():
        return []
    findings = []
    for id_path in layout.item_folders():
        if is_item is not None and not is_item(id_path):
            continue
        if folders is not None and id_path not in folders:
            continue
        slug = Slug(project, id_path)
        for name in stages:
            if layout.current_verdict(slug, name) != INVALID:
                continue
            _, latest = layout.latest_round(slug, name)
            findings.append(Finding(
                "warning", str(latest),
                f"the latest {name} round is invalid: its front matter needs "
                f"`verdict: accepted` or `verdict: rejected` and a whole-number "
                f"`judges`, and `tcw work advance` refuses past {name} until it has them"))
    return findings


def _store_overlaps(locator) -> list[Finding]:
    """Any two stores that are the same folder or one inside the other
    (TCW-110 Design 7.4), each an error naming both stores, their projects
    and folders. The rule is `tcw.ownership.shared_stores`, which the write
    check shares (TCW-154); the pairs come in the order the stores were
    collected."""
    from tcw.ownership import shared_stores
    return [Finding("error", _rel(pair.inner_root / SENTINEL, locator.root),
                    pair.sentence())
            for pair in shared_stores(locator, ordered=False)]
