"""Object folders: how a folder of files marks and bounds a TCW object
(TCW-111 Design 1 and 2).

An **object** is a taxonomy entry, a capability or a work item. A folder in a
namespace's store is one exactly when it holds that namespace's **state
file** (`STATE_FILES`) as a file. An object's folder holds its fixed files
and folders (`fixed_files`, `fixed_folders`), the folders of its child
objects, and one `resources/` folder for anything else. A folder with no
state file directly in the store root, or in another such folder, is an
**organising folder**: it is not an object, but its name is part of the
id-path of every object below it.

This module is the one place that holds these names, the reserved names, and
the walk that finds a store's objects; every reader and writer of a store
takes them from here. It is the deployment layer of the TCW-99 design ("state
files marking which folders are objects"): a store that is not a folder of
files needs none of it.

It imports nothing from the store or work layers at load time, so both can
use it; the work stage names are read inside the one function that needs
them.
"""

from __future__ import annotations

import errno
import os
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Callable, Iterable, Iterator

import yaml

from tcw.errors import Refused
from tcw.findings import Finding
from tcw.ids import FullId
from tcw.output import shown
from tcw.removal import remove_empty_folder
from tcw.project_files import (VERSION_KEY, is_newer, version_line, version_problem,
                               without_version)
from tcw.output import path_text
from tcw.store.project import _is_dir, _is_file
from tcw.store.yaml_source import safe_load

#: Each namespace's state file (Design 1.1).
STATE_FILES = {"taxonomy": "tcw-taxonomy.yaml",
               "capabilities": "tcw-capability.yaml",
               "work": "tcw-work-item.yaml"}
#: The TCW 3.x files they replace, recognised only to report them (row f) and
#: to refuse a removal that would delete one unseen (Design 2.5).
LEGACY_STATE_FILES = {"taxonomy": "meta.yaml", "capabilities": "meta.yaml",
                      "work": "item.yaml"}
RESOURCES = "resources"
DESCRIPTION = "description.md"
#: The one file the store root or an organising folder may hold directly with
#: no finding: the description of its folder of objects, which 3.x accepted.
#: By this spelling only (row d).
FOLDER_README = "README.md"
#: A work item's comments folder.
COMMENTS = "comments"

#: How a project keeps a term's or capability's fields (TCW-183 Design 1.1):
#: in the state file beside `description.md`, or as YAML front matter at the
#: top of `description.md`. A work item always has its state file.
STATE_FILE, FRONT_MATTER = "state-file", "front-matter"
LAYOUTS = (STATE_FILE, FRONT_MATTER)
DEFAULT_LAYOUT = STATE_FILE
#: The top-level key of `.tcw/tcw-config.yaml` that chooses it.
LAYOUT_KEY = "record-layout"
#: The first TCW that reads the key (Design 6). A project under `front-matter`
#: whose shared file records an older version could be misread by an older
#: TCW, which `tcw validate` reports (Design 6.2).
LAYOUT_SINCE = "4.3.0"


def layout_of(config: dict) -> str:
    """The layout a project's own `.tcw/tcw-config.yaml`, read as `config`,
    chooses: `state-file` when the key is absent. Any other value is a
    `ValueError` naming the key and both values (Design 1.1)."""
    value = config.get(LAYOUT_KEY, DEFAULT_LAYOUT) if isinstance(config, dict) \
        else DEFAULT_LAYOUT
    if value in LAYOUTS:
        return value
    return _bad_layout(value)


def _bad_layout(value) -> str:
    raise ValueError(f"{LAYOUT_KEY} must be '{STATE_FILE}' or '{FRONT_MATTER}', "
                     f"not {value!r}")


def fixed_files(namespace: str) -> frozenset[str]:
    """The files an object's folder holds besides its children and
    `resources/` (Design 2.1)."""
    if namespace == "work":
        from tcw.work.layout import CAPABILITIES_FILE, STARTS_FILE
        return frozenset({STATE_FILES["work"], CAPABILITIES_FILE, STARTS_FILE})
    return frozenset({STATE_FILES[namespace], DESCRIPTION})


def fixed_folders(namespace: str) -> frozenset[str]:
    """The folders an object's folder holds besides its children and
    `resources/`: for a work item, `comments/` and one folder per stage."""
    if namespace != "work":
        return frozenset()
    from tcw.work.model import STAGES
    return frozenset({COMMENTS, *(s.name for s in STAGES)})


