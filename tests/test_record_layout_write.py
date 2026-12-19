"""Writing terms and capabilities as front matter (TCW-183 Design 2.3, 2.6,
4.2; AC 3, and AC 1's "same bytes as before" for the state-file layout)."""

from __future__ import annotations

from pathlib import Path

import pytest

from tcw.project_files import version_line
from tests.recordlayout import DESCRIPTION, layout_project, write_record
from tests.statefiles import CAPABILITY_STATE, STATE_OF
from tests.test_tree_inheritance import home, inherits, record, tcw  # noqa: F401

TRICKY = "\r\nA body with Windows endings,\r\n\r\na leading blank line and no final newline"


def _files(folder: Path) -> list[str]:
    return sorted(p.name for p in folder.iterdir())


def _assert_one_record_file(folder: Path) -> str:
    """The folder holds `description.md` alone; its text."""
    assert _files(folder) == [DESCRIPTION], _files(folder)
    return (folder / DESCRIPTION).read_bytes().decode("utf-8")


# -- AC 3: add -------------------------------------------------------------------------


@pytest.mark.parametrize("argv,folder", [
    (("taxonomy", "add", "Invoice"), "taxonomy/invoice"),
    (("capabilities", "add", "cli/x", "X"), "capabilities/cli/x"),
], ids=["term", "capability"])
def test_ac3_add_writes_description_md_alone_holding_the_state_files_text(
        tmp_path, tcw, argv, folder):
    """The front matter is exactly what the state-file layout writes to its
    state file, and the body exactly its `description.md` (Design 2.3)."""
    before = layout_project(tmp_path, "before", layout="state-file")
    assert tcw(before, *argv, stdin="Its words.\n").code == 0
    state = before / "docs" / folder / STATE_OF[argv[0]]
    app = layout_project(tmp_path, "app", layout="front-matter")
    ran = tcw(app, *argv, stdin="Its words.\n")
    assert ran.code == 0, ran
    text = _assert_one_record_file(app / "docs" / folder)
    assert text == f"---\n{state.read_text()}---\n\nIts words.\n", text
    assert f"docs/{folder}/description.md" in ran.err
    assert STATE_OF[argv[0]] not in ran.err


def test_ac3_what_add_wrote_reads_back(tmp_path, tcw):
    app = layout_project(tmp_path, "app", layout="front-matter")
    assert tcw(app, "taxonomy", "add", "Invoice", stdin="An invoice.\n").code == 0
    assert tcw(app, "capabilities", "add", "cli/x", "X", stdin="Does X.\n").code == 0
    term = record(tcw(app, "taxonomy", "show", "invoice", "--json"), "term")
    assert (term["name"], term["kind"], term["description"]) == \
        ("Invoice", "Vocabulary", "An invoice.\n")
    cap = record(tcw(app, "capabilities", "show", "cli/x", "--json"), "capability")
    assert (cap["name"], cap["body"]) == ("X", "Does X.")


def test_ac3_an_empty_description_writes_no_separator(tmp_path, tcw):
    app = layout_project(tmp_path, "app", layout="front-matter")
    assert tcw(app, "taxonomy", "add", "Invoice", stdin="").code == 0
    text = _assert_one_record_file(app / "docs" / "taxonomy" / "invoice")
    assert text.endswith("relatesTo: []\n---\n"), text


# -- AC 3: an edit keeps the body, and a byte-order mark, byte for byte ------------------


def _hand_written(app: Path, namespace: str, path: str, front: str, body: str,
                  bom: bool = False) -> Path:
    folder = app / "docs" / namespace / path
    folder.mkdir(parents=True)
    file = folder / DESCRIPTION
    file.write_bytes((("﻿" if bom else "") + f"---\n{front}---\n\n{body}")
                     .encode("utf-8"))
    return file


@pytest.mark.parametrize("bom", [False, True], ids=["plain", "bom"])
def test_ac3_a_capability_field_edit_keeps_the_body_byte_for_byte(tmp_path, tcw, bom):
    app = layout_project(tmp_path, "app", layout="front-matter")
    file = _hand_written(app, "capabilities", "cli/x",
                         "tcw-version: 4.0.0\nname: X\nStatus: Missing\n", TRICKY, bom)
    ran = tcw(app, "capabilities", "set", "cli/x", "--status", "Supported")
    assert ran.code == 0, ran
    text = file.read_bytes().decode("utf-8")
    assert text == (("﻿" if bom else "") +
                    "---\ntcw-version: 4.0.0\nname: X\nStatus: Supported\n---\n\n" + TRICKY)
    assert _files(file.parent) == [DESCRIPTION]


