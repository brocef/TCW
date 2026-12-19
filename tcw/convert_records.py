"""`tcw project convert-records` (TCW-183 Design 5): move a project's own terms
and capabilities from one `record-layout` to the other, then write the
setting.

A filesystem-store operation, like `tcw project provision`: it rewrites the
files of the project's own taxonomy and capabilities stores, wherever they
are (UC-4), and nothing in the model calls it. Parents, children and other
projects are never touched; each converts itself.

The order is what makes a stopped run safe to run again (Design 5.4-5.6):

1. Every record of both stores is read first, and the run is refused,
   writing nothing, if any cannot be converted (`_refusals`).
2. Each record is converted on its own: towards front matter, its
   `description.md` is written with the state file's text at the top, then
   the state file is removed; towards state files, the state file is
   written, then `description.md` is cut back to its body. Between the two
   steps the folder is "half converted", which every command reports and the
   next run finishes.
3. The setting is written last, so a run that stops leaves the project
   saying the layout it had.

The state text is moved as written: comments, quoting, key order and the
`tcw-version` line are kept, so converting there and back gives the same
files, apart from a final newline a state file gains so that the closing
`---` stands on its own line.
"""

from __future__ import annotations

import argparse
import os
import sys
from dataclasses import dataclass, field
from pathlib import Path

import yaml

from tcw import front_matter
from tcw.object_folders import (DESCRIPTION, FRONT_MATTER, LAYOUT_KEY, LAYOUT_SINCE,
                                LAYOUTS, STATE_FILE, STATE_FILES, exact_child, layout_of,
                                no_front_matter_message, object_paths, walk)
from tcw.project_files import VERSION_KEY, version_problem
from tcw.removal import remove_file
from tcw.output import path_text
from tcw.store.yaml_source import safe_load

#: The stores this command converts: a work item always has its state file.
NAMESPACES = ("taxonomy", "capabilities")


@dataclass
class Step:
    """One file change: `write` with its text, or `remove`."""

    kind: str
    path: Path
    text: str | None = None


@dataclass
class Record:
    """One record's file changes, in order, and the texts they were worked
    out from (None for a file that was not there)."""

    steps: list[Step]
    read: dict[Path, str | None]


@dataclass
class Conversion:
    """What one run would do: each record's changes, the new text of the
    shared file (None when it does not change), and every reason it cannot
    run."""

    target: str
    records: list[Record] = field(default_factory=list)
    config_path: Path | None = None
    config_read: str | None = None
    config_text: str | None = None
    refusals: list[str] = field(default_factory=list)


def other(layout: str) -> str:
    return FRONT_MATTER if layout == STATE_FILE else STATE_FILE


def _raw(path: Path) -> str | None:
    """A file's text exactly as stored, line endings included, or None when
    there is no such file."""
    return front_matter.read_exact(path) if path.is_file() else None


def _mapping(text: str, path: Path) -> tuple[dict | None, str | None]:
    """A record's YAML `text`, read from `path`, as a state file is, or None
    and why it cannot be converted: it does not parse, is not a mapping, or
    has a version this TCW cannot read. A YAML error names `path`, and when
    `path` is a `description.md` the text is its front matter, so the
    error's lines are moved to the file's (Design 3.3)."""
    from tcw.store.yaml_source import load
    try:
        try:
            data = load(text, path, yaml.SafeLoader)
        except yaml.YAMLError as error:
            raise (front_matter.on_file_lines(error) if path.name == DESCRIPTION
                   else error)
    except yaml.YAMLError as error:
        return None, f"{path_text(path)}: cannot be read: {' '.join(str(error).split())}"
    problem = version_problem(data, state=True)
    if problem is not None:
        return None, f"{path_text(path)}: {problem}"
    return data, None


def _with_newline(text: str) -> str:
    return text if not text or text.endswith("\n") else text + "\n"


