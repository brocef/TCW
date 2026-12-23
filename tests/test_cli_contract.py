"""The output contract, held for every command (TCW-73 Design 10; AC 8, 9, 10,
11, 12, 20, 26, 28).

Filesystem cases run `python -m tcw.cli` as a subprocess, in a project made by
`tcw project new --id fx` itself, so what is checked is what a shell sees: the two
streams and the exit code. Jira cases run in-process (plan choice 1): TCW-71's
fake replaces the client inside the running interpreter, which a subprocess
cannot receive.

`ROWS` names every leaf command with arguments that parse. A command added
without a row fails `test_every_leaf_command_has_a_row`, and every row is run
outside a project, so a new command is held to that case without anyone
remembering to add it.
"""

from __future__ import annotations

import argparse
import io
import json
import os
import re
import shutil
import subprocess
import sys
from dataclasses import dataclass
from datetime import date
from pathlib import Path

import pytest
import yaml

import tcw
from tcw.cli import build_parser, main
from tcw.errors import BackendError, Refused
from tcw.work.jira.backend import JiraBackend
from tcw.work.model import Item, Slug
from tests.work.jira.conftest import ME, fake, jira_config  # noqa: F401
from tests.shell_support import python_command
from tests.projectfiles import config_file, write_config, write_config_file, write_local_config
from tests.projectfiles import write_manifest
from tests.statefiles import write_state, ITEM_STATE, TAXONOMY_STATE
from tests.day import DAY, days_across

SOURCE = str(Path(tcw.__file__).resolve().parent.parent)

# Every leaf command, with arguments that parse, and the exit code outside a
# project. `project new` is left out of the outside run: making a project is what it
# does there. `procedure` reads TCW's own text and works anywhere (plan choice 3).
ROWS: dict[str, tuple[list[str], int]] = {
    "validate": (["validate"], 1),
    "serve": (["serve", "--no-open", "--port", "1"], 1),
    "migrate": (["migrate", "--dry-run"], 1),
    "project new": (["project", "new", "--id", "fx"], 0),
    "project list": (["project", "list"], 1),
    "project config": (["project", "config"], 1),
    "project provision": (["project", "provision", "--dry-run"], 1),
    "project convert-records": (["project", "convert-records", "--dry-run"], 1),
    "project path": (["project", "path"], 1),
    "project info": (["project", "info"], 1),
    "taxonomy list": (["taxonomy", "list"], 1),
    "taxonomy add": (["taxonomy", "add", "Widget"], 1),
    "taxonomy set": (["taxonomy", "set", "widget", "--label", "a=b"], 1),
    "taxonomy show": (["taxonomy", "show", "widget"], 1),
    "taxonomy path": (["taxonomy", "path"], 1),
    "taxonomy rm": (["taxonomy", "rm", "widget"], 1),
    "taxonomy search": (["taxonomy", "search", "w"], 1),
    "taxonomy rename": (["taxonomy", "rename", "widget", "gadget"], 1),
    "taxonomy move": (["taxonomy", "move", "widget", "--top"], 1),
    "capabilities list": (["capabilities", "list"], 1),
    "capabilities show": (["capabilities", "show", "ns/a"], 1),
    "capabilities path": (["capabilities", "path"], 1),
    "capabilities add": (["capabilities", "add", "ns/a"], 1),
    "capabilities set": (["capabilities", "set", "ns/a", "--status", "Supported"], 1),
    "capabilities reset": (["capabilities", "reset", "ns/a"], 1),
    "capabilities rm": (["capabilities", "rm", "ns/a"], 1),
    "capabilities search": (["capabilities", "search", "a"], 1),
    "capabilities drift": (["capabilities", "drift"], 1),
    "capabilities rename": (["capabilities", "rename", "ns/a", "b"], 1),
    "capabilities move": (["capabilities", "move", "ns/a", "--top"], 1),
    "work new": (["work", "new", "A b"], 1),
    "work list": (["work", "list"], 1),
    # Flags that need an identity get rows of their own (TCW-72).
    "work list --mine": (["work", "list", "--mine"], 1),
    "work new --assign-me": (["work", "new", "A b", "--assign-me"], 1),
    "work edit --assign-me": (["work", "edit", "fx.work/2026-10-01-a", "--assign-me"], 1),
    "work show": (["work", "show", "fx.work/2026-10-01-a"], 1),
    "work path": (["work", "path"], 1),
    "work edit": (["work", "edit", "fx.work/2026-10-01-a", "--priority", "high"], 1),
    "work advance": (["work", "advance", "fx.work/2026-10-01-a"], 1),
    "work discard": (["work", "discard", "fx.work/2026-10-01-a", "--reason", "r"], 1),
    "work comment": (["work", "comment", "fx.work/2026-10-01-a"], 1),
    "work rename": (["work", "rename", "fx.work/2026-10-01-a", "b"], 1),
    "work move": (["work", "move", "fx.work/2026-10-01-a", "--top"], 1),
    "work stage prompt": (["work", "stage", "prompt", "spec"], 1),
    "work procedure": (["work", "procedure", "audit-backlog"], 0),
    "work choice": (["work", "choice", "pick-items"], 1),
    "capabilities procedure": (["capabilities", "procedure", "create"], 0),
    "taxonomy procedure": (["taxonomy", "procedure", "create"], 0),
    "work lifecycle": (["work", "lifecycle"], 1),
    "work docs": (["work", "docs"], 1),
    "work tags list": (["work", "tags", "list"], 1),
    "work tags add": (["work", "tags", "add", "a"], 1),
    "work tags rm": (["work", "tags", "rm", "a"], 1),
    "work tickets list": (["work", "tickets", "list"], 1),
    "work tickets adopt": (["work", "tickets", "adopt", "TCW-1"], 1),
}


