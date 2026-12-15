"""Writes to a store that shares a folder with another store of the family
are refused before anything changes (TCW-154).

Each fixture is two git repositories side by side, `par` and `chi`, as
`tests/test_store_addresses.py` makes them; `chi` is configured so that one
of its stores is a folder of `par`'s."""

from __future__ import annotations

import argparse
import io
import re
import sys
from pathlib import Path

import pytest
import yaml

from tcw.cli import build_parser
from tcw.store.fs import init
from tests.projectfiles import config_file, connect_projects, write_config_file
from tests.test_store_addresses import Result, set_location
from tests.work.projects import make_project

SHARED = "share a folder"


@pytest.fixture
def tcw(monkeypatch, capsys):
    """Run `tcw` in-process in `cwd`, with `stdin` as its standard input."""
    from tcw.cli import main

    def run(argv, cwd, stdin=""):
        monkeypatch.chdir(cwd)
        monkeypatch.setattr(sys, "stdin", io.StringIO(stdin))
        try:
            code = main(argv)
        except SystemExit as stop:
            code = stop.code if isinstance(stop.code, int) else 1
        captured = capsys.readouterr()
        return Result(code, captured.out, captured.err)
    return run


def snapshot(*roots: Path) -> dict[str, bytes]:
    """Every file under each root, `.git` excluded: path to bytes."""
    files = {}
    for root in roots:
        for path in sorted(root.rglob("*")):
            if ".git" in path.relative_to(root).parts or not path.is_file():
                continue
            files[str(path)] = path.read_bytes()
    return files


def _family(tmp_path: Path) -> tuple[Path, Path]:
    par = make_project(tmp_path, "par", config={})
    chi = make_project(tmp_path, "chi", config={})
    connect_projects(par, "children", "chi")
    connect_projects(chi, "parent", "par")
    init(["taxonomy", "capabilities"], par)
    init(["taxonomy", "capabilities"], chi)
    return par, chi


@pytest.fixture
def f_caps(tmp_path, tcw):
    """`chi`'s capabilities store is `par`'s folder; `par` holds `keep-me`;
    `chi` holds a term `t-one` and an item of its own, made first."""
    par, chi = _family(tmp_path)
    made = tcw(["capabilities", "add", "keep-me", "Keep me"], par)
    assert made.code == 0, made.err
    made = tcw(["taxonomy", "add", "T one"], chi)
    assert made.code == 0, made.err
    made = tcw(["work", "new", "Chi item"], chi)
    assert made.code == 0, made.err
    chi_item = made.out.strip().splitlines()[-1].split("/", 1)[1]
    set_location(chi, "capabilities", "tcw://par.capabilities.path/")
    return par, chi, chi_item


@pytest.fixture
def f_work(tmp_path, tcw):
    """`chi`'s work store is `par`'s folder; `par` holds one item."""
    par, chi = _family(tmp_path)
    made = tcw(["work", "new", "Par item"], par)
    assert made.code == 0, made.err
    item = made.out.strip().splitlines()[-1].split("/", 1)[1]
    set_location(chi, "work", "../par/docs/work")
    return par, chi, item


def _refused(result, before: dict, after: dict) -> None:
    assert result.code == 3, (result.code, result.out, result.err)
    assert result.out == ""
    assert "Traceback" not in result.err
    assert SHARED in result.err, result.err
    assert "nothing was changed" in result.err
    assert after == before


# -- AC 1, 2: the reproduction ----------------------------------------------------------


def _says_chi_is_the_cause(err: str, par: Path, chi: Path) -> None:
    folder = str((par / "docs" / "capabilities").resolve())
    assert err.count(folder) == 2, err
    assert ("the overlap comes from 'capabilities.path: tcw://par.capabilities.path/' "
            f"in the configuration of project 'chi' ({chi.resolve() / '.tcw' / 'tcw-config.yaml'})"
            in err), err


