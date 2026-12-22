"""`--limit` on every listing, and `--sort` and `--order` on `tcw work list`
(TCW-50), through the command line."""

from __future__ import annotations

import json

import pytest

from tests.objectcli import item, obj, project, tcw  # noqa: F401  (a fixture)
from tests.projectfiles import write_manifest
from tests.test_inherited_config import made

FIVE = "abcde"


@pytest.fixture
def one(tmp_path):
    root = project(tmp_path, work={})
    for name, priority in zip(FIVE, ("low", "highest", "medium", "high", "lowest")):
        item(root, f"2026-01-01-{name}", priority=priority)
        obj(root, "taxonomy", name, name=f"Term {name}")
        obj(root, "capabilities", name, name=f"Story {name}", Status="Supported")
    return root


LISTS = [["work", "list"], ["taxonomy", "list"], ["taxonomy", "search", "term"],
         ["capabilities", "list"], ["capabilities", "search", "story"]]


@pytest.mark.parametrize("argv", LISTS, ids=" ".join)
def test_a_limit_keeps_the_first_rows_and_says_how_many_there_are(tcw, one, argv):  # noqa: F811
    whole = tcw(argv, one)
    rows = whole.out.splitlines()
    assert len(rows) == 5 and "#" not in whole.err and "additional" not in whole.err, whole
    for limit, kept, said in (("2", 2, ["# demo (2 of 5)", "and 3 additional rows"]),
                              ("4", 4, ["# demo (4 of 5)", "and 1 additional row"]),
                              ("5", 5, ["# demo (5)"]), ("9", 5, ["# demo (5)"]),
                              ("-1", 5, ["# demo (5)"]),
                              ("0", 0, ["# demo (0 of 5)", "and 5 additional rows"])):
        ran = tcw([*argv, "--limit", limit], one)
        assert ran.code == 0 and ran.out.splitlines() == rows[:kept], ran
        assert ran.err.splitlines() == [*whole.err.splitlines(), *said], ran


@pytest.mark.parametrize("argv", LISTS, ids=" ".join)
@pytest.mark.parametrize("limit", ["-2", "x", "1.5", ""])
def test_a_limit_that_is_no_count_is_a_usage_error(tcw, one, argv, limit):  # noqa: F811
    ran = tcw([*argv, "--limit", limit], one)
    assert (ran.code, ran.out) == (2, "") and "is not a count" in ran.err, ran


@pytest.mark.parametrize("argv", LISTS, ids=" ".join)
def test_json_holds_the_same_rows_in_the_same_form(tcw, one, argv):  # noqa: F811
    text = tcw([*argv, "--limit", "2"], one).out.splitlines()
    ran = tcw([*argv, "--limit", "2", "--json"], one)
    whole = json.loads(tcw([*argv, "--json"], one).out)
    answer = json.loads(ran.out)
    [key] = set(answer) - {"schema"}
    assert [row["full-id"] for row in answer[key]] == text
    assert answer == {**whole, key: whole[key][:2]}
    assert "# demo (2 of 5)" in ran.err.splitlines(), ran


def test_sort_and_order(tcw, one):  # noqa: F811
    def order(*argv) -> str:
        ran = tcw(["work", "list", *argv], one)
        assert ran.code == 0, ran
        return "".join(line[-1] for line in ran.out.splitlines())
    assert order() == FIVE
    assert order("--sort", "priority") == "bdcae"
    assert order("--sort", "priority", "--order", "asc") == "eacdb"
    assert order("--sort", "priority", "--limit", "2") == "bd"


@pytest.mark.parametrize("argv, said", [
    (["--sort", "size"], "invalid choice"), (["--order", "asc"], "--order needs --sort"),
    (["--sort", "title", "--order", "up"], "invalid choice")])
def test_a_wrong_sort_is_a_usage_error(tcw, one, argv, said):  # noqa: F811
    ran = tcw(["work", "list", *argv], one)
    assert (ran.code, ran.out) == (2, "") and said in ran.err, ran


def test_json_keeps_the_sorted_order_of_several_rows(tcw, one):  # noqa: F811
    ran = tcw(["work", "list", "--sort", "priority", "--limit", "3", "--json"], one)
    assert [row["full-id"][-1] for row in json.loads(ran.out)["items"]] == list("bdc"), ran


def test_children_left_out_are_still_counted(tcw, one):  # noqa: F811
    item(one, "2026-01-01-z", parent="demo.work/2026-01-01-b", priority="lowest")
    ran = tcw(["work", "list", "--sort", "priority", "--limit", "1", "--json"], one)
    [row] = json.loads(ran.out)["items"]
    assert row["children"] == ["demo.work/2026-01-01-z"], row


@pytest.fixture
def family(tmp_path):
    core = made(tmp_path, "core", children=["app", "bare"])
    app = made(tmp_path, "app", parents=["core"])
    made(tmp_path, "bare", parents=["core"])
    for root in (tmp_path / "app", tmp_path / "bare"):
        write_manifest(root, {"core": "../core"})
    write_manifest(core, {"app": "../app", "bare": "../bare"})
    for name in "abc":
        for root, tag in ((core, "k"), (app, "p")):
            item(root, f"2026-01-01-{name}{tag}")
            obj(root, "taxonomy", name + tag, name="Term")
            obj(root, "capabilities", name + tag, name="Story", Status="Supported")
    return core


@pytest.mark.parametrize("argv", LISTS, ids=" ".join)
def test_the_limit_is_each_projects_own(tcw, family, argv):  # noqa: F811
    axis, day = argv[0], "2026-01-01-" if argv[0] == "work" else ""
    ran = tcw([*argv, "--scope", "down", "--limit", "2"], family)
    assert ran.out.splitlines() == [f"{pid}.{axis}/{day}{name}{tag}"
                                    for pid, tag in (("core", "k"), ("app", "p"))
                                    for name in "ab"], ran
    said = [line for line in ran.err.splitlines() if line.startswith(("#", "and"))]
    assert said == ["# core (2 of 3)", "and 1 additional row", "# app (2 of 3)",
                    "and 1 additional row", "# bare (0)"], ran
    ran = tcw([*argv, "--scope", "down", "--project", "app", "--limit", "1"], family)
    assert ran.out.splitlines() == [f"app.{axis}/{day}ap"], ran
    assert "# core" not in ran.err and "# app (1 of 3)" in ran.err, ran