def leaf_commands(parser: argparse.ArgumentParser, path: tuple[str, ...] = ()):
    for action in parser._actions:
        if isinstance(action, argparse._SubParsersAction):
            for name, child in action.choices.items():
                here = (*path, name)
                if any(isinstance(a, argparse._SubParsersAction) for a in child._actions):
                    yield from leaf_commands(child, here)
                else:
                    yield " ".join(here)


def missing_rows(parser: argparse.ArgumentParser) -> set[str]:
    return set(leaf_commands(parser)) - set(ROWS)


# -- running it ---------------------------------------------------------------------


@dataclass
class Result:
    code: int
    out: str
    err: str

    @property
    def lines(self) -> list[str]:
        return self.out.splitlines()


def run(cwd: Path, *argv: str, stdin: str = "") -> Result:
    env = {**os.environ, "PYTHONPATH": SOURCE}
    done = subprocess.run([sys.executable, "-m", "tcw.cli", *argv], cwd=cwd, env=env,
                          input=stdin, capture_output=True, text=True, encoding="utf-8", timeout=60)
    return Result(done.returncode, done.stdout, done.stderr)


def ok(cwd: Path, *argv: str, stdin: str = "") -> Result:
    result = run(cwd, *argv, stdin=stdin)
    assert result.code == 0, (argv, result)
    return result


def snapshot(root: Path) -> dict[str, bytes | None]:
    """Every path under `root`, a file with its bytes, a folder as None."""
    found = {}
    for path in root.rglob("*"):
        if ".git" in path.relative_to(root).parts:
            continue
        found[path.relative_to(root).as_posix()] = (
            path.read_bytes() if path.is_file() else None)
    return found


NAMED = re.compile(r"^(wrote|removed|created) (.+?)/?$")
# A work item folder renamed (Design 1.2, amended 2026-10-13): one line naming
# both folders, which stands for every file under each.
MOVED = re.compile(r"^moved (.+?)/? to (.+?)/?$")


def named(err: str) -> set[str]:
    return {m.group(2) for line in err.splitlines() if (m := NAMED.match(line))}


def moved(err: str) -> set[str]:
    """Both folders of every `moved <old> to <new>` line."""
    return {folder for line in err.splitlines() if (m := MOVED.match(line))
            for folder in m.groups()}


def unnamed(before: dict, after: dict, err: str) -> tuple[set[str], set[str]]:
    """What changed but stderr does not name, and what stderr names that did
    not change. Every file created, changed or removed must be named. A
    folder created or removed is named either itself or by a file under it,
    since a removed folder is named one file per line (Design 1.2). A folder
    renamed is named by its `moved` line, which covers what is under it."""
    gone = object()
    changed = {p for p in before.keys() | after.keys()
               if before.get(p, gone) != after.get(p, gone)}
    said, folders = named(err), moved(err)
    missing = set()
    for path in changed:
        is_folder = after.get(path, before.get(path)) is None
        if path in said:
            continue
        if any(path == f or path.startswith(f + "/") for f in folders):
            continue
        if is_folder and any(s.startswith(path + "/") for s in said):
            continue
        missing.add(path)
    return missing, (said | folders) - changed


@pytest.fixture
def fx(tmp_path):
    root = tmp_path / "fx"
    root.mkdir()
    ok(root, "project", "new", "--id", "fx")
    return root


def configure(root: Path, **work) -> None:
    path = config_file(root)
    document = yaml.safe_load(path.read_text())
    document.setdefault("work", {}).update(work)
    write_config_file(path, yaml.safe_dump(document, sort_keys=False))


def new(root: Path, title: str = "A b", *flags: str, stdin: str = "") -> str:
    return ok(root, "work", "new", title, *flags, stdin=stdin).out.strip()


# -- AC 20: every command has a row ---------------------------------------------------


def test_every_leaf_command_has_a_row():
    assert missing_rows(build_parser()) == set()


def test_a_command_without_a_row_is_caught():
    parser = build_parser()
    work = next(a for a in parser._actions
                if isinstance(a, argparse._SubParsersAction)).choices["work"]
    verbs = next(a for a in work._actions if isinstance(a, argparse._SubParsersAction))
    verbs.add_parser("dummy", help="a command nobody gave a row")
    assert missing_rows(parser) == {"work dummy"}


# -- AC 10: outside a project ------------------------------------------------------