def reserved_names(namespace: str) -> frozenset[str]:
    """The names no object or organising folder may take, in lower case;
    compared ignoring letter case (Design 2.4)."""
    return frozenset({RESOURCES, *fixed_folders(namespace)})


def is_reserved(name: str, namespace: str) -> bool:
    return name.casefold() in reserved_names(namespace)


def _skipped_in_object(name: str, namespace: str) -> bool:
    """A folder inside an object's folder that the walk does not enter: a
    fixed folder or `resources/`, each by its exact spelling."""
    return name == RESOURCES or name in fixed_folders(namespace)


# ---------------------------------------------------------------------------
# Exact spelling (TCW-110 Design 1.1)


def exact_child(parent: Path, name: str) -> "bool | str":
    """Whether `parent` holds an entry spelled exactly `name`: True when it
    does, the entry's own spelling when one differs from `name` only in
    letter case, and False when there is none. A disk that ignores case
    finds `Cli` for `cli`; reading the listing keeps an id-path
    case-sensitive there (TCW-110 Design 1.1)."""
    try:
        names = os.listdir(parent)
    except OSError:
        return False
    if name in names:
        return True
    folded = name.casefold()
    return next((entry for entry in names if entry.casefold() == folded), False)


def exact_path(root: Path, id_path: str) -> "bool | str":
    """`exact_child` for each part of `id_path` below `root`: True when every
    folder is spelled as given, the spelling on disk when some differ only in
    case, False when one is missing."""
    spelled, folder = [], Path(root)
    for part in id_path.split("/"):
        found = exact_child(folder, part)
        if found is False:
            return False
        name = part if found is True else found
        spelled.append(name)
        folder = folder / name
    on_disk = "/".join(spelled)
    return True if on_disk == id_path else on_disk


def spelled_part(folder: Path, part: str, given: str) -> bool:
    """Whether `folder` holds a folder spelled exactly `part`, for one part of
    an id-path a command is about to make folders along (`given`, named in
    the messages). Refuses (exit 3) when an entry's name differs from `part`
    only in letter case, whether that entry is a folder or a file, and when
    an entry of exactly that name is a file. The listing decides, not the
    disk's own lookup, so a disk that ignores letter case and one that
    respects it give the same answer (TCW-110 Design 1.1, TCW-180); a move's
    destination (`tcw/move.py`) and a new object's path (TCW-182) share it,
    so their words cannot drift apart."""
    found = exact_child(folder, part)
    if isinstance(found, str):
        # TCW-110 Design 1.1: an id-path is spelled exactly. A part that
        # matches an entry only when case is ignored would print one
        # identifier and land in the other folder on a disk that ignores
        # case, or make a second folder beside it on one that does not.
        there = folder / found
        if there.is_dir():
            raise Refused(f"{part!r} in {given} is spelled {found} here "
                          f"({shown(there)}); letter case counts in an "
                          f"id-path, so give it as {found}")
        # A file: giving its spelling would fail too, so say what is there.
        raise Refused(f"{part!r} in {given} differs only in letter case from "
                      f"the file {found} here ({shown(there)}); a folder "
                      f"cannot be made beside an entry whose name differs "
                      f"from it only in letter case")
    if found is True and not (folder / part).is_dir():
        # A file of exactly that name: no folder can be made there, and
        # finding out at the folder move would come after references were
        # rewritten (found by TCW-180's adversarial review).
        raise Refused(f"{part!r} in {given} is a file here "
                      f"({shown(folder / part)}); a folder cannot be made "
                      f"where a file is")
    return found is True


# ---------------------------------------------------------------------------
# The walk (Design 2.5)

#: How the walk classes a folder that is not an object.
CLOSED = "closed"              # `removal_blockers`: a folder that cannot be read
ORGANISING = "organising"      # directly in the root or another organising folder
MISPLACED = "misplaced"        # no state file, inside an object's folder (row b)
RESERVED = "reserved"          # a reserved name outside its own place (row c)
LEGACY = "legacy"              # a 3.x state file and no state file (row f)
UNMADE = "unmade"              # work: named as an item, no state file (row h)
INSIDE = "inside"              # below a folder already reported, or an unmade one's own
#: How it classes a file.
LOOSE = "loose"                # directly in the root or an organising folder (row d)
ROOT_STATE = "root-state"      # a state file directly in the root (row g)
EXTRA = "extra"                # in an object's folder, not one of its fixed files (row a)