def test_ac1_add_in_the_child_is_refused_and_writes_nothing(tcw, f_caps):
    par, chi, _ = f_caps
    before = snapshot(par, chi)
    found = tcw(["capabilities", "add", "do-thing", "Do thing"], chi)
    _refused(found, before, snapshot(par, chi))
    assert len(found.err.splitlines()) == 1, found.err
    assert found.err.startswith(
        "tcw capabilities add: the capabilities store of project 'chi' ("), found.err
    assert "is the same folder as the capabilities store of project 'par'" in found.err
    _says_chi_is_the_cause(found.err, par, chi)
    assert not (par / "docs" / "capabilities" / "do-thing").exists()


def test_ac2_rm_in_the_child_leaves_the_parents_record(tcw, f_caps):
    par, chi, _ = f_caps
    before = snapshot(par, chi)
    found = tcw(["capabilities", "rm", "keep-me"], chi)
    _refused(found, before, snapshot(par, chi))
    _says_chi_is_the_cause(found.err, par, chi)
    assert (par / "docs" / "capabilities" / "keep-me").is_dir()


# -- AC 3: every command that writes the capabilities store -----------------------------

CAPABILITY_WRITERS = {
    "capabilities add": ["capabilities", "add", "do-thing", "Do thing"],
    "capabilities rm": ["capabilities", "rm", "keep-me"],
    "capabilities set": ["capabilities", "set", "keep-me", "--status", "Supported"],
    "capabilities reset": ["capabilities", "reset", "keep-me"],
    "capabilities rename": ["capabilities", "rename", "keep-me", "kept"],
    "capabilities move": ["capabilities", "move", "keep-me", "--into", "moved"],
    "taxonomy rename": ["taxonomy", "rename", "t-one", "t-two"],
    "taxonomy move": ["taxonomy", "move", "t-one", "--top"],
    "work rename": ["work", "rename", "{chi_item}", "renamed"],
    "work move": ["work", "move", "{chi_item}", "--top"],
    "project convert-records": ["project", "convert-records", "--to", "front-matter"],
}


@pytest.mark.parametrize("words", sorted(CAPABILITY_WRITERS))
def test_ac3_every_capabilities_writer_is_refused(tcw, f_caps, words):
    par, chi, chi_item = f_caps
    argv = [a.format(chi_item=chi_item) for a in CAPABILITY_WRITERS[words]]
    before = snapshot(par, chi)
    found = tcw(argv, chi)
    _refused(found, before, snapshot(par, chi))


def test_ac3_the_parametrization_covers_every_capabilities_writer():
    declared = {" ".join(words) for words, parser in leaf_commands()
                if "capabilities" in (parser.get_default("stores_written") or ())}
    assert declared == set(CAPABILITY_WRITERS)


# -- AC 4: every command that writes the work store -------------------------------------


@pytest.mark.parametrize("argv", [
    ["work", "new", "x"],
    ["work", "edit", "{item}", "--priority", "high"],
    ["work", "advance", "{item}"],
    ["work", "discard", "{item}", "--reason", "not needed"],
    ["work", "comment", "{item}"],
    ["work", "rename", "{item}", "renamed"],
], ids=lambda argv: " ".join(argv[:2]))
def test_ac4_every_work_writer_is_refused(tcw, f_work, argv):
    par, chi, item = f_work
    before = snapshot(par, chi)
    found = tcw([a.format(item=item) for a in argv], chi, stdin="A comment.\n")
    _refused(found, before, snapshot(par, chi))
    assert "the work store of project 'chi'" in found.err
    assert ("the overlap comes from 'work.path: ../par/docs/work' in the "
            "configuration of project 'chi'") in found.err


# -- AC 5: a store the command does not write does not refuse it ------------------------


def test_ac5_writes_to_an_unshared_store_go_ahead(tcw, f_caps):
    _, chi, _ = f_caps
    assert tcw(["work", "new", "x"], chi).code == 0
    assert tcw(["taxonomy", "add", "T new"], chi).code == 0


# -- AC 6: the side pointed into is refused too, naming the other's configuration -------