@pytest.mark.parametrize("command", sorted(set(ROWS) - {"project new"}))
def test_every_command_outside_a_project(tmp_path, command):
    argv, expected = ROWS[command]
    result = run(tmp_path, *argv)
    assert result.code == expected, (command, result)
    if expected == 1:
        assert result.out == ""
        words = " ".join(w for w in command.split() if not w.startswith("--"))
        assert result.err.startswith(f"tcw {words}: "), result.err
    assert snapshot(tmp_path) == {}


def test_version_help_and_a_parse_error_outside_a_project(tmp_path):
    assert run(tmp_path, "--version").code == 0
    assert run(tmp_path, "--help").code == 0
    assert run(tmp_path, "work", "list", "--nonsense").code == 2


# -- AC 8 and 9: stdout per command, and every file named ---------------------------


def written(root: Path, *argv: str, stdin: str = "", code: int = 0) -> Result:
    """Run a writing command and check that stderr names exactly what changed."""
    before = snapshot(root)
    result = run(root, *argv, stdin=stdin)
    assert result.code == code, (argv, result)
    assert unnamed(before, snapshot(root), result.err) == (set(), set()), \
        (argv, result.err)
    return result


def test_init_prints_nothing_and_names_everything(tmp_path):
    result = written(tmp_path, "project", "new", "--id", "fx")
    assert result.out == "" and named(result.err)


def test_the_work_commands(fx):
    made = written(fx, "work", "new", "A b", stdin="Need X\n")
    assert re.fullmatch(r"fx\.work/[0-9]{4}-[0-9]{2}-[0-9]{2}-a-b\n", made.out), made.out
    slug = made.out.strip()

    assert ok(fx, "work", "advance", slug, "--dry-run").out == "spec\n"
    assert written(fx, "work", "advance", slug).out == "spec\n"
    assert written(fx, "work", "edit", slug, "--priority", "high").out == ""
    assert written(fx, "work", "comment", slug, stdin="one\n").out == ""
    assert written(fx, "work", "comment", slug, stdin="two\n").out == ""

    shown = ok(fx, "work", "show", slug).lines
    request, comments = shown.index("request:"), shown.index("comments:")
    assert 0 < request < comments
    assert "Need X" in "\n".join(shown[request:comments])
    tail = "\n".join(shown[comments:])
    assert tail.index("two") < tail.index("one")

    data = json.loads(ok(fx, "work", "show", slug, "--json").out)
    assert data["schema"] == 2 and "Need X" in data["request"]
    assert [c["text"].strip() for c in data["comments"]] == ["two", "one"]
    assert data["item"]["untracked"] == []

    assert ok(fx, "work", "list").lines == [slug]


def test_an_item_with_no_request(fx):
    slug = new(fx, "Quiet")
    assert "request: none" in ok(fx, "work", "show", slug).lines
    assert json.loads(ok(fx, "work", "show", slug, "--json").out)["request"] is None


def test_a_refused_dry_run_prints_nothing(fx):
    configure(fx, stages={"spec": {"pre": [{"command": "false"}]}})
    slug = new(fx)
    before = snapshot(fx)
    result = run(fx, "work", "advance", slug, "--dry-run")
    assert (result.code, result.out) == (3, "")
    assert snapshot(fx) == before


def test_list_by_tag(fx):
    configure(fx, tags=["a", "b"])
    tagged_a = new(fx, "First", "--tag", "a")
    tagged_b = new(fx, "Second", "--tag", "b")
    new(fx, "Third")
    assert sorted(ok(fx, "work", "list", "--tag", "a", "--tag", "b").lines) == \
        sorted([tagged_a, tagged_b])
    ok(fx, "work", "advance", tagged_a)
    assert ok(fx, "work", "list", "--tag", "a", "--tag", "b", "--stage", "spec").lines \
        == [tagged_a]
    unknown = run(fx, "work", "list", "--tag", "zzz")
    assert (unknown.code, unknown.out) == (0, "")
    assert any(line.startswith("warning: ") and "zzz" in line
               for line in unknown.err.splitlines())


def test_the_tree_commands(fx):
    assert written(fx, "taxonomy", "add", "Widget").out == "fx.taxonomy/widget\n"
    assert written(fx, "capabilities", "add", "ns/do-a-thing").out == \
        "fx.capabilities/ns/do-a-thing\n"
    assert written(fx, "capabilities", "set", "ns/do-a-thing",
                   "--status", "Supported").out == ""
    removed = written(fx, "taxonomy", "rm", "widget")
    assert removed.out == ""
    assert len([l for l in removed.err.splitlines() if l.startswith("removed ")]) == 2


def test_a_clean_validate_prints_nothing(fx):
    assert ok(fx, "validate").out == ""