@dataclass(frozen=True)
class Walk:
    """What one walk of a store found. Every path is relative to the store
    root, its parts joined with `/`.

    - `objects`: the id-paths of the object folders, in name order;
    - `folders`: `(path, class, detail)` for every other folder visited: the
      3.x file's name for `LEGACY`, the object's id-path for `MISPLACED`;
    - `files`: `(path, class, owner)` for the files that are no object's own,
      `owner` the object's id-path for `EXTRA`;
    - `resources`: each object's `resources/` folder, which is not entered;
    - `closed`: the folders this user may not list or enter, where an object
      may be. Each is placed among the others as one with nothing in it, so a
      caller that must not miss an object asks here too (TCW-256);
    - `fixed`: each object's fixed folders and its `resources/`, which are
      not entered: they hold no object, and can hold a link to one
      (`unread_folders`).
    """

    objects: tuple[str, ...]
    folders: tuple[tuple[str, str, str], ...]
    files: tuple[tuple[str, str, str], ...]
    resources: tuple[str, ...]
    closed: tuple[str, ...] = ()
    fixed: tuple[str, ...] = ()


def _entries(folder: Path) -> list[os.DirEntry]:
    try:
        with os.scandir(folder) as found:
            return sorted((e for e in found if not e.name.startswith(".")),
                          key=lambda e: e.name)
    except OSError:
        return []


def _closed(folder: Path) -> bool:
    """Whether this user may not list the folder, or not enter it."""
    return not os.access(folder, os.R_OK | os.X_OK)


def _holds_file(folder: Path, name: str) -> bool:
    return _is_file(folder / name)


def _description_text(folder: Path) -> str | None:
    """The text of `folder`'s `description.md`, or None when it is not a
    file or cannot be read as UTF-8."""
    try:
        return (folder / DESCRIPTION).read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError):
        return None


def _front_matter_record(folder: Path) -> bool:
    """Whether `folder`'s `description.md` is a front-matter record: front
    matter that is a mapping holding `tcw-version` (Design 3.2)."""
    from tcw.front_matter import is_record_text
    text = _description_text(folder)
    return text is not None and is_record_text(text)


def marker(namespace: str, layout: str = DEFAULT_LAYOUT) -> str:
    """The file whose presence makes a folder an object under `layout`
    (Design 3.1): the state file, or `description.md` for a term or
    capability under `front-matter`. A work item's is always its state file."""
    if layout == FRONT_MATTER and namespace != "work":
        return DESCRIPTION
    return STATE_FILES[namespace]


def _marked(folder: Path, namespace: str, layout: str) -> bool:
    """Whether `folder` is an object folder under `layout`: the one test the
    walk and `is_object` share, so they always agree (Design 3.1). A folder
    holding the other layout's record is an object too, so that it is
    reported as one that cannot be read rather than taken for an organising
    folder (Design 3.2)."""
    if _holds_file(folder, STATE_FILES[namespace]):
        return True
    if namespace == "work" or not _holds_file(folder, DESCRIPTION):
        return False
    return layout == FRONT_MATTER or _front_matter_record(folder)