def test_ac6_the_parent_is_refused_and_told_to_fix_the_child(tcw, f_caps):
    par, chi, _ = f_caps
    before = snapshot(par, chi)
    found = tcw(["capabilities", "add", "other", "Other"], par)
    _refused(found, before, snapshot(par, chi))
    assert found.err.index("the capabilities store of project 'par'") < \
        found.err.index("project 'chi'"), found.err
    assert "in the configuration of project 'chi'" in found.err
    path = config_file(par)
    document = yaml.safe_load(path.read_text())
    del document["children"]
    write_config_file(path, yaml.safe_dump(document, sort_keys=False))
    found = tcw(["capabilities", "add", "other", "Other"], par)
    assert found.code == 0, found.err


# -- AC 7, 8: reads and dry runs are untouched ------------------------------------------


@pytest.mark.parametrize("argv", [
    ["capabilities", "list"], ["capabilities", "show", "keep-me"],
    ["capabilities", "path"], ["capabilities", "search", "keep"],
    ["capabilities", "drift"], ["work", "list"], ["taxonomy", "list"],
    ["validate"],
], ids=" ".join)
def test_ac7_reads_answer_as_without_the_check(tcw, f_caps, monkeypatch, argv):
    _, chi, _ = f_caps
    checked = tcw(argv, chi)
    with monkeypatch.context() as patch:
        patch.setattr("tcw.ownership.refuse_shared_store", lambda *a, **k: None)
        unchecked = tcw(argv, chi)
    assert (checked.code, checked.out, checked.err) == \
        (unchecked.code, unchecked.out, unchecked.err)


def test_ac7_validate_reports_the_shared_folder_as_before(tcw, f_caps):
    par, chi, _ = f_caps
    checked = tcw(["validate"], chi)
    folder = (par / "docs" / "capabilities").resolve()
    assert checked.code == 1
    assert (f"error: .tcw/tcw-config.yaml: the capabilities store of project 'chi' "
            f"({folder}) is the same folder as the capabilities store of project "
            f"'par' ({folder}); stores never nest or share a folder") in checked.out


@pytest.mark.parametrize("argv", [
    ["work", "advance", "{chi_item}", "--dry-run"],
    ["project", "convert-records", "--dry-run"],
], ids=lambda argv: " ".join(argv[:2]))
def test_ac8_a_dry_run_is_not_refused(tcw, f_caps, argv):
    _, chi, chi_item = f_caps
    found = tcw([a.format(chi_item=chi_item) for a in argv], chi)
    assert SHARED not in found.err, found.err


# -- AC 13: one project's own stores nest -----------------------------------------------


@pytest.mark.parametrize("argv", [["capabilities", "add", "x", "X"],
                                  ["taxonomy", "add", "T"]], ids=" ".join)
def test_ac13_a_projects_own_nesting_stores_are_refused(tcw, tmp_path, argv):
    app = make_project(tmp_path, "app", config={})
    init(["capabilities"], app)
    (app / "docs" / "capabilities" / "terms").mkdir()
    set_location(app, "taxonomy", "docs/capabilities/terms")
    before = snapshot(app)
    found = tcw(argv, app)
    _refused(found, before, snapshot(app))
    assert "both stores belong to project 'app'" in found.err
    assert "'taxonomy.path'" in found.err and "'capabilities.path'" in found.err
    assert str(app.resolve() / ".tcw" / "tcw-config.yaml") in found.err


# -- AC 18: neither side alone is the cause ---------------------------------------------


def test_ac18_two_projects_pointing_at_one_folder_name_both_configurations(tcw, tmp_path):
    a = make_project(tmp_path, "a", config={})
    b = make_project(tmp_path, "b", config={})
    connect_projects(a, "children", "b")
    connect_projects(b, "parent", "a")
    (tmp_path / "shared").mkdir()
    set_location(a, "capabilities", "../shared")
    set_location(b, "capabilities", "../shared")
    before = snapshot(a, b, tmp_path / "shared")
    found = tcw(["capabilities", "add", "x", "X"], a)
    _refused(found, before, snapshot(a, b, tmp_path / "shared"))
    assert str(a.resolve() / ".tcw" / "tcw-config.yaml") in found.err
    assert str(b.resolve() / ".tcw" / "tcw-config.yaml") in found.err


# -- AC 14, 15: setups that stay allowed ------------------------------------------------