def test_ac3_a_label_edit_keeps_the_body_and_the_quoted_version_line(tmp_path, tcw):
    app = layout_project(tmp_path, "app", layout="front-matter")
    file = _hand_written(app, "taxonomy", "invoice",
                         "tcw-version: '4.0.0'\nname: Invoice\nkind: Vocabulary\n", TRICKY)
    ran = tcw(app, "taxonomy", "set", "invoice", "--label", "team=billing")
    assert ran.code == 0, ran
    text = file.read_bytes().decode("utf-8")
    assert text.startswith("---\ntcw-version: '4.0.0'\nname: Invoice\n"), text
    assert "team: billing" in text
    assert text.endswith("---\n\n" + TRICKY), text


@pytest.mark.parametrize("line", ['"tcw-version": 4.0.0  # by hand', "'tcw-version' : '4.0.0'"])
@pytest.mark.parametrize("layout", ["front-matter", "state-file"])
def test_an_edit_keeps_a_version_line_whose_key_is_quoted(tmp_path, tcw, line, layout):
    """TCW-153."""
    app = layout_project(tmp_path, "app", layout=layout)
    fields = f"{line}\nname: Invoice\nkind: Vocabulary\n"
    if layout == "front-matter":
        file = _hand_written(app, "taxonomy", "invoice", fields, "Words.\n")
    else:
        file = app / "docs" / "taxonomy" / "invoice" / "tcw-taxonomy.yaml"
        file.parent.mkdir(parents=True)
        file.write_text(fields)
    ran = tcw(app, "taxonomy", "set", "invoice", "--label", "team=billing")
    assert ran.code == 0, ran
    text = file.read_text()
    assert text.removeprefix("---\n").startswith(f"{line}\nname: Invoice\n"), text
    assert "team: billing" in text and text.count("tcw-version") == 1, text


def test_a_work_item_s_edit_keeps_a_version_line_whose_key_is_quoted(tmp_path, tcw):
    app = layout_project(tmp_path, "app", layout="state-file")
    (app / "docs" / "work").mkdir(parents=True)
    assert tcw(app, "work", "new", "Fix it", stdin="Why.\n").code == 0
    [file] = (app / "docs" / "work").rglob("tcw-work-item.yaml")
    line = '"tcw-version": 4.0.0  # by hand'
    file.write_text("".join([line + "\n", *file.read_text().splitlines(True)[1:]]))
    ran = tcw(app, "work", "edit", file.parent.name, "--priority", "high")
    assert ran.code == 0, ran
    assert file.read_text().startswith(line + "\n") and "priority: high" in file.read_text()


@pytest.mark.parametrize("fields", [
    '"tcw-version":\n  4.0.0\nname: Invoice\nkind: Vocabulary\n',
    'tcw-version:\n  4.0.0\nname: Invoice\nkind: Vocabulary\n',
    '{\n"tcw-version": "4.0.0",\n"name": "Invoice",\n"kind": "Vocabulary"\n}\n'])
def test_an_edit_keeps_a_file_readable_whose_version_is_not_on_a_line_of_its_own(tmp_path, tcw,
                                                                                 fields):
    app = layout_project(tmp_path, "app", layout="state-file")
    file = app / "docs" / "taxonomy" / "invoice" / "tcw-taxonomy.yaml"
    file.parent.mkdir(parents=True)
    file.write_text(fields)
    assert tcw(app, "taxonomy", "set", "invoice", "--label", "team=billing").code == 0
    shown = tcw(app, "taxonomy", "show", "invoice")
    assert shown.code == 0 and "billing" in shown.out, (shown, file.read_text())


@pytest.mark.parametrize("line", ['"tcw-version\': 4.0.0', '"tcw-version: 4.0.0"',
                                  "tcw-version': 4.0.0"])
def test_a_key_not_quoted_on_both_sides_is_no_version_line(line):
    from tcw.object_folders import version_line_in
    assert version_line_in(line + "\n") is None