def walk(root: Path, namespace: str, *,
         item_named: Callable[[str], bool] | None = None,
         layout: str = DEFAULT_LAYOUT) -> Walk:
    """Every object folder in the store at `root`, and how every other folder
    and file it met is placed. The only code in TCW that lists a store's
    folders to find objects (Design 2.5).

    From the root, in name order, skipping hidden names and never entering a
    folder reached through a symbolic link: a folder holding the state file
    is an object, and inside it its fixed folders and `resources/` are not
    entered; every other folder is, so a misplaced folder hides nothing.
    `item_named`, a work backend's rule for an item folder's name, marks a
    folder named as an item but holding no state file (row h); it changes no
    object. `layout` is the store's `record-layout`, which decides what marks
    an object (TCW-183 Design 3.1).
    """
    state, legacy = STATE_FILES[namespace], LEGACY_STATE_FILES[namespace]
    # What the root may not hold: its state file, or the file marking an
    # object under this layout (Design 3.1, last sentence).
    root_markers = {state, marker(namespace, layout)}
    fixed_f = fixed_files(namespace)
    objects: list[str] = []
    folders: list[tuple[str, str, str]] = []
    files: list[tuple[str, str, str]] = []
    resources: list[str] = []
    closed: list[str] = []
    fixed: list[str] = []
    root = Path(root)

    def visit(folder: Path, rel: str, context: str, owner: str) -> None:
        if _closed(folder):
            return      # a folder may list its names and let none be read
        # `context` is how the folder itself was classed: the root, an
        # organising folder, an object, an unmade or 3.x folder, or a folder
        # already reported (or inside one).
        for entry in _entries(folder):
            path = f"{rel}/{entry.name}" if rel else entry.name
            if entry.is_symlink():
                # A link the system cannot follow raises here, not
                # FileNotFoundError: on Windows a target written with `/`
                # (`[WinError 123]`), on every system a loop (`ELOOP`). It is
                # neither a folder nor a file, and is passed over as a
                # dangling link is.
                try:
                    if entry.is_dir() or not entry.is_file():
                        continue
                except OSError:
                    continue
            if not entry.is_dir():
                if not entry.is_file():
                    continue
                if context in ("root", ORGANISING):
                    kind = ROOT_STATE if (context == "root"
                                          and entry.name in root_markers) else LOOSE
                    files.append((path, kind, ""))
                elif context == "object" and entry.name not in fixed_f:
                    files.append((path, EXTRA, owner))
                continue
            child = folder / entry.name
            if context == "object" and _skipped_in_object(entry.name, namespace):
                if entry.name == RESOURCES:
                    resources.append(path)
                fixed.append(path)
                continue
            if _closed(child):
                closed.append(path)
            if _marked(child, namespace, layout):
                objects.append(path)
                if is_reserved(entry.name, namespace):
                    folders.append((path, RESERVED, ""))
                visit(child, path, "object", path)
                continue
            if _holds_file(child, legacy):
                folders.append((path, LEGACY, legacy))
                visit(child, path, LEGACY, "")
                continue
            if item_named is not None and item_named(entry.name):
                folders.append((path, UNMADE, ""))
                visit(child, path, UNMADE, "")
                continue
            if context in (INSIDE, LEGACY, UNMADE):
                # A 3.x or unmade folder is not an object, so the walk enters
                # all its folders, as `is_object` reads it; they are its own,
                # or below a folder already reported, and are not reported.
                visit(child, path, INSIDE, "")
                continue
            if is_reserved(entry.name, namespace):
                folders.append((path, RESERVED, ""))
                visit(child, path, INSIDE, "")
                continue
            if context == "object":
                folders.append((path, MISPLACED, owner))
                visit(child, path, INSIDE, "")
                continue
            folders.append((path, ORGANISING, ""))
            visit(child, path, ORGANISING, "")

    if _is_dir(root):
        visit(root, "", "root", "")
    return Walk(tuple(objects), tuple(folders), tuple(files), tuple(resources), tuple(closed),
                tuple(fixed))


def unread_folders(root: Path, found: Walk) -> list[str]:
    """Every folder in the store at `root` that this user may not read, the
    topmost of each: `found.closed`, and those in an object's fixed folders
    and `resources/`, at any depth. Hidden folders are left out, as they are
    from the walk."""
    out = list(found.closed)

    def visit(folder: Path, path: str) -> None:
        if _closed(folder):
            out.append(path)
            return
        for entry in _entries(folder):
            if entry.is_dir(follow_symlinks=False):
                visit(folder / entry.name, f"{path}/{entry.name}")

    for path in found.fixed:
        visit(Path(root) / path, path)
    return sorted(out)


def object_paths(root: Path, namespace: str, *, layout: str = DEFAULT_LAYOUT
                 ) -> list[str]:
    """The id-paths of every object in the store at `root`, in name order."""
    return list(walk(root, namespace, layout=layout).objects)


def id_path_refused(id_path: str) -> bool:
    """Whether `id_path` is refused before the disk is read: empty, starting
    or ending with `/`, or with an empty, `.`, `..` or hidden part."""
    if not isinstance(id_path, str) or not id_path:
        return True
    return any(part in ("", ".", "..") or part.startswith(".") or "\\" in part
               or "\x00" in part for part in id_path.split("/"))


