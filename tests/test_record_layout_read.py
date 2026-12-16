"""Reading terms and capabilities kept as front matter (TCW-183 Design 2.4,
2.6, 3.2, 3.3, 4.1; AC 5, 6, 7, 9 and 10, the reading halves).

The front-matter files here are written by hand (`tests/recordlayout.py`),
so these tests do not lean on the writer."""

from __future__ import annotations

import subprocess
from pathlib import Path

import pytest

from tests.projectfiles import write_config
from tests.recordlayout import (DESCRIPTION, front_matter_text, layout_project,
                                running_ahead, write_record)  # noqa: F401  (fixture)
from tests.statefiles import CAPABILITY_STATE, TAXONOMY_STATE, write_state_data
from tests.test_tree_inheritance import (findings, home, inherits, listed,  # noqa: F401
                                         record, tcw)

CONVERT = "run 'tcw project convert-records'"


def _term(root, path, *, layout, description="", **fields):
    return write_record(root, "taxonomy", path, layout=layout, description=description,
                        **{"name": path.rpartition("/")[2].title(), "kind": "Vocabulary",
                           **fields})


def _cap(root, path, *, layout, description="", **fields):
    return write_record(root, "capabilities", path, layout=layout,
                        description=description,
                        **{"name": "X", "Status": "Missing", **fields})


def _broken(root: Path, path: str, text: str) -> Path:
    folder = root / "docs" / "taxonomy" / path
    folder.mkdir(parents=True)
    (folder / DESCRIPTION).write_text(text, encoding="utf-8")
    return folder / DESCRIPTION


def _unreadable_in_list(tcw, app, *, shown: list[str], file: Path, words: str):
    """`list` leaves the record out, names its file and the problem on
    standard error, lists the rest, and exits 1."""
    ran = tcw(app, "taxonomy", "list")
    assert ran.code == 1, ran
    assert ran.out.split() == shown, ran
    line = next((l for l in ran.err.splitlines() if words in l), None)
    assert line is not None, ran.err
    assert Path(file.relative_to(app)).as_posix() in line, line
    assert "Traceback" not in ran.err


# -- reading what was written by hand ----------------------------------------------------


def test_a_front_matter_project_lists_and_shows_its_records(tmp_path, tcw):
    app = layout_project(tmp_path, "app", layout="front-matter")
    _term(app, "invoice", layout="front-matter", description="An invoice.\n")
    _cap(app, "cli/x", layout="front-matter", description="Does X.\n")
    assert listed(tcw(app, "taxonomy", "list")) == ["app.taxonomy/invoice"]
    assert listed(tcw(app, "capabilities", "list")) == ["app.capabilities/cli/x"]
    term = record(tcw(app, "taxonomy", "show", "invoice", "--json"), "term")
    assert term["name"] == "Invoice"
    assert term["description"] == "An invoice.\n"
    shown = tcw(app, "taxonomy", "show", "invoice")
    assert "tcw-version" not in shown.out and "---" not in shown.out, shown


def test_the_state_file_layout_reads_as_before_with_the_key_set(tmp_path, tcw):
    app = layout_project(tmp_path, "app", layout="state-file")
    _term(app, "invoice", layout="state-file", description="An invoice.\n")
    term = record(tcw(app, "taxonomy", "show", "invoice", "--json"), "term")
    assert term["description"] == "An invoice.\n"


# -- AC 5: no front matter, or unclosed --------------------------------------------------


@pytest.mark.parametrize("text,words", [
    ("Only a description.\n", "has no front matter: its first line must be '---'"),
    ("---\nname: A\nkind: Vocabulary\n", "its front matter is not closed"),
], ids=["none", "unclosed"])
def test_ac5_a_description_with_no_front_matter_is_left_out_of_list(tmp_path, tcw, text,
                                                                    words):
    app = layout_project(tmp_path, "app", layout="front-matter")
    _term(app, "good", layout="front-matter")
    file = _broken(app, "bad", text)
    _unreadable_in_list(tcw, app, shown=["app.taxonomy/good"], file=file,
                        words=words)


# -- AC 6: versions ---------------------------------------------------------------------