def test_every_json_output_is_one_object_with_schema_2(fx):
    configure(fx, tags=["a"])
    slug = new(fx)
    ok(fx, "taxonomy", "add", "Widget")
    ok(fx, "capabilities", "add", "ns/do-a-thing")
    for argv in (["work", "list", "--json"], ["work", "show", slug, "--json"],
                 ["work", "lifecycle", "--json"], ["work", "docs", "--json"],
                 ["project", "list", "--json"], ["taxonomy", "list", "--json"],
                 ["taxonomy", "show", "widget", "--json"],
                 ["taxonomy", "search", "w", "--json"],
                 ["capabilities", "list", "--json"],
                 ["capabilities", "show", "ns/do-a-thing", "--json"],
                 ["capabilities", "search", "thing", "--json"]):
        data = json.loads(ok(fx, *argv).out)
        assert isinstance(data, dict) and next(iter(data)) == "schema", argv
        assert data["schema"] == 2, argv


# -- AC 10: exit codes ------------------------------------------------------------


def test_naming_an_item(fx):
    slug, days = days_across(lambda: new(fx))
    folder = slug.split("/", 1)[1]
    assert folder[:10] in days, (slug, days)
    assert run(fx, "work", "show", "fx/no-such").code == 4
    # An id-path of several parts names no work item (TCW-110 Design 3.4).
    assert run(fx, "work", "show", "a/b/c").code == 4
    assert run(fx, "work", "show", "a/b c").code == 2
    assert run(fx, "work", "show", folder[:10]).code == 4
    assert run(fx, "work", "advance", slug, "--to", "nonsense").code == 2
    # One `<old> -> <new>` line per changed identifier (TCW-114 Design 5.6).
    renamed = ok(fx, "work", "rename", slug, "other").out.strip()
    assert renamed == f"{slug} -> fx.work/{folder[:10]}-other"
    assert run(fx, "work", "show", slug).code == 4


def test_list_flag_shapes(fx):
    comma = run(fx, "work", "list", "--tag", "a,b")
    assert comma.code == 2 and "repeat" in comma.err
    assert run(fx, "work", "list", "--tags", "a").code == 2


def test_hooks(fx):
    record = fx / "hook.txt"
    configure(fx, stages={
        "spec": {"pre": [{"command": python_command(
            f"import os; open({record.as_posix()!r}, 'w').write(os.environ['TCW_SLUG'] + ' ' + os.getcwd())")}],
                 "post": [{"command": python_command("raise SystemExit(1)")}]}})
    slug = new(fx)
    sub = fx / "docs"
    result = run(sub, "work", "advance", slug)
    assert (result.code, result.out) == (6, "spec\n")
    tcw_slug, cwd = record.read_text().split(" ", 1)
    assert tcw_slug == slug and Path(cwd).resolve() == fx.resolve()

    configure(fx, stages={"plan": {"pre": [{"command": python_command("raise SystemExit(1)")}]}})
    assert run(fx, "work", "advance", slug).code == 3


def test_tree_exit_codes(fx):
    ok(fx, "taxonomy", "add", "Widget")
    assert run(fx, "taxonomy", "add", "Widget").code == 3
    assert run(fx, "taxonomy", "show", "nosuch").code == 4
    assert run(fx, "capabilities", "show", "nosuch").code == 4
    ok(fx, "taxonomy", "add", "Gadget")
    meta = fx / "docs" / "taxonomy" / "gadget" / TAXONOMY_STATE
    write_state(meta, meta.read_text().replace("relatesTo: []", "relatesTo: [fx.taxonomy/widget]"))
    assert run(fx, "taxonomy", "rm", "widget").code == 3

    ok(fx, "capabilities", "add", "ns/do-a-thing")
    thing = ("capabilities", "set", "ns/do-a-thing")
    assert run(fx, *thing, "--field", "Subject=nosuch").code == 2
    assert run(fx, "capabilities", "reset", "ns/do-a-thing").code == 3
    ok(fx, "taxonomy", "add", "A")
    ok(fx, "taxonomy", "add", "B")
    ok(fx, *thing, "--field", "Subject=a,b")
    assert "Subject: fx.taxonomy/a, fx.taxonomy/b" in \
        ok(fx, "capabilities", "show", "ns/do-a-thing").out
    for fields in (["--field", "Status=Supported", "--field", "Status=Missing"],
                   ["--field", "Status"], ["--field", "Planning doc=x"],
                   ["--field", "Tracker=x"]):
        assert run(fx, *thing, *fields).code == 2, fields


def test_filesystem_mode_usage_errors(fx):
    slug = new(fx)
    assert run(fx, "work", "tickets", "list").code == 2
    assert run(fx, "validate", "--remote").code == 2
    assert run(fx, "work", "comment", slug, stdin="").code == 2


# -- AC 26: a late failure still names what it made -------------------------------


@pytest.mark.skipif(sys.platform == "win32", reason=(
    "a read-only folder does not refuse writes into it on Windows, so chmod cannot make "
    "the stop; tests/work/test_move.py::test_every_stop_of_a_rename_is_finished_by_"
    "running_again makes it portably"))