def is_object(root: Path, namespace: str, id_path: str, *,
              layout: str = DEFAULT_LAYOUT) -> bool:
    """Whether `id_path` is an object of the store at `root`, by the walk's
    rule but without listing the store (Design 2.5, last paragraph): each
    part spelled exactly as given; no folder on the way down a symbolic link,
    or a fixed folder or `resources/` of an object above it; and the last
    folder marked as an object under `layout`. So it agrees with `walk`."""
    if id_path_refused(id_path):
        return False
    folder = Path(root)
    above_is_object = False                 # the store root is never an object
    for part in id_path.split("/"):
        if above_is_object and _skipped_in_object(part, namespace):
            return False
        if exact_child(folder, part) is not True:
            return False
        folder = folder / part
        if folder.is_symlink() or not folder.is_dir():
            return False
        above_is_object = _marked(folder, namespace, layout)
    return above_is_object


def objects_below(root: Path, namespace: str, id_path: str, *,
                  layout: str = DEFAULT_LAYOUT) -> list[str]:
    """The id-paths of the objects nested anywhere below `id_path`, from one
    walk: what a rename of a work item refuses on (Design 5, row 7)."""
    prefix = id_path + "/"
    return [p for p in walk(root, namespace, layout=layout).objects
            if p.startswith(prefix)]


def folder_parent(root: Path, namespace: str, id_path: str, *,
                  layout: str = DEFAULT_LAYOUT) -> str | None:
    """The id-path of the object whose folder directly holds `id_path`'s
    folder, or None: when it sits in the store root, or in any folder that
    holds no state file (Design 3.2)."""
    above = id_path.rpartition("/")[0]
    return above if above and is_object(root, namespace, above, layout=layout) else None


def removal_blockers(folder: Path, store_root: Path, *, layout: str = DEFAULT_LAYOUT
                     ) -> list[tuple[str, str]]:
    """What a removal of `folder` must refuse on (Design 2.5): every file
    below it, not in `folder` itself, named as any namespace's state file or
    a 3.x one, wherever it is, hidden folders, fixed folders and
    `resources/` included. Each as `(its folder relative to the store root,
    "state" or the 3.x file's name)`, sorted. A folder this user may not read
    is one too, as `CLOSED`: what it holds is not known, and the removal would
    stop there half done (TCW-256). This lists nothing: it searches
    everything the removal would delete.

    A `description.md` that is a front-matter record counts as a state file,
    whatever the project's layout (TCW-183 Design 3.4): refusing on a stray
    one is safe, deleting a record kept that way is not. Under
    `front-matter` every `description.md` outside a `resources/` folder
    counts, since each makes its folder a record, even one whose front
    matter is missing or broken (review round 1, F1)."""
    names = {*STATE_FILES.values()}
    legacy = {*LEGACY_STATE_FILES.values()}
    found: set[tuple[str, str]] = set()
    for path in folder.rglob("*"):
        if _is_dir(path) and not path.is_symlink() and _closed(path) \
                and not _closed(path.parent):
            found.add((path.relative_to(store_root).as_posix(), CLOSED))
            continue
        if path.parent == folder or path.name not in names | legacy | {DESCRIPTION}:
            continue
        if not _is_file(path):
            continue
        if path.name == DESCRIPTION:
            inside = path.parent.relative_to(folder).parts
            if RESOURCES in inside:
                if not _front_matter_record(path.parent):
                    continue
            elif layout != FRONT_MATTER and not _front_matter_record(path.parent):
                continue
        where = path.parent.relative_to(store_root).as_posix()
        found.add((where, path.name if path.name in legacy else "state"))
    return sorted(found)


# ---------------------------------------------------------------------------
# What `tcw validate` reports about a store's shape (Design 2.6, rows a-h)