def _record(folder: Path, namespace: str, target: str, current: str,
            refusals: list[str]) -> list[Step]:
    """The steps converting the record in `folder` to `target`, none when it
    is already there; a problem is added to `refusals` instead. `current` is
    the layout the shared file names now."""
    state = folder / STATE_FILES[namespace]
    desc = folder / DESCRIPTION
    try:
        state_text, desc_text = _raw(state), _raw(desc)
    except (OSError, UnicodeDecodeError) as error:
        refusals.append(f"{path_text(folder)}: cannot be read: {error}")
        return []
    found = front_matter.parse(desc_text) if desc_text is not None else None
    is_front = desc_text is not None and front_matter.is_record_text(desc_text)
    if state_text is not None and is_front:
        # Half converted (Design 5.5): finished when the two say the same.
        ours, problem = _mapping(state_text, state)
        theirs, other_problem = _mapping(found.yaml_text, desc)
        if problem or other_problem:
            refusals += [p for p in (problem, other_problem) if p]
            return []
        if ours != theirs:
            refusals.append(f"{state} and {desc} hold different fields; this record is "
                            f"half converted and one of them was edited since: keep the "
                            f"right one, delete the other's fields, and run this again")
            return []
        if target == FRONT_MATTER:
            return [Step("remove", state)]
        return [Step("write", desc, ("﻿" if found.bom else "") + found.body)]
    if state_text is not None:
        _, problem = _mapping(state_text, state)
        if problem:
            refusals.append(problem)
            return []
        if target == STATE_FILE:
            return []
        if front_matter.has_document_marker(state_text):
            refusals.append(f"{state}: holds a line that is only '---' or '...', which "
                            f"would end the front matter early; remove it")
            return []
        body = desc_text or ""
        bom = body.startswith(front_matter.BOM)
        if bom:
            body = body[1:]
        text = front_matter.compose(_with_newline(state_text), body, bom=bom)
        return [Step("write", desc, text), Step("remove", state)]
    if not is_front and current != FRONT_MATTER:
        # Under state-file, a `description.md` with no state file beside it,
        # and no record's front matter, is a folder's own description: no
        # record, so nothing to convert (review round 1, F2).
        return []
    if found is None:
        # Under front-matter, a `description.md` with no front matter.
        refusals.append(f"{desc}: {no_front_matter_message(desc_text or '')}; or, if it is "
                        f"no record, move it into an object's resources/")
        return []
    _, problem = _mapping(found.yaml_text, desc)
    if problem:
        refusals.append(problem)
        return []
    if target == FRONT_MATTER:
        return []
    return [Step("write", state, found.yaml_text),
            Step("write", desc, ("﻿" if found.bom else "") + found.body)]


def _misplaced(files: tuple[Path, ...]) -> str | None:
    """Why one of a record's `files` cannot be replaced or removed: it is a
    symbolic link, or is spelled in other letter case, which only some disks
    read as the same file."""
    for path in files:
        if path.is_symlink():
            return (f"{path_text(path)}: is a symbolic link, which converting would replace; put the "
                    f"file itself here")
        spelled = exact_child(path.parent, path.name)
        if isinstance(spelled, str):
            return (f"{path_text(path.parent / spelled)}: is not spelled as TCW reads it; rename it to "
                    f"{path.name}")
    return None


def _not_records(root: Path, namespace: str, refusals: list[str]) -> None:
    """Design 5.3, towards front matter: a `description.md` in the store's
    root or in any folder that is not a record would make that folder an
    object, so it must be moved first."""
    records = set(object_paths(root, namespace, layout=STATE_FILE))
    if (root / DESCRIPTION).is_file():
        refusals.append(f"{path_text(root / DESCRIPTION)}: the store's root would become a record "
                        f"under front-matter; move this file out of the store, or into "
                        f"an object's resources/")
    for path in object_paths(root, namespace, layout=FRONT_MATTER):
        if path not in records:
            refusals.append(f"{path_text(root / path / DESCRIPTION)}: this folder is not a record, "
                            f"and under front-matter this file would make it one; move "
                            f"the file into an object's resources/, or out of the store")