def test_a_rename_that_stops_prints_nothing_and_says_how_to_finish(fx):
    # The folder moves last (TCW-114 Design 5.8), so a stop leaves the item
    # where it was: nothing is printed on stdout, and the message says to run
    # the same command again.
    slug = new(fx, "Target")
    child = new(fx, "Child", "--parent", slug)
    folder = fx / "docs" / "work" / child.split("/", 1)[1]
    folder.chmod(0o555)
    (folder / ITEM_STATE).chmod(0o444)
    try:
        result = run(fx, "work", "rename", slug, "moved")
    finally:
        folder.chmod(0o755)
        (folder / ITEM_STATE).chmod(0o644)
    assert (result.code, result.out) == (1, ""), result
    assert "the folder is still at" in result.err, result.err
    assert "run the same command again to finish the move: tcw work rename" in \
        result.err, result.err
    assert (fx / "docs" / "work" / slug.split("/", 1)[1]).is_dir()


# -- Jira mode, in-process (plan choice 1) ------------------------------------------


@pytest.fixture
def jira_fx(tmp_path, fake, monkeypatch, capsys):  # noqa: F811
    from tests.work.projects import make_project
    root = make_project(tmp_path, "fx", config=jira_config("fx"))

    def call(*argv: str, stdin: str = "") -> Result:
        monkeypatch.chdir(root)
        monkeypatch.setattr(sys, "stdin", io.StringIO(stdin))
        try:
            code = main(list(argv))
        except SystemExit as stop:
            code = stop.code
        captured = capsys.readouterr()
        return Result(code, captured.out, captured.err)
    call.root = root
    return call


def stub_item(folder: str, **fields) -> Item:
    values = dict(slug=Slug("fx", folder), title="A thing", stage="spec",
                  created=date(2026, 10, 1), priority=None, effort=None,
                  complexity=None, tags=(), assignee=None, parent=None,
                  blocked_by=(), untracked=("EXT-4",))
    values.update(fields)
    return Item(**values)


def test_a_key_names_an_item(jira_fx, monkeypatch):
    monkeypatch.setattr(JiraBackend, "lookup",
                        lambda self, key: "TCW-9-a-thing" if key == "TCW-9" else None)
    monkeypatch.setattr(JiraBackend, "read", lambda self, folder: stub_item(folder))
    monkeypatch.setattr(JiraBackend, "read_request", lambda self, folder: None)
    monkeypatch.setattr(JiraBackend, "read_comments", lambda self, folder, limit=None: [])
    shown = jira_fx("work", "show", "TCW-9")
    assert shown.code == 0, shown
    slugs = re.findall(r"(?<![\w/.])[\w.]+/TCW-9-a-thing\b", shown.out)
    assert slugs and set(slugs) == {"fx.work/TCW-9-a-thing"}
    data = json.loads(jira_fx("work", "show", "TCW-9", "--json").out)
    assert data["item"]["priority"] is None and data["item"]["untracked"] == ["EXT-4"]
    assert jira_fx("work", "show", "TCW-10").code == 4


def test_a_refused_create_prints_the_key_it_left(jira_fx, monkeypatch):
    def create(self, *args, **kwargs):
        raise Refused("created TCW-11, but stopped", name="TCW-11")
    monkeypatch.setattr(JiraBackend, "create", create)
    result = jira_fx("work", "new", "x")
    assert (result.code, result.out) == (3, "TCW-11\n")


def test_a_late_backend_error_prints_the_slug(jira_fx, monkeypatch):
    def create(self, *args, **kwargs):
        raise BackendError("made the folder, then failed", name="fx.work/2026-10-02-x")
    monkeypatch.setattr(JiraBackend, "create", create)
    result = jira_fx("work", "new", "x")
    assert (result.code, result.out) == (1, "fx.work/2026-10-02-x\n")


def test_an_early_failure_prints_nothing(jira_fx, monkeypatch):
    def create(self, *args, **kwargs):
        raise BackendError("failed before anything was made")
    monkeypatch.setattr(JiraBackend, "create", create)
    result = jira_fx("work", "new", "x")
    assert (result.code, result.out) == (1, "")


def test_jira_unreachable_and_the_inbox(jira_fx, monkeypatch):
    from tcw.errors import Unreachable

    def down(self, query):
        raise Unreachable("Jira did not answer")
    monkeypatch.setattr(JiraBackend, "list", down)
    assert jira_fx("work", "list").code == 5
    assert jira_fx("work", "new", "x", "--stage", "inbox").code == 2


def test_tickets_list_prints_keys_only(jira_fx, fake):  # noqa: F811
    fake.ticket("Waiting")
    result = jira_fx("work", "tickets", "list")
    assert result.code == 0, result
    assert result.lines and all(re.fullmatch(r"TCW-\d+", l) for l in result.lines)


# -- AC 12: across projects -------------------------------------------------------


@pytest.fixture
def graph(tmp_path, fake):  # noqa: F811
    """`fx` with a present child `other`, a parent `up` that passes no axis,
    and a declared child `absent` not here."""
    roots = {}
    for name in ("fx", "other", "up"):
        roots[name] = tmp_path / name
        roots[name].mkdir()
        ok(roots[name], "project", "new", "--id", name)
    document = yaml.safe_load((roots["fx"] / ".tcw/tcw-config.yaml").read_text())
    document["parents"] = [{"id": "up", "inherit": "none"}]
    document["children"] = ["other", "absent"]
    write_config(roots["fx"], yaml.safe_dump(document))
    write_manifest(roots["fx"], {"other": "../other", "absent": "../absent", "up": "../up"})
    for name in ("other", "up"):
        path = config_file(roots[name])
        child = yaml.safe_load(path.read_text())
        if name == "other":
            child["parents"] = ["fx"]
        write_config_file(path, yaml.safe_dump(child))
        if name == "other":
            write_manifest(roots[name], {"fx": "../fx"})
    return roots