def shape_problems(found: Walk, root: Path, namespace: str, project: str, *,
                   where: Callable[[Path], str] = str,
                   skip: Iterable[Path] = (),
                   unmade_message: str | None = None,
                   layout: str = DEFAULT_LAYOUT) -> list[Finding]:
    """Rows a to h of Design 2.6 for one walk, and each folder that cannot be
    read (TCW-256), each folder reported once: a
    3.x folder (f) before an unmade one (h), before a misplaced (b) or
    reserved (c) one. `skip` holds files another check already reports, which
    row d leaves out. `unmade_message` is row h's message, at the folder's
    state file; a backend that names no rule for items gives none. The
    messages name the file that marks an object under `layout`."""
    state = STATE_FILES[namespace]
    marks = marker(namespace, layout)
    skipped = {Path(p) for p in skip}
    root = Path(root)
    problems: list[Finding] = []

    def full(id_path: str) -> FullId:
        return FullId(project, namespace, id_path)

    for path, kind, owner in found.files:
        at = root / path
        if kind == EXTRA:
            problems.append(Finding("error", where(at),
                                    f"is not one of {full(owner)}'s files; move it "
                                    f"into {RESOURCES}/"))
        elif kind == ROOT_STATE:
            problems.append(Finding("error", where(at),
                                    "the store's root is not an object; move this "
                                    "file into an object's folder"))
        elif at not in skipped and path.rpartition("/")[2] != FOLDER_README:
            problems.append(Finding("warning", where(at), "is not part of any object"))
    below = [*found.objects, *found.closed,
             *(path for path, kind, _ in found.folders if kind in (LEGACY, UNMADE))]
    for path in unread_folders(root, found):
        problems.append(Finding("error", where(root / path),
                                "cannot be read, so what it holds is not checked"))
    for path, kind, detail in found.folders:
        if path in found.closed:
            continue                         # what it is cannot be known
        at = root / path
        name = path.rpartition("/")[2]
        if kind == LEGACY:
            problems.append(Finding("error", where(at),
                                    f"holds a TCW 3.x {detail}; run 'tcw migrate' in "
                                    f"this project"))
        elif kind == UNMADE:
            if unmade_message is not None:
                problems.append(Finding("error", where(at / state), unmade_message))
        elif kind == MISPLACED:
            problems.append(Finding("error", where(at),
                                    f"is not a child object of {full(detail)}: it has "
                                    f"no {marks}; give it one, or move it into "
                                    f"{RESOURCES}/"))
        elif kind == RESERVED:
            message = f"'{name}' is reserved in the {namespace} store"
            if namespace == "work":
                # A 2.x work store is the one layout that holds stage folders,
                # and `tcw migrate` does not convert 2.x: point to its guide.
                from tcw.store.base import MIGRATION_GUIDE
                message += f"; see {MIGRATION_GUIDE} for the work store layout"
            problems.append(Finding("error", where(at), message))
        elif kind == ORGANISING:
            prefix = path + "/"
            if not any(p.startswith(prefix) for p in below):
                problems.append(Finding("warning", where(at), "holds no TCW object"))
    return problems


def length_problems(id_paths: Iterable[str], root: Path, namespace: str, project: str,
                    *, where: Callable[[Path], str] = str,
                    layout: str = DEFAULT_LAYOUT) -> list[Finding]:
    """Row n of Design 2.6: each object of `id_paths` whose full identifier is
    longer than `ID_LIMIT`, as an error at its state file. The limit is kept by
    what makes objects; one placed by hand beyond it is still listed and read,
    and reported here (TCW-111 Design 4.2)."""
    from tcw.ids import length_problem
    state = marker(namespace, layout)
    found = []
    for id_path in id_paths:
        problem = length_problem(FullId(project, namespace, id_path))
        if problem:
            found.append(Finding("error", where(Path(root) / id_path / state), problem))
    return found


def under_resources(found: Walk, root: Path, path: Path) -> bool:
    """Whether `path` lies in one of the walk's `resources/` folders."""
    for folder in found.resources:
        try:
            Path(path).relative_to(Path(root) / folder)
        except ValueError:
            continue
        return True
    return False


# ---------------------------------------------------------------------------
# Reading and writing a state file (Design 1.2-1.5)

_VERSION_LINE = re.compile(rf"^(['\"]?){re.escape(VERSION_KEY)}\1\s*:")


def read_state(path: Path, load: Callable[[Path], object] | None = None
               ) -> tuple[dict | None, str | None]:
    """A state file's mapping without `tcw-version` and None, or None and
    `version_problem`'s message (TCW-106 Design 3.4). An absent file reads
    as `({}, None)`. `load` reads the file (`yaml.safe_load` of its text by
    default); what it raises is the caller's."""
    path = Path(path)
    if not path.is_file():
        return {}, None
    if load is not None:
        return _versioned(load(path))
    return parse_state_text(path.read_text(encoding="utf-8"), path)


def parse_state_text(text: str, file: Path) -> tuple[dict | None, str | None]:
    """`read_state` of a state file whose text is `text`, read from no disk
    (TCW-116 B3; plan Decided 8). What `yaml.safe_load` raises is the
    caller's, as for `read_state`."""
    return _versioned(safe_load(text))


