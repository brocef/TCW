"""The migration record, `.tcw/tcw-migration.yaml` (TCW-116 Design 7).

Written in phase A of the first run with something to record, and added to
by later runs: every `cap-…` id removed, with its id-path after the run;
every object an override's move put at a new id-path; and every value
removed with no 4.0 home. An entry already there is left as it is. Only
`tcw migrate` reads it, and nothing else keeps the ids it holds, so one this
TCW cannot read is never taken for an empty one, nor written over (TCW-152).
"""

from __future__ import annotations

from pathlib import Path

import yaml

from tcw.migrate.model import Blocker, Write, file_digest
from tcw.project_files import (TCW_FOLDER, is_newer, version_line, version_problem,
                               without_version)
from tcw.store.config_edit import read_text
from tcw.store.yaml_source import UniqueKeyLoader, load

RECORD = f"{TCW_FOLDER}/tcw-migration.yaml"

#: Each section a run adds to, and what it is.
SECTIONS = {"capability-ids": (dict, "a mapping"), "moved": (dict, "a mapping"),
            "removed": (list, "a list")}


class RecordUnusable(ValueError):
    """The record is there and this TCW cannot read it: why, starting with a
    verb, and whether a newer TCW could."""

    def __init__(self, why: str, newer: bool = False):
        super().__init__(why)
        self.newer = newer

    def blocker(self, where: "Path | str" = RECORD) -> Blocker:
        """B21 for the record at `where`."""
        fix = "then run 'tcw migrate' again" if self.newer else \
            ("repair the file, or restore it from version control, then run 'tcw migrate' "
             "again; it holds what earlier runs removed, which nothing else keeps")
        return Blocker("B21", str(where), str(self), fix)


def read_record(root: Path) -> dict:
    """The record of the project at `root`, without its version; `{}` when
    there is none, or an empty file. A section with no value is left out.
    Raises `RecordUnusable`, for a key given twice too, of which a plain
    reader keeps only the last."""
    try:
        text = read_text(Path(root) / RECORD)
        if not (text or "").strip():
            return {}
        data = load(text, RECORD, UniqueKeyLoader)
    except (OSError, UnicodeDecodeError, yaml.YAMLError) as error:
        raise RecordUnusable(f"cannot be read: {error}") from None
    if data is None:                     # only comments
        data = {}
    if not isinstance(data, dict):
        raise RecordUnusable("is not a migration record: it must be a mapping")
    problem = version_problem(data, state=True)
    if problem is not None:
        raise RecordUnusable(problem, is_newer(data))
    for key, (kind, name) in SECTIONS.items():
        if data.get(key) is not None and not isinstance(data[key], kind):
            raise RecordUnusable(f"is not a migration record: {key} must be {name}")
    return {key: value for key, value in without_version(data).items()
            if value is not None or key not in SECTIONS}


def member_record(member) -> tuple[dict, Blocker | None]:
    """The record of `member`, a related project, and None; or `{}` and B21,
    for the caller to report when the run needs the record."""
    try:
        return read_record(member.folder), None
    except RecordUnusable as error:
        return {}, error.blocker(member.folder / RECORD)


def plan_record(root: Path, ids: dict[str, str], moved: dict[str, str] | None = None,
                removed: list[dict] | None = None) -> Write | None:
    """The record's one write, merged with what it already holds, or None
    when it would not change. Raises `RecordUnusable` only when there is
    something to add."""
    if not (ids or moved or removed):
        return None
    path = Path(root) / RECORD
    old = read_record(root)
    merged = {key: value.copy() if isinstance(value, (dict, list)) else value
              for key, value in old.items()}
    conversions = []
    for key, new in (("capability-ids", ids), ("moved", moved or {})):
        if not new:
            continue
        section = merged.setdefault(key, {})
        for k, v in new.items():
            section.setdefault(k, v)
        conversions.append("C10" if key == "capability-ids" else "C14")
    if removed:
        section = merged.setdefault("removed", [])
        section += [entry for entry in removed if entry not in section]
        conversions.append("C6")
    if merged == old:
        return None
    text = version_line() + yaml.safe_dump(merged, sort_keys=False, allow_unicode=True)
    try:
        if read_text(path) == text:
            return None
    except (OSError, UnicodeDecodeError):
        pass
    return Write(RECORD, "A", file_digest(path), text, tuple(conversions))