def _config_edits(config: dict, raw: dict, target: str, current_written: object
                  ) -> list:
    """The shared file's edits: the setting, when it changes, and the
    version, towards front matter when it is older than the first TCW that
    reads the setting (Design 5.6)."""
    from tcw.project_files import __version__ as running, _pair
    from tcw.store import config_edit
    edits: list = []
    if current_written != target and not (current_written is None and target == STATE_FILE):
        edits.append(config_edit.SetTop(LAYOUT_KEY, target, after="id"))
    version = raw.get(VERSION_KEY) if isinstance(raw, dict) else None
    if target == FRONT_MATTER:
        try:
            older = not isinstance(version, str) or _pair(version) < _pair(LAYOUT_SINCE)
        except ValueError:
            older = True
        if older and version != running:
            edits.append(config_edit.SetTop(VERSION_KEY, running))
    return edits


def plan(project_root: Path, to: str | None) -> Conversion:
    """What converting `project_root`'s own records to `to` (or to the layout
    its shared file names) would do, read without writing anything."""
    from tcw.store import config_edit
    from tcw.store.fs import SENTINEL, FsCapabilitiesStore, FsTaxonomyStore, load_config
    from tcw.store.project import closed_folder
    config_path = Path(project_root) / SENTINEL
    config = load_config(config_path)
    current = layout_of(config)
    target = to or current
    conversion = Conversion(target, config_path=config_path)
    refusals = conversion.refusals
    for namespace, cls in zip(NAMESPACES, (FsTaxonomyStore, FsCapabilitiesStore)):
        root = Path(cls.open(Path(project_root)).root)
        if (closed := closed_folder(root)) is not None:
            # Not "no records": recording the conversion would leave records
            # nobody saw in the layout the project no longer reads.
            refusals.append(f"{path_text(root)}: cannot be read: {closed}")
            continue
        if not root.is_dir():
            continue
        if target == FRONT_MATTER and current != FRONT_MATTER:
            # Under front-matter every `description.md` already makes its
            # folder a record; this check is for a project about to convert.
            _not_records(root, namespace, refusals)
        found = walk(root, namespace, layout=other(target))
        refusals += [f"{path_text(root / path)}: cannot be read, so the records in it would be "
                     f"left as they are; make it readable first" for path in found.closed]
        for id_path in found.objects:
            folder = root / id_path
            files = (folder / STATE_FILES[namespace], folder / DESCRIPTION)
            # Read before the changes are worked out, so that an edit made in
            # between is noticed as a change too.
            try:
                read = {file: _raw(file) for file in files}
            except (OSError, UnicodeDecodeError) as error:
                refusals.append(f"{path_text(folder)}: cannot be read: {error}")
                continue
            steps = _record(folder, namespace, target, current, refusals)
            if not steps:
                continue
            problem = _misplaced(files)
            if problem is not None:
                refusals.append(problem)
                continue
            conversion.records.append(Record(steps, read))
    text = conversion.config_read = config_edit.read_text(config_path)
    raw = safe_load(text) if text else {}
    edits = _config_edits(config, raw, target, config.get(LAYOUT_KEY))
    if edits:
        if not os.access(config_path, os.W_OK):
            refusals.append(f"{path_text(config_path)}: cannot be written, and {LAYOUT_KEY} must be "
                            f"set in it; make it writable")
        else:
            try:
                conversion.config_text = config_edit.edit_text(config_path, text, edits)
            except config_edit.ConfigEditRefused as error:
                refusals.append(str(error))
    return conversion


