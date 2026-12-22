"""`tcw work path` answers from the work folder, without the backend, and
`--list` prints the item's files (TCW-270 rule 7, criterion 11)."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from tests.work.jira.conftest import fake, jira_project, tcw  # noqa: F401 (fixtures)
from tests.work.projects import make_project, write_item


@pytest.fixture
def down(jira_project):  # noqa: F811
    """A Jira-mode project with one item, nested in another, that has a spec
    and a review round, and a Jira that refuses every connection:
    `(project, key, full identifier, folder)`."""
    _, above = jira_project.item("Above", "above")
    key, name = jira_project.item("Thing", "thing")
    folder = jira_project.work / above / name
    (jira_project.work / name).rename(folder)
    for file in ("spec/spec.md", "review/round-1.md"):
        (folder / file).parent.mkdir()
        (folder / file).write_text("---\njudges: 0\nverdict: accepted\n---\n",
                                   encoding="utf-8")
    jira_project.fake.unreachable()
    return jira_project, key, f"tcw.work/{above}/{name}", folder


def same(printed: str, expected: Path) -> bool:
    return Path(printed).is_absolute() and Path(printed).resolve() == expected.resolve()


@pytest.mark.parametrize("by", ["key", "identifier"])
def test_every_path_is_printed_while_jira_is_unreachable(down, tcw, by):  # noqa: F811
    project, key, full_id, folder = down
    name = key if by == "key" else full_id
    assert tcw(["show", name], project.root).code == 5      # it is unreachable
    project.fake.log.clear()

    def path(*more: str) -> str:
        run = tcw(["path", name, *more], project.root)
        assert (run.code, run.err) == (0, ""), run.err
        return run.out.rstrip("\n")

    assert same(path(), folder)
    assert same(path("spec"), folder / "spec" / "spec.md")
    assert same(path("review", "--next"), folder / "review" / "round-2.md")
    handoff = Path(path("spec", "--handoff"))
    assert same(str(handoff.parent), folder / "spec")
    assert handoff.name.startswith("handoff-")
    listed = path("--list").split("\n")
    assert len(listed) == 2
    assert same(listed[0], folder / "spec" / "spec.md")
    assert same(listed[1], folder / "review" / "round-1.md")
    assert project.fake.log == []                            # and was not asked


def test_an_item_that_does_not_exist_is_not_found(jira_project, tcw):  # noqa: F811
    for name in ("TCW-99", "tcw.work/TCW-99-nothing", "TCW-99-nothing"):
        for more in ([], ["spec"], ["--list"]):
            run = tcw(["path", name, *more], jira_project.root)
            assert (run.code, run.out) == (4, ""), run.err
            assert "no work item" in run.err


# -- --list --------------------------------------------------------------------------------


@pytest.fixture
def item(tmp_path):
    root = make_project(tmp_path, "p", config=None)
    folder = write_item(root, "2026-10-01-a", {"title": "A", "stage": "review",
                                               "priority": "medium"})
    for file in ("spec/spec.md", "implement/round-1.md", "review/round-1.md"):
        (folder / file).parent.mkdir()
        (folder / file).write_text("---\njudges: 1\nverdict: rejected\n---\n",
                                   encoding="utf-8")
    return root, "2026-10-01-a"


def test_the_json_list_is_what_show_gives(item, tcw):  # noqa: F811
    root, name = item
    listed = json.loads(tcw(["path", name, "--list", "--json"], root).out)
    assert list(listed) == ["schema", "documents"] and listed["schema"] == 2
    shown = json.loads(tcw(["show", name, "--json"], root).out)
    assert listed["documents"] == shown["documents"]
    assert listed["documents"][-1]["verdict"] == "rejected"
    lines = tcw(["path", name, "--list"], root).out.splitlines()
    assert lines == [one["path"] for one in listed["documents"]]


def test_an_item_with_no_files_prints_nothing(tmp_path, tcw):  # noqa: F811
    root = make_project(tmp_path, "p", config=None)
    write_item(root, "2026-10-01-a", {"title": "A", "stage": "request",
                                      "priority": "medium"})
    run = tcw(["path", "2026-10-01-a", "--list"], root)
    assert (run.code, run.out, run.err) == (0, "", "")
    assert json.loads(tcw(["path", "2026-10-01-a", "--list", "--json"],
                          root).out)["documents"] == []


@pytest.mark.parametrize(("argv", "says"), [
    (["2026-10-01-a", "spec", "--list"], "--list names every file of the item"),
    (["2026-10-01-a", "--list", "--next"], "not allowed with argument"),
    (["2026-10-01-a", "--list", "--handoff"], "not allowed with argument"),
    (["--list"], "name an item first"),
    (["2026-10-01-a", "--json"], "--json needs --list"),
    (["--json"], "--json needs --list"),
])
def test_what_list_is_refused_with(item, tcw, argv, says):  # noqa: F811
    run = tcw(["path", *argv], item[0])
    assert (run.code, run.out) == (2, "")
    assert says in run.err, run.err
