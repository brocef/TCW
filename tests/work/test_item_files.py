"""The list of an item's files that `tcw work show --json` prints under
`documents` (TCW-270 rule 7, criterion 9): in each backend, exactly the files
the web app lists as present for the same item, and the same verdicts."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from tests.serve.conftest import serve_project  # noqa: F401 (fixture)
from tests.work.jira.conftest import fake, jira_config, JiraProject, tcw  # noqa: F401
from tests.work.projects import make_project, write_item

FOLDER = "2026-10-01-thing"
BACKENDS = ("filesystem", "jira")
#: Each verdict state, and the front matter of the review round giving it
#: when `implement` is at round 2.
VERDICTS = {
    "accepted": "---\njudges: 2\nverdict: accepted\n---\n",
    "rejected": "---\njudges: 2\nverdict: rejected\n---\n",
    "stale": "---\njudges: 1\nverdict: accepted\n---\n",
    "invalid": "---\njudges: 2\nverdict: maybe\n---\n",
}


@pytest.fixture
def make(tmp_path, fake):  # noqa: F811
    """One item in a project of the named backend: `(root, item's name, its
    folder)`. `disabled` names a stage the project does not use; `store` is
    the work store's path as `work.path` gives it, or None for the default."""
    def build(backend: str, *, disabled: str | None, store: str | None):
        config = jira_config() if backend == "jira" else {}
        if disabled is not None:
            config.setdefault("stages", {})[disabled] = {"enabled": False}
        if store is not None:
            config["path"] = store
        root = make_project(tmp_path, "tcw", config=config)
        work = root / "docs" / "work" if store is None else root / store
        if backend == "jira":
            key, name = JiraProject(root, "tcw", fake).item("Thing", "thing")
        else:
            key = name = FOLDER
            write_item(root, FOLDER, {"title": "Thing", "stage": "implement",
                                      "priority": "medium"})
        if store is not None:
            (root / "docs" / "work" / name).rename(work / name)
        return root, key, (work / name).resolve()
    return build


def write(folder: Path, *names: str, text: str = "text\n") -> None:
    for name in names:
        (folder / name).parent.mkdir(parents=True, exist_ok=True)
        (folder / name).write_text(text, encoding="utf-8")


def of_the_web(found: dict, folder: Path) -> list[dict]:
    """The files of a web app's answer that are there, as `documents` gives
    them: one flat list, with the current verdict on the newest round."""
    verdicts = {v["stage"]: v["verdict"] for v in found["verdicts"]}
    out = []
    for entry in found["files"]:
        stage = entry["stage"]
        kind = "declaration" if stage is None else "document"
        document = entry.get("document")
        if document and document["present"]:
            out.append({"stage": stage, "kind": kind,
                        "path": str(folder / document["path"])})
        for at, one in enumerate(entry.get("rounds", [])):
            row = {"stage": stage, "kind": "round", "path": str(folder / one["path"]),
                   "number": one["number"]}
            if at == 0 and stage in verdicts:
                row["verdict"] = verdicts[stage]
            out.append(row)
        out += [{"stage": stage, "kind": "handoff", "path": str(folder / one["path"])}
                for one in entry.get("handoffs", [])]
    return out


def shown(row: dict, folder: Path) -> tuple:
    """A row as a test writes it: its stage, kind and path in the folder, and
    a round's number and verdict where it has them."""
    path = Path(row["path"])
    assert path.is_absolute() and path.is_file(), row
    assert set(row) <= {"stage", "kind", "path", "number", "verdict"}
    return (row["stage"], row["kind"], path.resolve().relative_to(folder).as_posix(),
            *(row[k] for k in ("number", "verdict") if k in row))


def documents(tcw, serve_project, root: Path, name: str, folder: Path) -> list[tuple]:  # noqa: F811
    """What the CLI prints, having checked that the web app lists the same."""
    run = tcw(["show", name, "--json"], root)
    assert run.code == 0, run.err
    rows = json.loads(run.out)["documents"]
    answer = serve_project(root).get(f"/api/work/{folder.name}")
    assert answer.status == 200, answer.body
    assert rows == of_the_web(answer.json, folder)
    return [shown(row, folder) for row in rows]


@pytest.mark.parametrize("backend", BACKENDS)
def test_files_come_in_stage_order_and_nothing_else_does(backend, make, tcw,  # noqa: F811
                                                         serve_project):  # noqa: F811
    root, name, folder = make(backend, disabled=None, store=None)
    write(folder, "capabilities.yaml", text="new: []\n")
    write(folder, "capabilities-start.yaml", "notes.md", "spec/notes.md", "spec/spec.md",
          "implement/round-1.md", "implement/round-10.md", "implement/round-2.md")
    assert documents(tcw, serve_project, root, name, folder) == [
        ("spec", "document", "spec/spec.md"),
        ("implement", "round", "implement/round-10.md", 10),
        ("implement", "round", "implement/round-2.md", 2),
        ("implement", "round", "implement/round-1.md", 1),
        (None, "declaration", "capabilities.yaml")]


