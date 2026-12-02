"""`tcw validate` under `record-layout: front-matter` (TCW-183 Design 6.2, 8;
AC 5, 7 and 15, the validate halves)."""

from __future__ import annotations

from pathlib import Path

import pytest

from tests.projectfiles import write_config
from tests.recordlayout import (DESCRIPTION, front_matter_text, layout_project,
                                running_ahead, write_record)  # noqa: F401  (fixture)
from tests.statefiles import TAXONOMY_STATE
from tests.test_tree_inheritance import findings, home, tcw  # noqa: F401  (fixtures)

CONVERT = "run 'tcw project convert-records'"


def _clean(tmp_path: Path) -> Path:
    app = layout_project(tmp_path, "app", layout="front-matter")
    write_record(app, "taxonomy", "invoice", layout="front-matter",
                 description="An [invoice](tcw://app.taxonomy/invoice).\n",
                 name="Invoice", kind="Vocabulary")
    write_record(app, "capabilities", "cli/x", layout="front-matter", description="X.\n",
                 name="X", Status="Missing", Subject=["app.taxonomy/invoice"])
    return app


def _errors_at(ran, file: str) -> list[str]:
    return [line for line in findings(ran)
            if line.startswith("error: ") and line.split(": ", 2)[1] == file]


def _no_traceback(ran) -> None:
    assert "Traceback" not in ran.out + ran.err, ran


def test_a_clean_front_matter_project_validates(tmp_path, tcw, running_ahead):
    ran = tcw(_clean(tmp_path), "validate")
    assert ran.code == 0, ran
    assert findings(ran) == [], findings(ran)


# -- AC 5: front matter that does not parse, repeats a key, or is a list ---------------


def _bad(app: Path, text: str) -> str:
    folder = app / "docs" / "taxonomy" / "bad"
    folder.mkdir(parents=True)
    (folder / DESCRIPTION).write_text(text, encoding="utf-8")
    return "docs/taxonomy/bad/description.md"


def test_ac5_a_syntax_error_is_reported_at_the_file_with_its_line(
        tmp_path, tcw, running_ahead):
    app = _clean(tmp_path)
    # The flow list opened on the file's fourth line is still open where
    # the front matter ends, at the closing `---` on its fifth.
    where = _bad(app, f"---\ntcw-version: {running_ahead}\nname: Bad\nkind: [\n---\n\nBody\n")
    ran = tcw(app, "validate")
    assert ran.code == 1, ran
    _no_traceback(ran)
    errors = _errors_at(ran, where)
    assert any("line 5, column 1" in e for e in errors), errors
    assert not any("line 4, column 1" in e or "line 6," in e for e in errors), errors


def test_ac5_the_line_number_counts_the_opening_delimiter(tmp_path, tcw, running_ahead):
    app = _clean(tmp_path)
    where = _bad(app, f"---\ntcw-version: {running_ahead}\nname: 'unclosed\n---\n")
    ran = tcw(app, "validate")
    errors = _errors_at(ran, where)
    # PyYAML places an unclosed quote at its start: the YAML's line 2,
    # the file's line 3.
    assert any("line 3, column 7" in e for e in errors), errors


def test_ac5_a_duplicate_key_is_reported(tmp_path, tcw, running_ahead):
    app = _clean(tmp_path)
    where = _bad(app, f"---\ntcw-version: {running_ahead}\nname: A\nname: B\n"
                      f"kind: Vocabulary\n---\n")
    ran = tcw(app, "validate")
    assert ran.code == 1, ran
    _no_traceback(ran)
    assert any("duplicate key: 'name'" in e for e in _errors_at(ran, where)), findings(ran)


def test_ac5_front_matter_that_is_a_list_is_reported(tmp_path, tcw, running_ahead):
    app = _clean(tmp_path)
    where = _bad(app, "---\n- tcw-version\n- name\n---\n")
    ran = tcw(app, "validate")
    assert ran.code == 1, ran
    _no_traceback(ran)
    assert any("expected a mapping, found list" in e for e in _errors_at(ran, where)), \
        findings(ran)


def test_ac5_no_front_matter_is_reported(tmp_path, tcw, running_ahead):
    app = _clean(tmp_path)
    where = _bad(app, "Only words.\n")
    ran = tcw(app, "validate")
    assert ran.code == 1, ran
    assert any("has no front matter" in e for e in _errors_at(ran, where)), findings(ran)