def test_another_projects_item_reads_but_does_not_write(graph):
    item = new(graph["other"], "Theirs")
    assert ok(graph["fx"], "work", "show", item).code == 0
    advanced = run(graph["fx"], "work", "advance", item)
    assert advanced.code == 3 and "other" in advanced.err


def test_naming_projects_that_are_not_here(graph):
    assert run(graph["fx"], "work", "show", "ghost/x").code == 4
    absent = run(graph["fx"], "work", "show", "absent.work/x")
    # TCW-107 Design 6.2: where its manifest entry places it.
    assert absent.code == 5 and "project 'absent' is not on this machine" in absent.err
    # TCW-108 AC 36: the folder the entry was resolved to, not its text.
    assert f"places it at {Path((graph['fx'].parent / 'absent').resolve()).as_posix()}" in absent.err


# -- AC 28: people in Jira mode ---------------------------------------------------


def test_people_by_name_in_text_and_by_id_in_json(jira_fx, fake, monkeypatch):  # noqa: F811
    fake.account("ada@example.test", "acct-ada", "Ada")
    fake.account("bo@example.test", "acct-bo", "Bo")
    from tcw.work.backend import Comment
    from datetime import datetime, timezone
    monkeypatch.setattr(JiraBackend, "lookup", lambda self, key: "TCW-9-a-thing")
    monkeypatch.setattr(JiraBackend, "read",
                        lambda self, folder: stub_item(folder, assignee="acct-ada"))
    monkeypatch.setattr(JiraBackend, "read_request", lambda self, folder: None)
    monkeypatch.setattr(JiraBackend, "read_comments", lambda self, folder, limit=None: [
        Comment(at=datetime(2026, 10, 2, tzinfo=timezone.utc), author="acct-bo",
                text="hello")])
    text = jira_fx("work", "show", "TCW-9")
    assert text.code == 0, text
    assert "Ada" in text.out and "Bo" in text.out
    data = jira_fx("work", "show", "TCW-9", "--json").out
    assert "acct-ada" in data and "acct-bo" in data
    assert "Ada" not in data
    # A comment's author has the name beside the ID, not in its place (TCW-270).
    [comment] = json.loads(data)["comments"]
    assert (comment["author"], comment["author-name"]) == ("acct-bo", "Bo")


# -- review fix C5: every command in a project (Design 10; AC 8, 9, 20) ----------
#
# Each case runs one command in a project and checks three things: its exit
# code, its stdout exactly (or, where the text is long, a check on it), and
# that stderr names exactly the files that changed (`written`). On success no
# stderr line may look like an error line (Design 1.3).

ERROR_SHAPE = re.compile(r"^tcw [a-z][a-z -]*: ")


def checked(root: Path, *argv: str, out, stdin: str = "", code: int = 0) -> Result:
    result = written(root, *argv, stdin=stdin, code=code)
    if callable(out):
        assert out(result.out), (argv, result)
    else:
        assert result.out == out, (argv, result)
    if code == 0:
        assert not [l for l in result.err.splitlines() if ERROR_SHAPE.match(l)], \
            (argv, result.err)
    return result


def test_the_reading_commands_in_a_project(fx):
    configure(fx, tags=["a", "b"])
    slug = new(fx, "A b", stdin="Need X\n")
    folder = slug.split("/", 1)[1]
    ok(fx, "taxonomy", "add", "Widget", stdin="small\n")
    ok(fx, "capabilities", "add", "ns/do-a-thing")
    work = fx / "docs" / "work"

    def is_path(expected: Path):
        return lambda out: (out.endswith("\n") and out.count("\n") == 1
                            and Path(out[:-1]).is_absolute()
                            and Path(out[:-1]).samefile(expected))

    checked(fx, "work", "list", out=slug + "\n")
    checked(fx, "work", "show", slug,
            out=lambda o: o.startswith(f"full-id: {slug}\nowner: fx\ntitle: A b\n")
            and "Need X" in o)
    checked(fx, "work", "path", out=is_path(work))
    checked(fx, "work", "path", slug, out=is_path(work / folder))
    checked(fx, "work", "lifecycle", out=lambda o: o.startswith("inbox"))
    checked(fx, "work", "stage", "prompt", "spec", slug, out=lambda o: len(o) > 100)
    checked(fx, "work", "procedure", "audit-backlog", out=lambda o: len(o) > 100)
    checked(fx, "work", "tags", "list", out="a\nb\n")
    docs = checked(fx, "work", "docs", out="")
    assert "agent guide" in docs.err
    checked(fx, "project", "list", out="fx\n")
    checked(fx, "taxonomy", "list", out="fx.taxonomy/widget\n")
    checked(fx, "taxonomy", "show", "widget",
            out=lambda o: o.startswith("full-id: fx.taxonomy/widget\nowner: fx\nname: Widget\n")
            and "small" in o)
    checked(fx, "taxonomy", "search", "small", out="fx.taxonomy/widget\n")
    checked(fx, "taxonomy", "path", out=is_path(fx / "docs" / "taxonomy"))
    checked(fx, "capabilities", "list", out="fx.capabilities/ns/do-a-thing\n")
    checked(fx, "capabilities", "show", "ns/do-a-thing",
            out=lambda o: "fx.capabilities/ns/do-a-thing" in o)
    checked(fx, "capabilities", "search", "thing", out="fx.capabilities/ns/do-a-thing\n")
    checked(fx, "capabilities", "path", out=is_path(fx / "docs" / "capabilities"))
    checked(fx, "capabilities", "drift", out="")
    checked(fx, "validate", out="")