CONVERT_HINT = "run 'tcw project convert-records'"


def other_layout_message(layout: str) -> str:
    """Design 3.2's message for a record kept in the layout other than
    `layout`, the project's, without the file it is about."""
    other = FRONT_MATTER if layout == STATE_FILE else STATE_FILE
    return (f"this record is in the {other} layout, but the project's {LAYOUT_KEY} "
            f"is {layout}; {CONVERT_HINT}")


HALF_CONVERTED = f"this record is half converted between layouts; {CONVERT_HINT}"


def no_front_matter_message(text: str) -> str:
    """Design 3.3's message for a `description.md` whose `text` has no front
    matter, or has front matter that is never closed."""
    from tcw.front_matter import opens
    if opens(text):
        return ("its front matter is not closed: add a line that is exactly '---' after "
                "the last field")
    return (f"has no front matter: its first line must be '---', followed by "
            f"'{version_line().strip()}'")


def read_record(folder: Path, namespace: str, *, layout: str = DEFAULT_LAYOUT,
                load: Callable[[Path], object] | None = None,
                load_text: Callable[[str, Path], object] | None = None
                ) -> tuple[dict | None, str | None, Path]:
    """`read_state` for the record in `folder`, kept as `layout` says
    (TCW-183 Design 2.4, 3.2, 3.3): its mapping without `tcw-version` and
    None, or None and the problem's message. The third value is the file
    the message is about: the state file or `description.md`, or the folder
    itself when it is half converted.

    A folder holding a state file and a front-matter `description.md` is
    half converted under either layout; a record kept only in the other
    layout is reported as that; under `front-matter`, a `description.md`
    with no front matter is a missing version. A record that is not there
    reads as `({}, None, <marker file>)`. `load` reads a state file, as for
    `read_state`, and `load_text` parses front matter's YAML text, given the
    file it came from (`yaml.safe_load` of the text, naming the file, by
    default); what either raises, as for a state file that does not parse, is
    the caller's, a front-matter error with its lines counted from the
    file's first."""
    folder = Path(folder)
    state = folder / STATE_FILES[namespace]

    def from_state() -> tuple[dict | None, str | None, Path]:
        found, problem = read_state(state, load)
        return found, problem, state

    if namespace == "work":
        return from_state()
    has_state = state.is_file()
    if has_state and _front_matter_record(folder):
        return None, HALF_CONVERTED, folder
    desc = folder / DESCRIPTION
    if layout != FRONT_MATTER:
        if has_state or not _front_matter_record(folder):
            return from_state()
        return None, other_layout_message(layout), desc
    if has_state:
        return None, other_layout_message(layout), state
    if not desc.is_file():
        return {}, None, desc
    from tcw.front_matter import parse
    text = desc.read_text(encoding="utf-8")
    found = parse(text)
    if found is None:
        return None, no_front_matter_message(text), desc
    from tcw.front_matter import on_file_lines
    from tcw.store.yaml_source import load as load_named
    try:
        data = (load_text or (lambda text, path: load_named(text, path, yaml.SafeLoader)))(
            found.yaml_text, desc)
    except yaml.YAMLError as error:
        # Lines counted from the file's first, the opening `---` (Design 3.3).
        raise on_file_lines(error) from None
    problem_free, problem = _versioned(data)
    return problem_free, problem, desc


def _versioned(data) -> tuple[dict | None, str | None]:
    problem = version_problem(data, state=True)
    if problem is not None:
        return None, problem
    return without_version(data), None


def version_line_in(text: str) -> str | None:
    """The `tcw-version` line of the YAML `text`, exactly as written and
    wherever it stands, or None. A line that does not give the version by
    itself, its value on the next line or a comma after it, as in JSON, is
    none: kept alone, it would leave a file that cannot be read (TCW-153)."""
    for line in text.splitlines():
        if _VERSION_LINE.match(line):
            try:
                alone = safe_load(line)
            except yaml.YAMLError:
                return None
            whole = version_problem(alone, state=True) is None or is_newer(alone)
            return line + "\n" if whole else None
    return None


def existing_version_line(path: Path) -> str | None:
    """The `tcw-version` line of the file at `path`, exactly as written and
    wherever it stands, or None."""
    try:
        text = Path(path).read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError):
        return None
    return version_line_in(text)


