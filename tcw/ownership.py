"""Only the active project changes anything (TCW-114 Design 1).

A command or web route that changes or deletes an object first passes it to
`check_owned`, the one **ownership check**: it refuses (`Refused`, exit 3,
nothing written) an object whose owner is not the active project, and words
the refusal in one shape, naming where to run the command instead. No writer
compares project IDs itself.

The check is model code: "is this object's owner the active project?"
compares two project IDs every store has. It asks the deployment layer
(`tcw.locate`) for the owner's folder only to word the refusal, after it
has decided to refuse, and every error that search raises is caught, so
locating never changes the outcome (Design 1.3).

`writes` marks the methods of the store and backend interfaces that write,
creators included, for the sweep guard that keeps every caller of one either
on a path through this check or listed as a creator
(`tests/test_ownership_sweep.py`). It does nothing at run time.
"""

from __future__ import annotations

from contextlib import contextmanager
from contextvars import ContextVar
from dataclasses import dataclass
from pathlib import Path
from typing import Callable, Iterator, TypeVar

from tcw.errors import (ProjectGraphError, Refused, TcwError, UnknownProject,
                        Unreachable)
from tcw.ids import FullId
from tcw.output import path_text

F = TypeVar("F", bound=Callable)


def writes(method: F) -> F:
    """Mark an interface method as one that writes."""
    method.__tcw_writes__ = True
    return method


def active_project_id(active_root: Path) -> str:
    """The ID of the project at `active_root`, from the command's one
    registry."""
    from tcw.locate import Locator
    return Locator.of(Path(active_root)).project_id


def check_owned(full_id: FullId, active_root: Path, *, reason: str | None = None,
                hint: str | None = None) -> None:
    """Return when the active project at `active_root` owns `full_id`;
    otherwise raise `Refused` with Design 1.3's message:
    `<full id> belongs to project '<owner>'`, then `reason` (which starts
    with `, and`), then where to go, then `hint` (which starts with `;`).
    Opens no backend and no store of the owner's, and writes nothing."""
    owner = full_id.project
    if owner == active_project_id(active_root):
        return
    message = f"{full_id} belongs to project '{owner}'{reason or ''}"
    message += _where(owner, Path(active_root))
    raise Refused(message + (hint or ""))


def _where(owner: str, active_root: Path) -> str:
    """Where the command can be run instead: the owner's folder when it is
    on this machine, or why it cannot be named. The `except` clauses are in
    this order because `UnknownProject` is a `ProjectGraphError`."""
    from tcw.locate import Locator
    try:
        locator = Locator.of(active_root)
        folder = locator.owner_root(owner, named_by=locator.root)
    except (UnknownProject, Unreachable) as error:
        return not_here(owner, getattr(error, "repository", None))
    except ProjectGraphError as error:
        return f"; project '{owner}' cannot be located: {error}"
    except (TcwError, ValueError, OSError):
        return not_here(owner, None)
    return f"; run the command there: tcw -C {path_text(Path(folder).resolve())} …"


def not_here(owner: str, repository: str | None) -> str:
    """The tail of a refusal naming a project that is not on this machine,
    and the command that fetches it when a repository is known (TCW-115
    plan, choice 22)."""
    return f"; project '{owner}' is not on this machine" + \
        (f" ({repository}); fetch it with tcw project provision {owner}"
         if repository else "")


# -- Stores that share a folder (TCW-154) ---------------------------------------