def test_the_writing_work_commands_in_a_project(fx):
    configure(fx, tags=["a"])
    slug, days = days_across(lambda: new(fx, "A b"))
    day = slug.split("/", 1)[1][:10]          # a rename keeps the day
    assert day in days, (slug, days)
    renamed = checked(fx, "work", "rename", slug, "other",
                      out=f"{slug} -> fx.work/{day}-other\n")
    assert any(MOVED.match(l) for l in renamed.err.splitlines()), renamed.err
    slug = f"fx.work/{day}-other"
    checked(fx, "work", "discard", slug, "--reason", "r", out="discarded\n")

    added = checked(fx, "work", "tags", "add", "c", out="")
    assert added.err == "wrote .tcw/tcw-config.yaml\n", added.err
    assert checked(fx, "work", "tags", "add", "c", out="").err == ""
    removed = checked(fx, "work", "tags", "rm", "c", out="")
    assert removed.err == "wrote .tcw/tcw-config.yaml\n", removed.err


def test_the_identity_flags_in_a_project(fx, monkeypatch):
    """`--mine` and `--assign-me` with `user.name` in the local file (TCW-72)."""
    monkeypatch.delenv("TCW_NO_PERSONAL_CONFIG")
    write_local_config(fx, "user:\n  name: Brian\n")
    made, days = days_across(lambda: checked(
        fx, "work", "new", "Mine", "--assign-me",
        out=lambda o: re.fullmatch(rf"fx.work/{DAY.pattern}-mine\n", o)))
    mine = made.out.strip()
    assert mine.split("/", 1)[1][:10] in days, (mine, days)
    new(fx, "Theirs", "--assignee", "brian")
    later = new(fx, "Later")
    checked(fx, "work", "list", "--mine", out=mine + "\n")
    checked(fx, "work", "edit", later, "--assign-me", out="")
    assert sorted(ok(fx, "work", "list", "--mine").lines) == sorted([mine, later])
    for argv in (["list", "--mine"], ["new", "X", "--assign-me"],
                 ["edit", later, "--assign-me"]):
        refused = written(fx, "work", *argv, "--assignee", "x", code=2)
        assert refused.out == "" and "--assignee" in refused.err, refused


def test_config_show_in_a_project(fx):
    """Its text is the merged configuration, which reads back as YAML to the
    loader's values; it writes nothing (TCW-72 Design 8)."""
    from tcw.config import load_config
    expected = load_config(fx).values
    checked(fx, "project", "config", out=lambda o: yaml.safe_load(o) == expected)
    checked(fx, "project", "config", "--origin",
            out=lambda o: yaml.safe_load(o) == expected)


def test_tags_rm_of_an_unregistered_tag_is_not_found(fx):
    """Review fix C2: exit 4 naming each tag that is not registered, and the
    whole call refused: a registered tag given with it stays."""
    configure(fx, tags=["a"])
    result = checked(fx, "work", "tags", "rm", "a", "zzz", out="", code=4)
    assert result.err.startswith("tcw work tags rm: ") and "'zzz'" in result.err
    assert "'a'" not in result.err
    assert ok(fx, "work", "tags", "list").out == "a\n"


def test_the_writing_tree_commands_in_a_project(tmp_path, fx):
    up = tmp_path / "up"
    up.mkdir()
    ok(up, "project", "new", "--id", "up")
    ok(up, "taxonomy", "add", "Gear")
    ok(up, "capabilities", "add", "auth/login")
    document = yaml.safe_load((fx / ".tcw/tcw-config.yaml").read_text())
    document["parents"] = [{"id": "up", "inherit": ["taxonomy", "capabilities"]}]
    write_config(fx, yaml.safe_dump(document))
    write_manifest(fx, {"up": "../up"})

    checked(fx, "capabilities", "set", "auth/login", "--status", "Missing", out="")
    reset = checked(fx, "capabilities", "reset", "auth/login", out="")
    assert any(l.startswith("removed ") for l in reset.err.splitlines()), reset.err

    checked(fx, "capabilities", "add", "ns/gone", out="fx.capabilities/ns/gone\n")
    rm = checked(fx, "capabilities", "rm", "ns/gone", out="")
    assert any(l.startswith("removed ") for l in rm.err.splitlines()), rm.err


