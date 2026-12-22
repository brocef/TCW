"""`--limit` on every listing, and `--sort` and `--order` on `tcw work list`
(TCW-50), through the command line."""

from __future__ import annotations

import json
import os
import subprocess
import sys

import pytest

from tests.objectcli import item, obj, project, tcw  # noqa: F401  (a fixture)
from tests.projectfiles import write_local_config, write_manifest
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


NAMED = ["5 unfinished work items in demo", "5 terms in demo",
         "5 terms in demo that match your search", "5 capabilities in demo",
         "5 capabilities in demo that match your search"]


@pytest.fixture
def terminal(monkeypatch):
    monkeypatch.setattr("tcw.limit.is_terminal", lambda stream: True)


@pytest.mark.parametrize("argv", LISTS, ids=" ".join)
def test_a_limit_keeps_the_first_rows_and_a_pipe_gets_nothing_else(tcw, one, argv):  # noqa: F811
    whole = tcw(argv, one)
    rows = whole.out.splitlines()
    assert len(rows) == 5, whole
    for limit, kept in (("2", 2), ("5", 5), ("9", 5), ("-1", 5), ("0", 0)):
        ran = tcw([*argv, "--limit", limit], one)
        assert ran.code == 0 and ran.out.splitlines() == rows[:kept], ran
        assert ran.err == whole.err, ran


@pytest.mark.parametrize("argv, named", list(zip(LISTS, NAMED)),
                         ids=[" ".join(argv) for argv in LISTS])
def test_a_terminal_is_shown_how_many_there_are(tcw, one, terminal, argv, named):  # noqa: F811
    whole = tcw(argv, one)
    rows = whole.out.splitlines()
    assert len(rows) == 5, whole                # nothing is added without --limit
    for limit, kept in (("2", 2), ("9", 5), ("0", 0)):
        ran = tcw([*argv, "--limit", limit], one)
        assert ran.out.splitlines() == ["", f"Showing {kept} of {named}", "",
                                        *rows[:kept]], ran
        assert ran.err == whole.err, ran


@pytest.mark.parametrize("argv, named", [
    (["--all"], "5 work items in demo"),
    (["--stage", "request"], "5 work items in demo that match your search"),
    (["--assignee", "ann"], "0 unfinished work items in demo that match your search")])
def test_the_total_says_what_it_counts(tcw, one, terminal, argv, named):  # noqa: F811
    ran = tcw(["work", "list", *argv, "--limit", "0"], one)
    assert ran.out == f"\nShowing 0 of {named}\n\n", ran


@pytest.mark.parametrize("argv", [
    ["work", "list", "--tag", "x"], ["work", "list", "--parent", "2026-01-01-a"],
    ["work", "list", "--assignee", ""], ["work", "list", "--mine"],
    ["taxonomy", "list", "--label", "k=v"], ["taxonomy", "search", "zzz", "--label", "k"],
    ["capabilities", "list", "--status", "Missing"],
    ["capabilities", "list", "--namespace", "none"]], ids=" ".join)
def test_every_filter_is_named_beside_the_total(tcw, one, terminal, monkeypatch, argv):  # noqa: F811
    monkeypatch.delenv("TCW_NO_PERSONAL_CONFIG")        # `--mine` needs a name
    write_local_config(one, "user:\n  name: ann\n")
    ran = tcw([*argv, "--limit", "1"], one)
    assert ran.code == 0 and ran.out.startswith("\nShowing 0 of 0 "), ran
    assert ran.out.endswith(" in demo that match your search\n\n"), ran


@pytest.mark.skipif(sys.platform == "win32", reason="needs a POSIX terminal")
def test_a_real_terminal_gets_the_line_and_a_pipe_does_not(one):
    import pty
    command = [sys.executable, "-m", "tcw.cli", "work", "list", "--limit", "1"]
    ours, theirs = pty.openpty()
    try:
        subprocess.run(command, cwd=one, stdout=theirs, stderr=subprocess.PIPE, check=True)
        shown = os.read(ours, 4096).decode().replace("\r\n", "\n")
    finally:
        os.close(ours)
        os.close(theirs)
    row = "demo.work/2026-01-01-a\n"
    assert shown == f"\nShowing 1 of 5 unfinished work items in demo\n\n{row}"
    piped = subprocess.run(command, cwd=one, capture_output=True, text=True, check=True)
    assert (piped.stdout, piped.stderr) == (row, "")


@pytest.mark.parametrize("argv", LISTS, ids=" ".join)
@pytest.mark.parametrize("limit", ["-2", "x", "1.5", ""])
def test_a_limit_that_is_no_count_is_a_usage_error(tcw, one, argv, limit):  # noqa: F811
    ran = tcw([*argv, "--limit", limit], one)
    assert (ran.code, ran.out) == (2, "") and "is not a count" in ran.err, ran


@pytest.mark.parametrize("argv", LISTS, ids=" ".join)
def test_json_holds_the_same_rows_in_the_same_form(tcw, one, terminal, argv):  # noqa: F811
    text = tcw([*argv, "--limit", "2"], one).out.splitlines()[3:]
    ran = tcw([*argv, "--limit", "2", "--json"], one)
    whole = json.loads(tcw([*argv, "--json"], one).out)
    answer = json.loads(ran.out)
    [key] = set(answer) - {"schema"}
    assert [row["full-id"] for row in answer[key]] == text
    assert answer == {**whole, key: whole[key][:2]}
    assert "Showing" not in ran.out + ran.err, ran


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
    assert "Showing" not in ran.err, ran
    ran = tcw([*argv, "--scope", "down", "--project", "app", "--limit", "1"], family)
    assert ran.out.splitlines() == [f"app.{axis}/{day}ap"], ran


def test_a_terminal_gets_a_line_above_each_projects_rows(tcw, family, terminal):  # noqa: F811
    ran = tcw(["taxonomy", "list", "--scope", "down", "--limit", "2"], family)
    assert ran.out == """
Showing 2 of 3 terms in core

core.taxonomy/ak
core.taxonomy/bk

Showing 2 of 3 terms in app

app.taxonomy/ap
app.taxonomy/bp

Showing 0 of 0 terms in bare

""", ran