@dataclass(frozen=True)
class SharedStore:
    """Two stores of one family that are the same folder, or one inside the
    other: the `inner` store lies inside (or is) the `outer` one. Each side
    carries its project's root and its `<store>.path` as the rule read it
    (None when not set), so a message about the pair needs no second read."""

    inner_project: str
    inner_store: str
    inner_folder: Path
    inner_root: Path
    inner_configured: str | None
    outer_project: str
    outer_store: str
    outer_folder: Path
    outer_root: Path
    outer_configured: str | None
    same: bool

    def _sides(self) -> tuple[tuple, tuple]:
        return ((self.inner_project, self.inner_store, self.inner_folder,
                 self.inner_root, self.inner_configured),
                (self.outer_project, self.outer_store, self.outer_folder,
                 self.outer_root, self.outer_configured))

    def sentence(self, first: tuple[str, str] | None = None) -> str:
        """`tcw validate`'s sentence for this pair. `first`, a
        `(project, store)`, puts that side first: naming the outer side
        turns `lies inside` round to `holds`."""
        inner, outer = self._sides()
        how = "is the same folder as" if self.same else "lies inside"
        a, b = inner, outer
        if first is not None and first == (outer[0], outer[1]) \
                and first != (inner[0], inner[1]):
            a, b = outer, inner
            how = "is the same folder as" if self.same else "holds"
        return (f"the {a[1]} store of project '{a[0]}' ({a[2]}) {how} "
                f"the {b[1]} store of project '{b[0]}' ({b[2]}); "
                f"stores never nest or share a folder")

    def fix_advice(self) -> str:
        """Which project's configuration to change: the one side whose
        location points out of its own project, both sides' when that does
        not settle it, or the one project's two keys when both stores are
        its own (TCW-154 Design 2)."""
        inner, outer = self._sides()
        if inner[0] == outer[0]:
            return (f"both stores belong to project '{inner[0]}'; give one of them "
                    f"its own folder with '{inner[1]}.path' or '{outer[1]}.path' in "
                    f"{_config_file(inner[3])}")
        causes = [side for side in (inner, outer) if _is_cause(side)]
        if len(causes) == 1:
            project, store, _, root, value = causes[0]
            key = f"'{store}.path: {value}'" if value is not None \
                else f"'{store}.path' (not set)"
            return (f"the overlap comes from {key} in the configuration of project "
                    f"'{project}' ({_config_file(root)}); give that store its own "
                    f"folder there")
        return (f"give one of them its own folder with '{inner[1]}.path' in the "
                f"configuration of project '{inner[0]}' ({_config_file(inner[3])}) or "
                f"'{outer[1]}.path' in that of project '{outer[0]}' "
                f"({_config_file(outer[3])})")


def _config_file(root: Path) -> Path:
    from tcw.project_files import SENTINEL
    return Path(root).resolve() / SENTINEL


def _is_cause(side: tuple) -> bool:
    """Whether a store's own location makes it meet another project's: a
    folder address, or a folder outside its own project's root."""
    from tcw.ids import has_scheme
    from tcw.store.fs import _in_folder
    _, _, folder, root, value = side
    if value is not None and has_scheme(value):
        return True
    root = Path(root).resolve()
    return not _in_folder(Path(folder), root, Path(Path(folder).anchor))


def shared_stores(locator, *, ordered: bool = True) -> list[SharedStore]:
    """Every pair of stores that are the same folder or one inside the other
    (TCW-110 Design 7.4), as `tcw validate` counts them.

    The stores compared are the active project's three, and the three of
    every project its registry connects and of every project one of their
    store locations names, each project once by ID, so a git worktree and
    its main checkout are one project. A Jira-mode project's work store
    counts like any other, and reading its configuration asks Jira nothing.
    Every lookup goes through `locator`, the command's one `Locator`. A
    project that cannot be reached is left out. `ordered` sorts the pairs
    by project and store; without it they come in the order the stores
    were collected, which is the order `tcw validate` reports them in."""
    from tcw.config import STORE_COMPONENTS
    from tcw.ids import FolderAddress, IdError, has_scheme, parse_address
    from tcw.project_files import SENTINEL
    from tcw.store.fs import _in_folder, declared_url, load_config, store_location
    from tcw.store.project import _is_dir

    registry = locator.registry
    roots: dict[str, Path] = {locator.project_id: locator.root}
    for project in [*registry.ancestors(), *registry.descendants()]:
        roots.setdefault(project.id, Path(project.locator))

    def locate(project_id: str, named_by: Path) -> None:
        if project_id in roots:
            return
        try:
            roots[project_id] = locator.owner_root(project_id, named_by)
        except (Unreachable, ProjectGraphError):
            pass                 # reported where the name is written

    stores: list[tuple[str, str, Path, Path, str | None]] = []
    done: set[str] = set()
    while len(done) < len(roots):
        project_id = next(p for p in roots if p not in done)
        done.add(project_id)
        root = roots[project_id]
        try:
            config = load_config(root / SENTINEL)
        except ValueError:
            continue
        for comp in STORE_COMPONENTS:
            section = config.get(comp) if isinstance(config, dict) else None
            value = section.get("path") if isinstance(section, dict) else None
            if isinstance(value, str) and has_scheme(value):
                try:
                    address = parse_address(value)
                except IdError:
                    address = None
                if isinstance(address, FolderAddress):
                    locate(address.project, root)
            try:
                folder = store_location(root, comp, value if isinstance(value, str)
                                        else None, locator=locator,
                                        url=declared_url(section))
            except (ValueError, Unreachable, ProjectGraphError):
                continue         # reported at its key
            if _is_dir(folder):
                stores.append((project_id, comp, folder.resolve(), Path(root),
                               value if isinstance(value, str) else None))

    pairs = []
    for i, s1 in enumerate(stores):
        for s2 in stores[i + 1:]:
            f1, f2 = s1[2], s2[2]
            if _in_folder(f1, f2, Path(f1.anchor)):
                inner, outer = s1, s2
            elif _in_folder(f2, f1, Path(f2.anchor)):
                inner, outer = s2, s1
            else:
                continue
            same = _in_folder(outer[2], inner[2], Path(outer[2].anchor))
            pairs.append(SharedStore(*inner, *outer, same=same))
    if ordered:
        pairs.sort(key=lambda p: (p.inner_project, p.inner_store,
                                  p.outer_project, p.outer_store))
    return pairs


