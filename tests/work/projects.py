"""Fixture projects for the 3.0 work tests.

`make_project` builds one project: a git repository scaffolded by the branch's
own `init`, so it has a `tcw-config.yaml` and an empty work folder. Every
configuration key the code under test branches on is passed explicitly by the
test, through `config`.
"""

from __future__ import annotations

import subprocess
from pathlib import Path

import yaml

from tcw.store.fs import init
from tests.projectfiles import config_file, write_config_file, write_manifest
from tests.statefiles import write_state, ITEM_STATE

WORK_PATH = Path("docs") / "work"


def git(root: Path, *args: str) -> str:
    return subprocess.run(["git", "-C", str(root), *args], check=True,
                          capture_output=True, text=True, encoding="utf-8",
                          stdin=subprocess.DEVNULL).stdout


def make_project(tmp_path: Path, project_id: str, *, config: dict | None = None,
                 name: str | None = None) -> Path:
    """A project at `tmp_path/<name or id>` with `work:` set to `config`."""
    root = tmp_path / (name or project_id)
    root.mkdir(parents=True)
    git(root, "init", "-q")
    git(root, "config", "user.email", "t@t")
    git(root, "config", "user.name", "t")
    init(["work"], root, project_id)                 # the branch's own init
    if config is not None:
        path = config_file(root)
        document = yaml.safe_load(path.read_text())
        document["work"] = config
        write_config_file(path, yaml.safe_dump(document, sort_keys=False))
    return root


def connect(a: Path, b: Path, relation: str, *, inherit="all") -> None:
    """Name `b` in `a`'s configuration by its ID, as a parent (`relation`
    "parent", passing `inherit`: "all", "none" or a list of axes) or as a
    child ("children"), and place it in `a`'s manifest by a path relative to
    `a` (TCW-107, TCW-108)."""
    import os
    path = config_file(a)
    document = yaml.safe_load(path.read_text())
    b_id = yaml.safe_load((b / ".tcw/tcw-config.yaml").read_text())["id"]
    if relation == "children":
        document.setdefault("children", []).append(b_id)
    elif relation == "parent":
        document.setdefault("parents", []).append(
            b_id if inherit == "all" else {"id": b_id, "inherit": inherit})
    else:
        raise ValueError(f"relation must be 'parent' or 'children', not {relation!r}")
    write_config_file(path, yaml.safe_dump(document, sort_keys=False))
    write_manifest(a, {b_id: os.path.relpath(b, a)})


def commit_all(root: Path, message: str = "fixture") -> None:
    git(root, "add", "-A")
    git(root, "commit", "-qm", message, "--allow-empty")


def write_item(root: Path, folder: str, data: "dict | str") -> Path:
    """A hand-written item folder in the project's work path."""
    path = root / WORK_PATH / folder
    path.mkdir(parents=True, exist_ok=True)
    text = data if isinstance(data, str) else yaml.safe_dump(data, sort_keys=False)
    write_state(path / ITEM_STATE, text)
    return path
