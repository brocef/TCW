"""TCW-196: the guide recommends `.tcw/prompts/` for the files a project's
configuration binds with `file:`, and `.tcw/hooks/` for the scripts TCW runs.
These tests pin what the guide claims about that layout, in a parent project
and a child project linked by `parents:`, so a change to TCW that broke a
claim would fail here rather than leave the guide wrong.

The claims: each project reads only its own prompt file and runs only its own
hook (bindings never cross a parent link); a child's `file:` cannot reach its
parent's folder, by a relative path or through a symlink; `tcw validate` has
no objection to the two folders; and the `.tcw/.gitignore` that
`tcw project new` writes leaves both folders committed.
"""

from __future__ import annotations

import subprocess
from pathlib import Path

import pytest
import yaml

from tcw.store.fs import ignore_personal_files, init
from tests.objectcli import tcw  # noqa: F401  (a pytest fixture)
from tests.projectfiles import config_file, write_config_file, write_manifest

PROMPT_TEXT = {"parent": "PARENT PROMPT TEXT", "child": "CHILD PROMPT TEXT"}


def _git(root: Path, *args: str) -> subprocess.CompletedProcess:
    return subprocess.run(["git", "-C", str(root), *args],
                          capture_output=True, text=True, encoding="utf-8")


def _set_spec_bindings(root: Path, prompt_file: str, project_id: str) -> None:
    """Bind `prompt_file` to the spec stage with `file:`, after TCW's own
    text, and run the project's `.tcw/hooks/<project_id>.sh` after every move
    into spec.

    The `post` list starts with `inherit: true`, so if stage bindings ever
    crossed a parent link the parent's hook would be added, not replaced; and
    each project's script has its own name, so the parent's command, run from
    the child's root, would fail rather than run the child's script."""
    path = config_file(root)
    document = yaml.safe_load(path.read_text())
    work = document.setdefault("work", {}) or {}
    document["work"] = work
    work.setdefault("stages", {})["spec"] = {
        "prompt": [{"inherit": True}, {"file": prompt_file}],
        "post": [{"inherit": True},
                 {"command": f"sh .tcw/hooks/{project_id}.sh"}],
    }
    write_config_file(path, yaml.safe_dump(document, sort_keys=False))


def _make_project(root: Path, project_id: str, markers: Path) -> None:
    """A project made by the same two calls `tcw project new` makes inside a
    repository, with its own prompt file and hook script in the recommended
    folders."""
    root.mkdir(parents=True, exist_ok=True)
    init(["taxonomy", "capabilities", "work"], root, project_id)
    ignore_personal_files(root)
    prompts = root / ".tcw" / "prompts"
    hooks = root / ".tcw" / "hooks"
    prompts.mkdir(parents=True)
    hooks.mkdir(parents=True)
    (prompts / "x.md").write_text(PROMPT_TEXT[project_id] + "\n")
    (hooks / f"{project_id}.sh").write_text(
        f"#!/bin/sh\ntouch '{markers / f'ran-{project_id}'}'\n")
    _set_spec_bindings(root, ".tcw/prompts/x.md", project_id)


@pytest.fixture
def family(tmp_path, monkeypatch):
    """A git repository holding a parent project at its root and a child
    project in `child/`, which names the parent in `parents:` and inherits
    from it by default (`all`, which includes `config`)."""
    monkeypatch.setenv("TCW_NO_PERSONAL_CONFIG", "1")
    repo = tmp_path / "repo"
    repo.mkdir()
    for args in (("init", "-q"), ("config", "user.email", "t@t"),
                 ("config", "user.name", "t")):
        assert _git(repo, *args).returncode == 0
    markers = tmp_path / "markers"
    markers.mkdir()
    parent = repo
    child = repo / "child"
    _make_project(parent, "parent", markers)
    _make_project(child, "child", markers)
    path = config_file(child)
    document = yaml.safe_load(path.read_text())
    document["parents"] = ["parent"]
    write_config_file(path, yaml.safe_dump(document, sort_keys=False))
    write_manifest(child, {"parent": ".."})
    return {"parent": parent, "child": child, "markers": markers}


def _new_item(tcw, root: Path, title: str) -> str:
    made = tcw(["work", "new", title], root, stdin="A request.")
    assert made.code == 0, made.err
    return made.out.strip().split("/", 1)[1]


def test_each_project_reads_only_its_own_prompt_file(tcw, family):
    for own, other in (("child", "parent"), ("parent", "child")):
        item = _new_item(tcw, family[own], f"An item of the {own}")
        shown = tcw(["work", "stage", "prompt", "spec", item], family[own])
        assert shown.code == 0, shown.err
        assert PROMPT_TEXT[own] in shown.out, shown.out
        assert PROMPT_TEXT[other] not in shown.out, shown.out


def test_a_move_runs_only_the_projects_own_hook(tcw, family):
    markers = family["markers"]
    child_item = _new_item(tcw, family["child"], "An item of the child")
    moved = tcw(["work", "advance", child_item], family["child"])
    assert moved.code == 0, moved.out + moved.err
    assert (markers / "ran-child").exists()
    assert not (markers / "ran-parent").exists()
    # The parent's marker can appear: its absence above is a real check.
    parent_item = _new_item(tcw, family["parent"], "An item of the parent")
    moved = tcw(["work", "advance", parent_item], family["parent"])
    assert moved.code == 0, moved.out + moved.err
    assert (markers / "ran-parent").exists()


@pytest.mark.parametrize("how", ["relative path", "symlink"])
def test_a_child_file_binding_cannot_reach_its_parent(tcw, family, how):
    child = family["child"]
    if how == "relative path":
        _set_spec_bindings(child, "../.tcw/prompts/x.md", "child")
    else:
        link = child / ".tcw" / "prompts" / "link.md"
        link.symlink_to(family["parent"] / ".tcw" / "prompts" / "x.md")
        _set_spec_bindings(child, ".tcw/prompts/link.md", "child")
    checked = tcw(["validate"], child)
    assert checked.code != 0, checked.out + checked.err
    assert "resolves outside" in checked.out + checked.err


def test_both_projects_validate_with_the_folders_present(tcw, family):
    for name in ("parent", "child"):
        checked = tcw(["validate"], family[name])
        assert checked.code == 0, checked.out + checked.err
        assert "resolves outside" not in checked.out + checked.err


def test_the_folders_are_committed_by_default(family):
    for name in ("parent", "child"):
        root = family[name]
        ignored = _git(root, "check-ignore", ".tcw/prompts/x.md",
                       f".tcw/hooks/{name}.sh")
        assert ignored.returncode == 1, ignored.stdout + ignored.stderr
        assert ignored.stdout == ""
        # The ignore file was written and is being read: the personal file
        # it names is ignored.
        personal = _git(root, "check-ignore", ".tcw/tcw-config.local.yaml")
        assert personal.returncode == 0, personal.stdout + personal.stderr