def test_ac14_a_work_store_beside_the_workspaces_own_is_written(tcw, tmp_path):
    workspace = make_project(tmp_path, "workspace", config={})
    (workspace / "docs" / "app" / "work").mkdir(parents=True)
    app = make_project(tmp_path, "app", config={})
    connect_projects(app, "parent", "workspace", inherit="none")
    set_location(app, "work", "tcw://workspace.path/docs/app/work")
    assert tcw(["work", "new", "x"], app).code == 0
    assert tcw(["work", "new", "y"], workspace).code == 0


def test_ac15_a_parent_not_on_this_machine_does_not_refuse(tcw, tmp_path):
    chi = make_project(tmp_path, "chi", config={})
    init(["capabilities"], chi)
    connect_projects(chi, "parent", "par")
    found = tcw(["capabilities", "add", "x", "X"], chi)
    assert SHARED not in found.err, found.err


# -- the parser: every leaf declares the stores it writes (AC 9, 10) --------------------

ABSENT = object()

# Commands whose `Writes:` line is not `nothing` but that write no store: the
# configuration (how a shared folder is fixed), a clone, a 3.x project, or the
# web viewer, which is checked per route.
NOT_STORE_WRITES = {"work tags add", "work tags rm", "project new", "project provision",
                    "migrate", "serve"}


def leaf_commands():
    """`(words, parser)` for every leaf command of `tcw`."""
    yield from leaf_commands_of(build_parser())


def leaf_commands_of(top):
    """`(words, parser)` for every leaf command under the parser `top`."""
    def walk(parser, words):
        subs = [a for a in parser._actions if isinstance(a, argparse._SubParsersAction)]
        if not subs:
            yield words, parser
            return
        for action in subs:
            for name, child in action.choices.items():
                yield from walk(child, [*words, name])
    yield from walk(top, [])


def _writes(parser) -> str | None:
    found = re.search(r"Writes: (.*)", parser.description or "")
    return found.group(1) if found else None


def test_ac10_every_leaf_declares_the_stores_it_writes():
    problems = []
    for words, parser in leaf_commands():
        name = " ".join(words)
        declared = parser.get_default("stores_written")
        if parser._defaults.get("stores_written", ABSENT) is ABSENT:
            problems.append(f"{name}: no stores_written")
            continue
        assert isinstance(declared, tuple), name
        assert set(declared) <= {"taxonomy", "capabilities", "work"}, name
        writes = _writes(parser)
        if writes == "nothing" and declared:
            problems.append(f"{name}: writes nothing but declares {declared}")
        if writes != "nothing" and not declared and name not in NOT_STORE_WRITES:
            problems.append(f"{name}: writes {writes!r} but declares no store")
    assert problems == []


@pytest.mark.parametrize("argv", [
    ["validate"], ["taxonomy", "list"], ["capabilities", "list"], ["capabilities", "path"],
    ["work", "list"], ["work", "lifecycle"], ["work", "docs"], ["work", "tags", "list"],
    ["project", "list"], ["project", "info"], ["project", "path"], ["project", "config"],
], ids=" ".join)
def test_ac9_a_command_that_writes_nothing_never_calls_the_check(tcw, tmp_path,
                                                                 monkeypatch, argv):
    app = make_project(tmp_path, "app", config={})
    init(["taxonomy", "capabilities"], app)

    def fail(*args, **kwargs):
        pytest.fail(f"tcw {' '.join(argv)} called the shared-store check")
    monkeypatch.setattr("tcw.ownership.refuse_shared_store", fail)
    tcw(argv, app)


# -- the store layer's check (AC 17, 19) ------------------------------------------------


def _declaring_nothing(monkeypatch, words: list[str]) -> None:
    """Make the leaf command `words` declare `stores_written=()`, as a
    command whose declaration leaves out its store would."""
    import tcw.cli
    real = tcw.cli.build_parser

    def build():
        parser = real()
        for found, leaf in leaf_commands_of(parser):
            if found == words:
                leaf.set_defaults(stores_written=())
        return parser
    monkeypatch.setattr(tcw.cli, "build_parser", build)