def apply(conversion: Conversion, say) -> None:
    """Carry out `conversion`: each record's steps in order, then the shared
    file. `say` is told of each file as it is written or removed. A failure
    stops the run with a `BackendError` naming the file; what is done stays
    done. So does a file that changed since it was read, which is left as it
    is: its new text was worked out from the old."""
    from tcw.errors import BackendError
    from tcw.output import shown
    from tcw.store import fs

    def stopped(path: Path, why: object) -> BackendError:
        return BackendError(
            f"stopped at {shown(path)}: {why}; the records converted so far stay "
            f"converted and {LAYOUT_KEY} is unchanged: run the same command again to finish")

    records = list(conversion.records)
    if conversion.config_text is not None:
        config = conversion.config_path
        records.append(Record([Step("write", config, conversion.config_text)],
                              {config: conversion.config_read}))
    for record in records:
        for path, text in record.read.items():
            try:
                same = _raw(path) == text
            except (OSError, UnicodeDecodeError):
                same = False
            if not same:
                raise stopped(path, "it changed while the records were being converted")
        for step in record.steps:
            try:
                if step.kind == "write":
                    fs._atomic_write_all([(step.path, step.text)])
                else:
                    remove_file(step.path)
            except OSError as error:
                raise stopped(step.path, error.strerror or error) from None
            say("wrote" if step.kind == "write" else "removed", step.path)


def _records(count: int) -> str:
    return "1 record" if count == 1 else f"{count} records"


def run(args: argparse.Namespace) -> int:
    """`tcw project convert-records [--to <layout>] [--dry-run]`."""
    from tcw import exit as codes
    from tcw.output import shown
    from tcw.work.cli import project_root
    root = project_root()
    conversion = plan(root, args.to)
    if conversion.refusals:
        for problem in conversion.refusals:
            print(f"refused: {_shown_in(problem, shown)}", file=sys.stderr)
        print("nothing was converted", file=sys.stderr)
        return codes.ERROR
    count = len(conversion.records)
    if not count and conversion.config_text is None:
        print(f"nothing to convert; records are already {path_text(conversion.target)}",
              file=sys.stderr)
        return codes.OK
    prefix = "would " if args.dry_run else ""

    def say(kind: str, path: Path) -> None:
        print(f"{prefix}{kind} {shown(path)}", file=sys.stderr)

    if args.dry_run:
        for record in conversion.records:
            for step in record.steps:
                say("write" if step.kind == "write" else "remove", step.path)
        if conversion.config_text is not None:
            say("write", conversion.config_path)
        print(f"would convert {_records(count)} to {path_text(conversion.target)}", file=sys.stderr)
        return codes.OK
    # Its writes go around the store's own methods, so the store layer's
    # shared-folder check is made here (TCW-154 Design 5).
    from tcw.ownership import require_clear
    require_clear(root, "taxonomy")
    require_clear(root, "capabilities")
    apply(conversion, say)
    print(f"converted {_records(count)} to {path_text(conversion.target)}", file=sys.stderr)
    return codes.OK


def _shown_in(problem: str, shown) -> str:
    """`problem` with the path it starts with shown as every command shows a
    path."""
    head, sep, rest = problem.partition(": ")
    if sep and os.path.isabs(head):
        return f"{shown(head)}: {rest}"
    return problem


def add_subparser(verbs) -> None:
    """Register `convert-records` under `tcw project`."""
    from tcw.cli_help import command
    p = command(
        verbs, "convert-records",
        help="move this project's terms and capabilities to the other record "
             "layout: fields in a state file beside description.md, or as front "
             "matter at its top; then set record-layout",
        prints="nothing; each file it writes or removes, then a count, on stderr",
        writes="each record's files, and record-layout (and, towards front-matter, "
               "tcw-version) in .tcw/tcw-config.yaml, last",
        examples=["project convert-records --to front-matter",
                  "project convert-records --to state-file --dry-run",
                  "project convert-records"])
    p.add_argument("--to", choices=list(LAYOUTS),
                   help="the layout to convert to (default: the one record-layout "
                        "already names, to finish a run that stopped or a setting "
                        "changed by hand)")
    p.add_argument("--dry-run", action="store_true",
                   help="print what it would write and remove, prefixed 'would'; "
                        "change nothing")
    p.set_defaults(stores_written=("taxonomy", "capabilities"), func=run)