def fields_text(existing: str | None, mapping: dict) -> str:
    """The YAML a writer writes for `mapping`: the `tcw-version` line of
    `existing`, the YAML it replaces, exactly as written, or
    `version_line()` when there is none (Design 1.4), then `mapping`
    without `tcw-version`. For a front-matter record `existing` is its
    front matter's text alone, never its body (TCW-183 Design 2.3)."""
    first = (version_line_in(existing) if existing is not None else None) \
        or version_line()
    body = without_version(mapping)
    return first + (yaml.safe_dump(body, sort_keys=False, allow_unicode=True)
                    if body else "")


def state_text(path: Path, mapping: dict) -> str:
    """What a writer writes to the state file at `path`: `fields_text` over
    the file's present text."""
    return fields_text(existing_version_line(path), mapping)


def id_problem(mapping: dict, id_path: str) -> str | None:
    """Row k (Design 1.3): an `id` in a state file must be its folder's name
    exactly; the folder's name is what every command reads the object by."""
    if not isinstance(mapping, dict) or "id" not in mapping:
        return None
    name = id_path.rpartition("/")[2]
    if mapping["id"] == name:
        return None
    return (f"id {mapping['id']!r} is not its folder's name, {name!r}; an object's "
            f"ID is its folder's name, so remove id or set it to {name!r}")


# ---------------------------------------------------------------------------
# Where the folder and `parent` disagree (Design 3.2)


def disagreement(child: FullId, folder_parent: FullId | None,
                 parent: FullId | str | None) -> str | None:
    """Design 3.2's warning when `child` sits in the folder of
    `folder_parent` but its `parent` names another object or none; None when
    it has no folder parent or the two agree."""
    if folder_parent is None:
        return None
    if parent is not None and str(parent) == str(folder_parent):
        return None
    named = str(parent) if parent is not None else "not set"
    # A work item's parent is set by its backend's own command.
    how = (f"set it to {folder_parent}" if child.namespace == "work" else
           f"set it with `tcw {child.namespace} set {child.id_path} --parent "
           f"{folder_parent.id_path}`")
    return (f"{child} sits in the folder of {folder_parent}, but its parent is "
            f"{named}; parent: decides ({how}, or move the folder)")


# ---------------------------------------------------------------------------
# Moving an object's folder (TCW-114 Design 5.3, 5.8 step 2.4)


def move_object_folder(store_root: Path, old_path: str, new_path: str) -> list[str]:
    """Move the object folder at `old_path` to `new_path`, both relative to
    `store_root`: each missing folder above `new_path` is made, in order,
    then one `os.rename` carries the folder and everything in it. Returns
    the folders made. When any of it fails, each folder this call made that
    is still empty is removed, deepest first, before the error is raised;
    a source that is no longer there is `NotFound`."""
    from tcw.errors import NotFound
    root = Path(store_root)
    created: list[str] = []
    try:
        parts = new_path.split("/")[:-1]
        for depth in range(1, len(parts) + 1):
            rel = "/".join(parts[:depth])
            if not (root / rel).is_dir():
                os.mkdir(root / rel)
                created.append(rel)
        try:
            os.rename(root / old_path, root / new_path)
        except FileNotFoundError:
            if not (root / old_path).exists():
                raise NotFound(f"{path_text(root / old_path)} is no longer there") from None
            raise
    except BaseException:
        for rel in reversed(created):
            try:
                os.rmdir(root / rel)
            except OSError:
                pass
        raise
    return created


def remove_emptied(store_root: Path, old_path: str) -> Iterator[str]:
    """Remove each folder above `old_path` that a move left completely
    empty, from the deepest up to the store root or the first that still
    holds anything, hidden files included (Design 5.3). Gives each one as
    soon as it is gone, so that a caller names it even when the next cannot
    be removed and raises; a caller has to go through them all."""
    root = Path(store_root)
    parts = old_path.split("/")[:-1]
    for depth in range(len(parts), 0, -1):
        rel = "/".join(parts[:depth])
        # `rmdir` removes only an empty folder, so nothing is listed; a
        # read-only one too, on Windows as elsewhere (TCW-236).
        try:
            remove_empty_folder(root / rel)
        except OSError as error:
            if error.errno in (errno.ENOTEMPTY, errno.EEXIST):
                break
            raise
        yield rel