def test_ac3_a_version_line_in_the_body_is_never_taken_for_the_records(tmp_path, tcw):
    app = layout_project(tmp_path, "app", layout="front-matter")
    body = "An example:\n\ntcw-version: 1.0.0\n"
    file = _hand_written(app, "taxonomy", "invoice",
                         "tcw-version: 4.0.0\nname: Invoice\nkind: Vocabulary\n", body)
    assert tcw(app, "taxonomy", "set", "invoice", "--label", "team=billing").code == 0
    text = file.read_text(encoding="utf-8")
    assert text.startswith("---\ntcw-version: 4.0.0\n"), text
    assert text.endswith(body)


def test_ac3_a_file_with_windows_endings_throughout_reads_and_keeps_its_body(tmp_path, tcw):
    app = layout_project(tmp_path, "app", layout="front-matter")
    folder = app / "docs" / "taxonomy" / "invoice"
    folder.mkdir(parents=True)
    (folder / DESCRIPTION).write_bytes(
        b"---\r\ntcw-version: 4.0.0\r\nname: Invoice\r\nkind: Vocabulary\r\n---\r\n\r\n"
        b"Line one\r\nLine two\r\n")
    term = record(tcw(app, "taxonomy", "show", "invoice", "--json"), "term")
    assert term["name"] == "Invoice"
    # Shown with its line endings read as the state-file layout reads a
    # `description.md`; kept as written on disk, below.
    assert term["description"] == "Line one\nLine two\n"
    assert tcw(app, "taxonomy", "set", "invoice", "--label", "team=billing").code == 0
    assert (folder / DESCRIPTION).read_bytes().endswith(b"\nLine one\r\nLine two\r\n")


# -- labels: clearing twice writes nothing the second time -----------------------------


def test_clearing_a_label_twice_writes_nothing_the_second_time(tmp_path, tcw):
    app = layout_project(tmp_path, "app", layout="front-matter")
    assert tcw(app, "taxonomy", "add", "Invoice", "--label", "team=billing",
               stdin="").code == 0
    first = tcw(app, "taxonomy", "set", "invoice", "--label", "team=")
    assert first.code == 0 and "wrote" in first.err, first
    second = tcw(app, "taxonomy", "set", "invoice", "--label", "team=")
    assert second.code == 0 and "wrote" not in second.err, second


# -- an override is one file too -------------------------------------------------------


def test_an_override_written_in_a_front_matter_project_is_one_file(tmp_path, tcw):
    core = layout_project(tmp_path, "core", layout="state-file")
    assert tcw(core, "capabilities", "add", "cli/x", "X",
               stdin="Core's words.\n").code == 0
    app = layout_project(tmp_path, "app", layout="front-matter")
    inherits(app, core)
    ran = tcw(app, "capabilities", "set", "core.capabilities/cli/x", "--status", "Supported")
    assert ran.code == 0, ran
    folder = app / "docs" / "capabilities" / "cli" / "x"
    text = _assert_one_record_file(folder)
    assert "Status: Supported" in text and text.endswith("---\n"), text
    cap = record(tcw(app, "capabilities", "show", "cli/x", "--json"), "capability")
    assert cap["status"] == "Supported" and cap["body"] == "Core's words."
    assert not (folder / CAPABILITY_STATE).exists()


@pytest.mark.parametrize("layout", ["state-file", "front-matter"])
def test_an_edit_of_a_terms_name_keeps_the_bodys_line_endings(tmp_path, layout):
    """Last review, finding 6: the store's edit of one field, which the web
    app uses, leaves the description's bytes alone (AC 3)."""
    from tcw.store.fs import FsTaxonomyStore
    app = layout_project(tmp_path, "app", layout=layout)
    folder = write_record(app, "taxonomy", "invoice", layout=layout, description="",
                          name="Invoice", kind="Vocabulary")
    body = b"One.\r\n\r\nTwo, no final newline"
    file = folder / DESCRIPTION
    file.write_bytes((file.read_bytes() + b"\n" if layout == "front-matter" else b"") + body)
    FsTaxonomyStore.open(app).update_term("invoice", name="Bill")
    assert file.read_bytes().endswith(body), file.read_bytes()