# -- Jira mode, through the real backend and the fake Jira (review fix C5) ----------


def jira_written(jira_fx, *argv: str, stdin: str = "") -> Result:
    """`written` for an in-process Jira-mode run."""
    root = jira_fx.root
    before = snapshot(root)
    result = jira_fx(*argv, stdin=stdin)
    assert result.code == 0, (argv, result)
    assert unnamed(before, snapshot(root), result.err) == (set(), set()), \
        (argv, result.err)
    return result


def test_jira_edit_comment_and_rename(jira_fx, fake):  # noqa: F811
    made = jira_written(jira_fx, "work", "new", "Jira thing")
    slug = made.out.strip()
    assert re.fullmatch(r"fx.work/TCW-\d+-jira-thing", slug), made
    key = slug.split("/", 1)[1].rsplit("-jira-thing", 1)[0]
    assert jira_written(jira_fx, "work", "edit", slug, "--tag", "ui").out == ""
    assert fake.tickets[key].labels == ["ui"]
    assert jira_written(jira_fx, "work", "comment", slug, stdin="hello\n").out == ""
    renamed = jira_written(jira_fx, "work", "rename", slug, "other")
    assert renamed.out == f"{slug} -> fx.work/{key}-other\n", renamed
    assert any(MOVED.match(l) for l in renamed.err.splitlines()), renamed.err


def test_jira_tickets_adopt(jira_fx, fake):  # noqa: F811
    key = fake.ticket("Fix the login").key
    adopted = jira_written(jira_fx, "work", "tickets", "adopt", key)
    assert adopted.out == f"fx.work/{key}-fix-the-login\n", adopted


def test_jira_identity_flags(jira_fx, fake):  # noqa: F811
    """In Jira mode the identity is the credentials' account (TCW-72)."""
    mine = jira_written(jira_fx, "work", "new", "Mine", "--assign-me").out.strip()
    key = mine.split("/", 1)[1].rsplit("-mine", 1)[0]
    assert fake.tickets[key].assignee == ME
    later = jira_written(jira_fx, "work", "new", "Later").out.strip()
    later_key = later.split("/", 1)[1].rsplit("-later", 1)[0]
    assert fake.tickets[later_key].assignee is None
    listed = jira_fx("work", "list", "--mine")
    assert (listed.code, listed.out) == (0, mine + "\n"), listed
    assert jira_written(jira_fx, "work", "edit", later, "--assign-me").out == ""
    assert fake.tickets[later_key].assignee == ME


# -- TCW-142: an argument a command does not take ------------------------------------
#
# argparse hands a command's leftover arguments back up to the root, which used
# to report them with its own usage and the prefix `tcw:`. The command that
# received them reports them now. Each test also asserts that the root's report
# is absent, so it cannot pass by matching the old message.

ROOT_USAGE = "usage: tcw [-h] [--version]"


def _usage_error(argv: list[str], capsys) -> list[str]:
    """Parse `argv` in process; return standard error's lines after the exit 2."""
    with pytest.raises(SystemExit) as raised:
        build_parser().parse_args(argv)
    captured = capsys.readouterr()
    assert raised.value.code == 2, (argv, captured)
    assert captured.out == "", (argv, captured)
    return captured.err.splitlines()


def test_an_extra_argument_is_reported_with_the_commands_own_usage(tmp_path):
    result = run(tmp_path, "project", "info", "core")
    assert (result.code, result.out) == (2, ""), result
    assert result.err.splitlines() == [
        "usage: tcw project info [-h] [--json]",
        "tcw project info: error: unrecognized arguments: core",
    ], result.err
    assert "tcw: error" not in result.err and ROOT_USAGE not in result.err


@pytest.mark.parametrize("name", sorted(leaf_commands(build_parser())))
def test_every_command_reports_an_unknown_option_with_its_own_usage(name, capsys):
    # An option, not a word: nine commands have a positional argument that
    # would take one more word (TCW-142 spec, Notes).
    err = _usage_error(ROWS[name][0] + ["--tcw-not-an-option"], capsys)
    assert err[0].startswith(f"usage: tcw {name} "), err
    assert err[-1] == f"tcw {name}: error: unrecognized arguments: --tcw-not-an-option", err
    assert not any(line.startswith("tcw: error") for line in err), err


def test_several_extra_arguments_are_reported_together(capsys):
    err = _usage_error(["work", "list", "extra1", "extra2"], capsys)
    assert err[0].startswith("usage: tcw work list "), err
    assert err[-1] == "tcw work list: error: unrecognized arguments: extra1 extra2", err


def test_an_unknown_option_before_the_command_is_still_the_roots(capsys):
    err = _usage_error(["--tcw-not-an-option", "work", "list"], capsys)
    assert err[0].startswith(ROOT_USAGE), err
    assert err[-1] == "tcw: error: unrecognized arguments: --tcw-not-an-option", err