@pytest.mark.parametrize("version_line,words", [
    ("tcw-version: 99.0.0\n", "newer than this TCW"),
    ("", "has no tcw-version"),
    ("tcw-version: 4\n", "must be a TCW version written as text"),
], ids=["newer", "missing", "not-text"])
def test_ac6_a_front_matter_version_problem_names_description_md(
        tmp_path, tcw, version_line, words):
    app = layout_project(tmp_path, "app", layout="front-matter")
    _term(app, "good", layout="front-matter")
    file = _broken(app, "bad", f"---\n{version_line}name: Bad\nkind: Vocabulary\n---\n")
    _unreadable_in_list(tcw, app, shown=["app.taxonomy/good"], file=file, words=words)
    shown = tcw(app, "taxonomy", "show", "bad")
    assert shown.code == 1 and words in shown.err, shown


# -- AC 7: the other layout, and half converted -----------------------------------------


def test_ac7_a_state_file_record_in_a_front_matter_project(tmp_path, tcw):
    app = layout_project(tmp_path, "app", layout="front-matter")
    folder = _term(app, "old", layout="state-file")
    _term(app, "old/inner", layout="front-matter")
    _unreadable_in_list(tcw, app, shown=["app.taxonomy/old/inner"],
                        file=folder / TAXONOMY_STATE,
                        words="this record is in the state-file layout, but the "
                              "project's record-layout is front-matter; " + CONVERT)


def test_ac7_a_front_matter_record_in_a_state_file_project(tmp_path, tcw):
    app = layout_project(tmp_path, "app", layout=None)
    folder = _term(app, "new", layout="front-matter")
    _term(app, "new/inner", layout="state-file")
    _unreadable_in_list(tcw, app, shown=["app.taxonomy/new/inner"],
                        file=folder / DESCRIPTION,
                        words="this record is in the front-matter layout, but the "
                              "project's record-layout is state-file; " + CONVERT)


@pytest.mark.parametrize("layout", ["state-file", "front-matter"])
def test_ac7_a_half_converted_record_is_reported_and_never_shown(tmp_path, tcw, layout):
    app = layout_project(tmp_path, "app", layout=layout)
    folder = _term(app, "half", layout="state-file")
    (folder / DESCRIPTION).write_text(
        front_matter_text({"name": "Half", "kind": "Vocabulary"}, "The body.\n"))
    _term(app, "half/inner", layout=layout)
    _unreadable_in_list(tcw, app, shown=["app.taxonomy/half/inner"], file=folder,
                        words="this record is half converted between layouts; " + CONVERT)
    shown = tcw(app, "taxonomy", "show", "half")
    assert shown.code == 1, shown
    assert "half converted" in shown.err
    assert "tcw-version" not in shown.out and "The body." not in shown.out


def test_ac7_capabilities_report_the_other_layout_too(tmp_path, tcw):
    app = layout_project(tmp_path, "app", layout="front-matter")
    folder = _cap(app, "cli/old", layout="state-file")
    ran = tcw(app, "capabilities", "list")
    assert ran.code == 1, ran
    assert Path((folder / CAPABILITY_STATE).relative_to(app)).as_posix() in ran.err, ran
    assert "this record is in the state-file layout" in ran.err


# -- AC 9: inheriting across layouts, the parent's stores in a third repository ---------


def _family(tmp_path: Path, *, parent_layout: str, child_layout: str) -> Path:
    """`core`'s stores sit in `core-stores`, a third repository (UC-4);
    `app` inherits from `core`. Returns `app`."""
    stores = tmp_path / "core-stores"
    (stores / "taxonomy").mkdir(parents=True)
    (stores / "capabilities").mkdir()
    subprocess.run(["git", "init", "-q", str(stores)], check=True)
    core = layout_project(tmp_path, "core", layout=parent_layout,
                          config="taxonomy:\n  path: ../core-stores/taxonomy\n"
                                 "capabilities:\n  path: ../core-stores/capabilities\n")
    write_record(core, "taxonomy", "invoice", layout=parent_layout,
                 store="../core-stores/taxonomy", description="An invoice.\n",
                 name="Invoice", kind="Vocabulary")
    write_record(core, "taxonomy", "paid", layout=parent_layout,
                 store="../core-stores/taxonomy", description="Paid.\n",
                 name="Paid", kind="Vocabulary")
    write_record(core, "capabilities", "cli/x", layout=parent_layout,
                 store="../core-stores/capabilities", description="Does X.\n",
                 name="X", Status="Missing")
    app = layout_project(tmp_path, "app", layout=child_layout)
    inherits(app, core)
    # app overrides one term's name and not its description, and another
    # term's description and none of its fields.
    _override(app, "invoice", layout=child_layout, fields={"name": "Bill"}, body=None)
    _override(app, "paid", layout=child_layout, fields={}, body="Settled.\n")
    return app