@pytest.mark.parametrize("backend", BACKENDS)
def test_an_item_with_no_files_has_an_empty_list(backend, make, tcw, serve_project):  # noqa: F811
    root, name, folder = make(backend, disabled=None, store=None)
    assert documents(tcw, serve_project, root, name, folder) == []


@pytest.mark.parametrize("backend", BACKENDS)
def test_every_handoff_is_listed(backend, make, tcw, serve_project):  # noqa: F811
    root, name, folder = make(backend, disabled=None, store=None)
    write(folder, "spec/handoff-20261001T120000Z.md", "spec/handoff-20261002T120000Z.md")
    assert documents(tcw, serve_project, root, name, folder) == [
        ("spec", "handoff", "spec/handoff-20261002T120000Z.md"),
        ("spec", "handoff", "spec/handoff-20261001T120000Z.md")]


@pytest.mark.parametrize("backend", BACKENDS)
def test_a_disabled_stage_has_none(backend, make, tcw, serve_project):  # noqa: F811
    root, name, folder = make(backend, disabled="plan", store=None)
    write(folder, "spec/spec.md", "plan/plan.md")
    assert documents(tcw, serve_project, root, name, folder) == [
        ("spec", "document", "spec/spec.md")]


@pytest.mark.parametrize("backend", BACKENDS)
def test_a_stage_the_backend_keeps_has_none(backend, make, tcw, serve_project):  # noqa: F811
    root, name, folder = make(backend, disabled=None, store=None)
    write(folder, "request/request.md")
    write(folder, "qa/round-1.md", text="---\njudges: 0\nverdict: accepted\n---\n")
    kept = [("request", "document", "request/request.md"),
            ("qa", "round", "qa/round-1.md", 1, "accepted")]
    assert documents(tcw, serve_project, root, name, folder) == (
        [] if backend == "jira" else kept)


@pytest.mark.parametrize("backend", BACKENDS)
def test_a_link_leading_outside_the_folder_is_left_out(backend, make, tcw, tmp_path,  # noqa: F811
                                                       serve_project):  # noqa: F811
    root, name, folder = make(backend, disabled=None, store=None)
    outside = tmp_path / "outside"
    write(outside, "spec.md", "capabilities.yaml", "handoff.md")
    write(outside, "round.md", text=VERDICTS["rejected"])
    write(folder, "implement/round-1.md", "implement/round-2.md")
    write(folder, "review/round-1.md", text=VERDICTS["accepted"])
    (folder / "spec").mkdir()
    for at, to in (("spec/spec.md", "spec.md"), ("capabilities.yaml", "capabilities.yaml"),
                   ("spec/handoff-20261001T120000Z.md", "handoff.md"),
                   ("review/round-2.md", "round.md")):
        (folder / at).symlink_to(outside / to)
    assert documents(tcw, serve_project, root, name, folder) == [
        ("implement", "round", "implement/round-2.md", 2),
        ("implement", "round", "implement/round-1.md", 1),
        # The newest round inside the folder is the one that decides.
        ("review", "round", "review/round-1.md", 1, "accepted")]


@pytest.mark.parametrize("state", sorted(VERDICTS))
@pytest.mark.parametrize("backend", BACKENDS)
def test_only_the_newest_round_has_the_verdict(backend, state, make, tcw,  # noqa: F811
                                               serve_project):  # noqa: F811
    root, name, folder = make(backend, disabled=None, store=None)
    write(folder, "implement/round-1.md", "implement/round-2.md")
    write(folder, "review/round-1.md", text="---\njudges: 1\nverdict: rejected\n---\n")
    write(folder, "review/round-2.md", text=VERDICTS[state])
    assert documents(tcw, serve_project, root, name, folder)[2:] == [
        ("review", "round", "review/round-2.md", 2, state),
        ("review", "round", "review/round-1.md", 1)]


@pytest.mark.parametrize("backend", BACKENDS)
def test_a_stage_with_no_round_gives_no_verdict(backend, make, tcw, serve_project):  # noqa: F811
    root, name, folder = make(backend, disabled=None, store=None)
    write(folder, "implement/round-1.md", "review/handoff-20261001T120000Z.md")
    assert documents(tcw, serve_project, root, name, folder) == [
        ("implement", "round", "implement/round-1.md", 1),
        ("review", "handoff", "review/handoff-20261001T120000Z.md")]


@pytest.mark.parametrize("backend", BACKENDS)
def test_a_work_store_in_a_second_repository(backend, make, tcw, tmp_path,  # noqa: F811
                                             serve_project):  # noqa: F811
    planning = make_project(tmp_path, "planning", config=None)
    (planning / "docs" / "core").mkdir()
    root, name, folder = make(backend, disabled=None, store="../planning/docs/core")
    write(folder, "spec/spec.md")
    assert folder.is_relative_to(planning.resolve())
    assert documents(tcw, serve_project, root, name, folder) == [
        ("spec", "document", "spec/spec.md")]
