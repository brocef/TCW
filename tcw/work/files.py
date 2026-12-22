"""An item's files: its documents, rounds, handoffs and declaration file.

What `tcw work show --json` and `tcw work path --list` print and the web app
shows, worked out once, from the work folder alone, so it answers while the
backend cannot. Only the paths the layout names are files here, and only for
enabled stages whose record is kept in the item folder. Everything else in the
folder is the backend's storage or not part of the model.
"""

from __future__ import annotations

import dataclasses
from pathlib import Path
from typing import Any

from tcw.work.layout import HANDOFF_NAME, Layout, round_verdict
from tcw.work.model import DOCUMENT, NO_ARTIFACT, ROUNDS, STAGES, Slug


def file_stages(layout: Layout) -> list:
    """The stage rows whose files live in the item folder: enabled, with an
    artifact, and not kept by the backend. In table order."""
    return [row for row in STAGES
            if row.name in layout.enabled and row.artifact != NO_ARTIFACT
            and row.name not in layout.external]


def contained(item_dir: Path, path: Path) -> bool:
    """Whether `path` resolves inside the item folder's resolved path."""
    try:
        return path.resolve().is_relative_to(item_dir.resolve())
    except (OSError, RuntimeError):             # a loop of links
        return False


class _ItemOnly(Layout):
    """The layout with only the rounds that resolve inside their item folder:
    no other file is one of the item's, so rounds are listed and verdicts
    judged by these alone."""

    def rounds(self, slug: Slug, stage: str) -> list[tuple[int, Path]]:
        item_dir = self.item_dir(slug)
        return [(number, path) for number, path in super().rounds(slug, stage)
                if contained(item_dir, path)]


def _item_only(layout: Layout) -> _ItemOnly:
    return _ItemOnly(**{f.name: getattr(layout, f.name)
                        for f in dataclasses.fields(layout) if f.init})


def _handoffs(item_dir: Path, folder: Path) -> list[Path]:
    if not folder.is_dir():
        return []
    return sorted((e for e in folder.iterdir()
                   if HANDOFF_NAME.match(e.name) and e.is_file()
                   and contained(item_dir, e)),
                  key=lambda e: e.name)


def _entry(item_dir: Path, path: Path) -> dict[str, Any]:
    return {"path": path.relative_to(item_dir).as_posix()}


def _present(item_dir: Path, path: Path) -> bool:
    return path.is_file() and contained(item_dir, path)


def listing(layout: Layout, slug: Slug) -> list[dict[str, Any]]:
    """Every file the item may have, read from disk alone: per stage its
    document or its rounds, and its handoffs; then the declaration file. Each
    path is relative to the item folder. A file reached through a link that
    leads outside the item folder is not one of its files: a document or the
    declaration is given as not present, and a round or handoff is left out."""
    layout = _item_only(layout)
    item_dir = layout.item_dir(slug)
    found: list[dict[str, Any]] = []
    for row in file_stages(layout):
        entry: dict[str, Any] = {"stage": row.name, "artifact": row.artifact,
                                 "verdict": row.verdict}
        if row.artifact == DOCUMENT:
            document = layout.document(slug, row.name)
            entry["document"] = {**_entry(item_dir, document),
                                 "present": _present(item_dir, document)}
        elif row.artifact == ROUNDS:
            rounds = []
            for number, path in reversed(layout.rounds(slug, row.name)):
                one = {**_entry(item_dir, path), "number": number}
                if row.verdict:
                    one["verdict"] = round_verdict(path).state
                rounds.append(one)
            entry["rounds"] = rounds
        entry["handoffs"] = [_entry(item_dir, p) for p in reversed(
            _handoffs(item_dir, layout.stage_dir(slug, row.name)))]
        found.append(entry)
    declaration = layout.capabilities_file(slug)
    found.append({"stage": None, "artifact": "declaration",
                  "document": {**_entry(item_dir, declaration),
                               "present": _present(item_dir, declaration)}})
    return found


def verdicts(layout: Layout, slug: Slug) -> list[dict[str, str]]:
    """`current_verdict` for each verdict stage whose rounds are on disk,
    judged by the rounds inside the item folder alone."""
    layout = _item_only(layout)
    return [{"stage": row.name, "verdict": layout.current_verdict(slug, row.name)}
            for row in file_stages(layout) if row.verdict]


def documents(layout: Layout, slug: Slug) -> list[dict[str, Any]]:
    """The item's files that exist, as one flat list for another program to
    read (TCW-270 rule 7), in `listing`'s order: by stage, a stage's rounds
    and its handoffs newest first, and the declaration file last. Each has
    its `stage` (None for the declaration), its `kind` (`document`, `round`,
    `handoff` or `declaration`) and its absolute `path`. A round has its
    `number`, and the newest round of a stage that gives verdicts has the
    stage's current `verdict`."""
    item_dir = layout.item_dir(slug).absolute()
    judged = {v["stage"]: v["verdict"] for v in verdicts(layout, slug)}
    found: list[dict[str, Any]] = []
    for entry in listing(layout, slug):
        stage = entry["stage"]

        def row(kind: str, file: dict[str, Any], **more: Any) -> dict[str, Any]:
            return {"stage": stage, "kind": kind, "path": str(item_dir / file["path"]),
                    **more}

        if "document" in entry and entry["document"]["present"]:
            found.append(row("declaration" if stage is None else "document",
                             entry["document"]))
        for one in entry.get("rounds", ()):
            found.append(row("round", one, number=one["number"],
                             **({"verdict": judged.pop(stage)} if stage in judged else {})))
        found += [row("handoff", one) for one in entry.get("handoffs", ())]
    return found