def _override(app: Path, path: str, *, layout: str, fields: dict, body: str | None):
    """An override at `path` holding only `fields` and, unless None, `body`.
    Under `front-matter`, no body is an empty one."""
    folder = app / "docs" / "taxonomy" / path
    folder.mkdir(parents=True)
    if layout == "front-matter":
        (folder / DESCRIPTION).write_text(front_matter_text(fields, body or ""))
        return
    write_state_data(folder / TAXONOMY_STATE, fields)
    if body is not None:
        (folder / DESCRIPTION).write_text(body)


def _seen(tcw, app) -> dict:
    shown = {}
    for ident in ("invoice", "paid"):
        term = record(tcw(app, "taxonomy", "show", ident, "--json"), "term")
        shown[ident] = (term["name"], term["kind"], term["description"], term["owner"])
    cap = record(tcw(app, "capabilities", "show", "core.capabilities/cli/x", "--json"),
                 "capability")
    shown["cli/x"] = (cap["name"], cap["status"], cap["body"], cap["owner"])
    return shown


@pytest.mark.parametrize("parent_layout,child_layout", [
    ("front-matter", "state-file"), ("state-file", "front-matter"),
    ("front-matter", "front-matter")])
def test_ac9_inheriting_across_layouts_reads_each_member_by_its_own(
        tmp_path, tcw, parent_layout, child_layout):
    baseline = _seen(tcw, _family(tmp_path / "base", parent_layout="state-file",
                                  child_layout="state-file"))
    assert baseline["invoice"][0] == "Bill"
    assert baseline["invoice"][2] == "An invoice.\n"
    assert baseline["paid"][2] == "Settled.\n"
    mixed = _seen(tcw, _family(tmp_path / "mixed", parent_layout=parent_layout,
                               child_layout=child_layout))
    assert mixed == baseline


# -- AC 10: an empty body ---------------------------------------------------------------


def test_ac10_an_override_with_an_empty_body_shows_the_parents_description(tmp_path, tcw):
    core = layout_project(tmp_path, "core", layout="front-matter")
    _term(core, "invoice", layout="front-matter", description="An invoice.\n")
    app = layout_project(tmp_path, "app", layout="front-matter")
    inherits(app, core)
    (app / "docs" / "taxonomy" / "invoice").mkdir(parents=True)
    (app / "docs" / "taxonomy" / "invoice" / DESCRIPTION).write_text(
        front_matter_text({"name": "Bill"}, ""))
    term = record(tcw(app, "taxonomy", "show", "invoice", "--json"), "term")
    assert term["name"] == "Bill"
    assert term["description"] == "An invoice.\n"


def test_ac10_an_orphaned_override_with_an_empty_body_is_not_incomplete(
        tmp_path, tcw, running_ahead):
    app = layout_project(tmp_path, "app", layout="front-matter")
    _term(app, "lone", layout="front-matter", description="")
    _cap(app, "cli/lone", layout="front-matter", description="")
    ran = tcw(app, "validate")
    assert not any("incomplete" in line for line in findings(ran)), findings(ran)


def test_ac10_the_state_file_layout_still_reports_a_missing_description(tmp_path, tcw):
    app = layout_project(tmp_path, "app", layout=None)
    _term(app, "lone", layout="state-file", description=None)
    ran = tcw(app, "validate")
    assert any("incomplete" in line and "description.md" in line
               for line in findings(ran)), findings(ran)