def test_a_broken_link_in_the_body_is_still_reported(tmp_path, tcw, running_ahead):
    app = _clean(tmp_path)
    write_record(app, "taxonomy", "paid", layout="front-matter",
                 description="See [gone](tcw://app.taxonomy/gone).\n",
                 name="Paid", kind="Vocabulary")
    ran = tcw(app, "validate")
    assert ran.code == 1, ran
    assert any("tcw://app.taxonomy/gone" in e
               for e in _errors_at(ran, "docs/taxonomy/paid/description.md")), findings(ran)


# -- AC 7: the other layout, and half converted ----------------------------------------


@pytest.mark.parametrize("layout,make,file,words", [
    ("front-matter", "other", "docs/taxonomy/old/tcw-taxonomy.yaml",
     "this record is in the state-file layout, but the project's record-layout is "
     "front-matter; " + CONVERT),
    (None, "other", "docs/taxonomy/old/description.md",
     "this record is in the front-matter layout, but the project's record-layout is "
     "state-file; " + CONVERT),
    ("front-matter", "half", "docs/taxonomy/old",
     "this record is half converted between layouts; " + CONVERT),
    (None, "half", "docs/taxonomy/old",
     "this record is half converted between layouts; " + CONVERT),
])
def test_ac7_validate_reports_the_other_layout_and_half_converted(
        tmp_path, tcw, running_ahead, layout, make, file, words):
    app = layout_project(tmp_path, "app", layout=layout)
    kept = layout or "state-file"
    other = "state-file" if kept == "front-matter" else "front-matter"
    if make == "other":
        write_record(app, "taxonomy", "old", layout=other, description="",
                     name="Old", kind="Vocabulary")
    else:
        write_record(app, "taxonomy", "old", layout="state-file", description=None,
                     name="Old", kind="Vocabulary")
        (app / "docs" / "taxonomy" / "old" / DESCRIPTION).write_text(
            front_matter_text({"name": "Old", "kind": "Vocabulary"}, ""))
    ran = tcw(app, "validate")
    assert ran.code == 1, ran
    _no_traceback(ran)
    assert any(words in e for e in _errors_at(ran, file)), findings(ran)


# -- AC 15 / Design 6.2: the setting with an older shared version ----------------------


def test_ac15_front_matter_with_an_older_shared_version_is_an_error(tmp_path, tcw):
    app = layout_project(tmp_path, "app", layout=None)
    (app / ".tcw" / "tcw-config.yaml").write_text(
        "tcw-version: 4.2.0\nid: app\nrecord-layout: front-matter\n")
    ran = tcw(app, "validate")
    assert ran.code == 1, ran
    errors = _errors_at(ran, ".tcw/tcw-config.yaml")
    assert any("record-layout" in e and "tcw project convert-records" in e
               for e in errors), findings(ran)


def test_ac15_no_error_once_the_shared_version_supports_it(tmp_path, tcw, running_ahead):
    app = layout_project(tmp_path, "app", layout="front-matter")
    assert f"tcw-version: {running_ahead}" in (app / ".tcw" / "tcw-config.yaml").read_text()
    ran = tcw(app, "validate")
    assert ran.code == 0, ran


def test_ac15_no_error_for_the_state_file_layout_at_any_version(tmp_path, tcw):
    app = layout_project(tmp_path, "app", layout=None)
    (app / ".tcw" / "tcw-config.yaml").write_text(
        "tcw-version: 4.0.0\nid: app\nrecord-layout: state-file\n")
    ran = tcw(app, "validate")
    assert ran.code == 0, ran


def test_a_link_written_in_the_front_matter_is_not_read_as_a_link(
        tmp_path, tcw, running_ahead):
    """Only the body is Markdown (Design 4.5): a field's value that looks
    like a link is a field's value."""
    app = _clean(tmp_path)
    write_record(app, "taxonomy", "paid", layout="front-matter", description="Paid.\n",
                 name="Paid", kind="Vocabulary",
                 labels={"see": "[gone](tcw://app.taxonomy/gone)"})
    ran = tcw(app, "validate")
    assert ran.code == 0, ran
    assert findings(ran) == [], findings(ran)