# The `(resolved project root, store)` pairs the command or web request in
# hand has found clear of a shared folder; None outside `clearance()`.
_CLEARED: ContextVar[set | None] = ContextVar("tcw_cleared_stores", default=None)


@contextmanager
def clearance() -> Iterator[None]:
    """One command or web request: the stores it clears are remembered until
    it ends, so the store layer's check (`require_clear`) does not scan the
    family a second time, and a long-running server reads it afresh for
    each request."""
    token = _CLEARED.set(set())
    try:
        yield
    finally:
        _CLEARED.reset(token)


def refuse_shared_store(active_root: Path, stores: tuple[str, ...]) -> None:
    """Raise `Refused` when one of `stores` (store names: taxonomy,
    capabilities, work) of the project at `active_root` is the same folder as
    another store of its family, lies inside one, or holds one, by
    `tcw validate`'s rule (TCW-154 Design 2). The message puts the active
    project's store first and says whose configuration to change. Each store
    found clear is remembered for the command in hand. Writes nothing."""
    if not stores:
        return
    from tcw.locate import Locator
    locator = Locator.of(Path(active_root))
    here = locator.project_id
    pairs = shared_stores(locator)
    for pair in pairs:
        for side in ((pair.inner_project, pair.inner_store),
                     (pair.outer_project, pair.outer_store)):
            if side[0] == here and side[1] in stores:
                raise Refused(
                    f"{pair.sentence(first=side)}, so nothing was changed: "
                    f"{pair.fix_advice()} ('tcw validate' lists every shared folder)")
    cleared = _CLEARED.get()
    if cleared is not None:
        root = Path(locator.root).resolve()
        cleared.update((root, store) for store in stores)


def require_clear(project_root: Path | None, store: str, *,
                  exempt: str | None = None) -> None:
    """The store layer's check, made where a store is written or deleted from
    (TCW-154 Design 5): refuse, as `refuse_shared_store` does, unless the
    command in hand has already cleared this store. `exempt` names why a
    write is not checked; the one reason accepted is "migrate", which only
    `tcw/migrate/` may give. A store with no project root, or one whose root
    is not a TCW project, is not checked."""
    if exempt is not None:
        if exempt != "migrate":
            raise ValueError(f"require_clear: no exemption {exempt!r}; "
                             f"the only one is 'migrate'")
        return
    if project_root is None:
        return
    from tcw.project_files import SENTINEL
    root = Path(project_root).resolve()
    cleared = _CLEARED.get()
    if cleared is not None and (root, store) in cleared:
        return
    if not (root / SENTINEL).is_file():
        return
    refuse_shared_store(root, (store,))
