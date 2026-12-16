"""Fixtures for a project's `record-layout` (TCW-183).

A project here says its layout explicitly: every helper that builds a project
or a record takes `layout` with no default, so a test can never fall into the
layout that happened to be easiest to set up (the rule in
`.tcw/prompts/lifecycle/implementation.md`, "A shared fixture may not default an axis
the code branches on"). `None` writes no `record-layout` key at all, which is
how a project from before this change looks.

Front-matter records are written here by hand, with the version line first,
so the reading tests do not depend on the writer they are testing.
"""

from __future__ import annotations

import subprocess
from pathlib import Path

import pytest
import yaml

from tcw.project_files import VERSION_KEY, version_line
from tests.projectfiles import write_config
from tests.statefiles import CAPABILITY_STATE, TAXONOMY_STATE, write_state_data

DESCRIPTION = "description.md"
STATE = {"taxonomy": TAXONOMY_STATE, "capabilities": CAPABILITY_STATE}
STORE = {"taxonomy": "docs/taxonomy", "capabilities": "docs/capabilities"}
LAYOUTS = ("state-file", "front-matter")


@pytest.fixture
def running_ahead(monkeypatch):
    """The running TCW faked one minor version ahead of this checkout's, so
    that it is at least the version that first reads `record-layout` while
    this checkout is still numbered before it. Returns the faked version."""
    from tcw import __version__
    major, minor = (int(part) for part in __version__.split(".")[:2])
    running = f"{major}.{minor + 1}.0"
    monkeypatch.setattr("tcw.project_files.__version__", running)
    return running


def layout_project(tmp_path: Path, project_id: str, *, layout: str | None,
                   config: str = "") -> Path:
    """A project `project_id` at `tmp_path/<id>`: a git repository with an
    empty taxonomy and capabilities store, and a configuration holding its ID,
    `record-layout: <layout>` unless `layout` is None, then `config`."""
    root = tmp_path / project_id
    root.mkdir(parents=True)
    subprocess.run(["git", "init", "-q", str(root)], check=True)
    for store in STORE.values():
        (root / store).mkdir(parents=True)
    setting = f"record-layout: {layout}\n" if layout is not None else ""
    write_config(root, f"id: {project_id}\n{setting}{config}")
    return root


def fields_text(fields: dict) -> str:
    """A record's state text as a store writes it: the version line, then the
    fields."""
    body = {k: v for k, v in fields.items() if k != VERSION_KEY}
    return version_line() + (yaml.safe_dump(body, sort_keys=False, allow_unicode=True)
                             if body else "")


def front_matter_text(fields: dict, body: str) -> str:
    """A front-matter `description.md` laid out as TCW-183 Design 2.3 says."""
    text = f"---\n{fields_text(fields)}---\n"
    return text + ("\n" + body if body else "")


def write_record(root: Path, namespace: str, path: str, *, layout: str,
                 description: str | None, store: str | None = None, **fields) -> Path:
    """The record at `path` in `root`'s `namespace` store, in `layout`.

    Under `state-file`, the state file with `fields` and, unless
    `description` is None, a `description.md` holding it. Under
    `front-matter`, one `description.md` holding `fields` as front matter and
    `description` as its body (an empty body for None, since a front-matter
    record always declares its description)."""
    folder = root / (store or STORE[namespace]) / path
    folder.mkdir(parents=True, exist_ok=True)
    if layout == "state-file":
        write_state_data(folder / STATE[namespace], fields)
        if description is not None:
            (folder / DESCRIPTION).write_text(description, encoding="utf-8", newline="")
    elif layout == "front-matter":
        (folder / DESCRIPTION).write_text(front_matter_text(fields, description or ""),
                                          encoding="utf-8", newline="")
    else:
        raise ValueError(layout)
    return folder