# -- Review round 1, F3: every reader counts the file's lines -----------------------------


@pytest.mark.parametrize("argv", [("taxonomy", "list"), ("taxonomy", "show", "bad"),
                                  ("taxonomy", "rm", "bad"),
                                  ("taxonomy", "rename", "bad", "worse")])
def test_a_yaml_error_names_the_line_in_description_md(tmp_path, tcw, running_ahead, argv):
    """Not only `tcw validate` (Design 3.3): the opening `---` is line 1, so
    an unclosed quote on the file's third line is reported there."""
    app = layout_project(tmp_path, "app", layout="front-matter")
    folder = app / "docs" / "taxonomy" / "bad"
    folder.mkdir(parents=True)
    (folder / DESCRIPTION).write_text(
        f"---\ntcw-version: {running_ahead}\nname: 'unclosed\n---\n\nBody.\n")
    ran = tcw(app, *argv)
    assert ran.code != 0, ran
    assert "line 3, column 7" in ran.err, ran
    assert "line 2, column 7" not in ran.err, ran
    assert "<unicode string>" not in ran.err, ran


def test_an_objects_problem_is_never_its_childs(tmp_path):
    """Review round 1, F4: a half-converted child's problem is recorded at the
    child's folder, whose parent is the parent's folder; asked for the
    parent's problem, the view must give the parent's own."""
    from types import SimpleNamespace

    from tcw.store.fs import _View
    root = tmp_path / "docs" / "taxonomy"
    member = SimpleNamespace(
        root=root,
        unreadable={root / "parent" / "child": "this record is half converted",
                    root / "parent" / DESCRIPTION: "newer than this TCW"},
        _record_file=lambda folder: folder / DESCRIPTION)
    view = SimpleNamespace(stores={"app": member})
    got = _View.unreadable_problem(view, "parent", "app")
    assert "newer than this TCW" in str(got) and "half converted" not in str(got), got
    child = _View.unreadable_problem(view, "parent/child", "app")
    assert "half converted" in str(child), child


@pytest.mark.parametrize("start", ["---\n", "\ufeff---\r\n"])
def test_front_matter_that_is_never_closed_says_so(tmp_path, tcw, running_ahead, start):
    """QA scenario 4: the first line is right, so the message must name the
    line that is missing, not ask for the one that is there."""
    app = layout_project(tmp_path, "app", layout="front-matter")
    folder = app / "docs" / "taxonomy" / "bad"
    folder.mkdir(parents=True)
    (folder / DESCRIPTION).write_text(
        f"{start}tcw-version: {running_ahead}\nname: Bad\n\nBody.\n", encoding="utf-8",
        newline="")
    ran = tcw(app, "taxonomy", "list")
    assert ran.code == 1, ran
    assert "front matter is not closed" in ran.err, ran
    assert "its first line must be" not in ran.err, ran


# -- The last review before release ------------------------------------------------------


@pytest.mark.parametrize("date", ["0000-00-00", "2024-02-30"])
@pytest.mark.parametrize("where", ["docs/taxonomy/alpha", "docs/taxonomy/group"])
def test_a_description_with_an_impossible_date_stops_nothing(tmp_path, tcw, date, where):
    """In a project that never set `record-layout`, a description may start
    with any YAML-like block: PyYAML raises a plain `ValueError` for an
    impossible date, which must not stop the store from listing."""
    app = layout_project(tmp_path, "app", layout=None)
    write_record(app, "taxonomy", "alpha", layout="state-file", description="Alpha.\n",
                 name="Alpha", kind="Vocabulary")
    write_record(app, "taxonomy", "group/inner", layout="state-file",
                 description="Inner.\n", name="Inner", kind="Vocabulary")
    (app / where / DESCRIPTION).write_text(f"---\ntitle: Alpha\ndate: {date}\n---\n\nText.\n")
    ran = tcw(app, "taxonomy", "list")
    assert ran.code == 0, ran
    assert ran.out.split() == ["app.taxonomy/alpha", "app.taxonomy/group/inner"], ran
    assert tcw(app, "taxonomy", "show", "alpha").code == 0