def test_ac17_a_wrong_declaration_is_still_refused_by_the_store_layer(tcw, f_caps,
                                                                       monkeypatch):
    par, chi, _ = f_caps
    _declaring_nothing(monkeypatch, ["capabilities", "add"])
    before = snapshot(par, chi)
    found = tcw(["capabilities", "add", "do-thing", "Do thing"], chi)
    _refused(found, before, snapshot(par, chi))
    assert found.err.startswith(
        "tcw capabilities add: the capabilities store of project 'chi' ("), found.err
    _says_chi_is_the_cause(found.err, par, chi)


@pytest.mark.parametrize("words", [["capabilities", "rm"], ["capabilities", "set"]])
def test_ac17_a_wrong_declaration_on_a_change_is_refused_before_it(tcw, f_caps,
                                                                  monkeypatch, words):
    par, chi, _ = f_caps
    _declaring_nothing(monkeypatch, words)
    argv = CAPABILITY_WRITERS[" ".join(words)]
    before = snapshot(par, chi)
    _refused(tcw(argv, chi), before, snapshot(par, chi))


def test_ac17_a_wrong_declaration_on_work_new_is_refused(tcw, f_work, monkeypatch):
    par, chi, _ = f_work
    _declaring_nothing(monkeypatch, ["work", "new"])
    before = snapshot(par, chi)
    found = tcw(["work", "new", "x"], chi)
    _refused(found, before, snapshot(par, chi))
    assert "the work store of project 'chi'" in found.err


def test_ac17_the_store_layer_makes_no_second_scan(tcw, f_caps, monkeypatch):
    from tcw import ownership
    par, chi, _ = f_caps
    path = config_file(par)
    document = yaml.safe_load(path.read_text())
    del document["children"]
    write_config_file(path, yaml.safe_dump(document, sort_keys=False))
    real = ownership.shared_stores
    calls = []

    def counted(*args, **kwargs):
        calls.append(args)
        return real(*args, **kwargs)
    monkeypatch.setattr(ownership, "shared_stores", counted)
    found = tcw(["capabilities", "add", "other", "Other"], par)
    assert found.code == 0, found.err
    assert len(calls) == 1


def test_ac17_a_direct_python_write_meets_the_check(f_caps):
    from tcw.errors import Refused
    from tcw.store.fs import FsCapabilitiesStore
    par, chi, _ = f_caps
    before = snapshot(par, chi)
    store = FsCapabilitiesStore.open(chi)
    with pytest.raises(Refused, match=SHARED):
        store.add("do-thing", "Do thing")
    assert snapshot(par, chi) == before


def test_ac19_only_tcw_migrate_may_exempt_a_write():
    import tcw as package_module
    package = Path(package_module.__file__).parent
    found = []
    for path in sorted(package.rglob("*.py")):
        text = path.read_text(encoding="utf-8")
        for call in re.finditer(r"(?<!def )require_clear\(([^()]*(?:\([^()]*\))?[^()]*)\)", text):
            if "exempt=" not in call.group(1):
                continue
            inside = path.relative_to(package).parts[0] == "migrate"
            if not inside or 'exempt="migrate"' not in call.group(1):
                found.append(f"{path.relative_to(package)}: {call.group(0)}")
    assert found == []


def test_ac19_no_other_exemption_is_accepted(tmp_path):
    from tcw.ownership import require_clear
    with pytest.raises(ValueError, match="'migrate'"):
        require_clear(tmp_path, "work", exempt="other")
    require_clear(tmp_path, "work", exempt="migrate")


@pytest.mark.parametrize("words", [["capabilities", "rename"], ["taxonomy", "rename"],
                                   ["work", "rename"], ["project", "convert-records"]])
def test_ac17_a_writer_around_the_store_methods_is_still_refused(tcw, f_caps, monkeypatch,
                                                                 words):
    """Renames and the record conversion write around the stores' methods,
    so each makes the store layer's check itself."""
    par, chi, chi_item = f_caps
    _declaring_nothing(monkeypatch, words)
    argv = [a.format(chi_item=chi_item) for a in CAPABILITY_WRITERS[" ".join(words)]]
    before = snapshot(par, chi)
    _refused(tcw(argv, chi), before, snapshot(par, chi))
