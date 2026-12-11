"""`tcw validate`'s 3.0 work checks, called directly (TCW-70 Design 10.1; the
library half of AC 15). Each assertion checks that a finding names its file and
key, never how the line is laid out."""

import pytest

from tcw.store.fs import FsProjectRegistry
from tcw.locate import Locator
from tcw.validate import _store_overlaps, _work_findings
from tests.work.projects import commit_all, connect, make_project, write_item
from tests.statefiles import ITEM_STATE

TAGS = {"tags": ["ui"]}


def findings(root):
    found, note = _work_findings(root, FsProjectRegistry.open(root))
    return found, note


def by_severity(found, severity):
    return [f for f in found if f.severity == severity]


def test_a_clean_store_has_no_findings(tmp_path):
    p = make_project(tmp_path, "p", config=TAGS)
    write_item(p, "2026-10-01-a", {"title": "a", "stage": "request"})
    assert findings(p) == ([], None)


def test_three_warnings_and_no_error(tmp_path):
    p = make_project(tmp_path, "p", config=TAGS)
    write_item(p, "2026-10-01-blocked", {"title": "b", "stage": "request",
                                        "blocked-by": ["p.work/2026-10-01-nothing"]})
    ahead = write_item(p, "2026-10-01-ahead", {"title": "c", "stage": "plan"})
    (ahead / "request").mkdir()
    (ahead / "request" / "request.md").write_text("Do it.\n")
    write_item(p, "2026-10-01-tagged", {"title": "d", "stage": "request",
                                       "tags": ["unregistered"]})
    found, _ = findings(p)
    assert by_severity(found, "error") == []
    warnings = by_severity(found, "warning")
    assert len(warnings) == 3
    where = {f.where.split("/")[-2]: f.message for f in warnings}
    assert "blocked-by" in where["2026-10-01-blocked"]
    assert "2026-10-01-nothing" in where["2026-10-01-blocked"]
    assert "stage" in where["2026-10-01-ahead"] and "spec" in where["2026-10-01-ahead"]
    assert "unregistered" in where["2026-10-01-tagged"]
    assert all(f.where.endswith(ITEM_STATE) for f in warnings)


def test_references_into_other_projects(tmp_path):
    p = make_project(tmp_path, "p")
    q = make_project(tmp_path, "q")
    connect(p, q, "children")
    connect(q, p, "parent")
    write_item(p, "2026-10-01-a", {"title": "a", "stage": "request",
                                  "blocked-by": ["q.work/2026-10-01-x",
                                                 "nobody.work/2026-10-01-y"]})
    import shutil
    shutil.rmtree(q)
    found, _ = findings(p)
    [unresolved] = by_severity(found, "unresolved")
    assert "q.work/2026-10-01-x" in unresolved.message
    assert "blocked-by" in unresolved.message
    # TCW-110 Design 6.3: an ID nothing knows is an error naming the reference.
    [unknown] = by_severity(found, "error")
    assert "nobody.work/2026-10-01-y" in unknown.message
    assert "check the spelling" in unknown.message
    assert by_severity(found, "warning") == []


def test_a_reference_found_in_another_project_is_fine(tmp_path):
    p = make_project(tmp_path, "p")
    q = make_project(tmp_path, "q")
    connect(p, q, "children")
    connect(q, p, "parent")
    write_item(q, "2026-10-01-x", {"title": "x", "stage": "discarded"})
    write_item(p, "2026-10-01-a", {"title": "a", "stage": "request",
                                  "parent": "q.work/2026-10-01-x"})
    assert findings(p) == ([], None)


GUIDE = "see docs/upgrading/migration-guide-2.8-to-3.0.0.md for the work store layout"


def test_an_inbox_folder_is_a_reserved_name(tmp_path):
    """Since TCW-111 a stage name is reserved in the work store (Design 2.4,
    row c). A 2.x store is the one that fills the work store with stage
    folders, so the finding still points to the 2.8-to-3.0 guide."""
    p = make_project(tmp_path, "p")
    (p / "docs" / "work" / "inbox").mkdir()
    [error] = by_severity(findings(p)[0], "error")
    assert error.where.endswith("inbox")
    assert error.message == f"'inbox' is reserved in the work store; {GUIDE}"


def test_a_2x_item_under_a_stage_folder_names_the_guide(tmp_path, capsys, monkeypatch):
    p = make_project(tmp_path, "p")
    (p / "docs" / "work" / "inbox" / "x").mkdir(parents=True)
    code, text = run_validate(capsys, monkeypatch, p)
    assert code == 1
    assert "docs/upgrading/migration-guide-2.8-to-3.0.0.md" in text, text
    assert "docs/migration-guide-2.8-to-3.0.0.md" not in text, text


def test_a_bad_capabilities_file_on_an_unfinished_item_fails(tmp_path):
    p = make_project(tmp_path, "p")
    folder = write_item(p, "2026-10-01-a", {"title": "a", "stage": "implement"})
    for stage in ("request", "spec", "plan"):
        (folder / stage).mkdir()
        (folder / stage / f"{stage}.md").write_text("x")
    (folder / "capabilities.yaml").write_text("added: [x/y]\n")
    [error] = by_severity(findings(p)[0], "error")
    assert error.where.endswith("2026-10-01-a/capabilities.yaml")
    assert "added" in error.message


def test_a_finished_item_is_not_checked_mid_work(tmp_path):
    p = make_project(tmp_path, "p")
    folder = write_item(p, "2026-10-01-a", {"title": "a", "stage": "discarded"})
    (folder / "capabilities.yaml").write_text("added: [x/y]\n")
    assert by_severity(findings(p)[0], "error") == []


def test_one_unreadable_item_does_not_hide_the_rest(tmp_path):
    p = make_project(tmp_path, "p")
    write_item(p, "2026-10-01-bad", "title: [x\n")
    write_item(p, "2026-10-01-blocked", {"title": "b", "stage": "request",
                                        "blocked-by": ["p.work/2026-10-01-nothing"]})
    folder = write_item(p, "2026-10-01-caps", {"title": "c", "stage": "request"})
    (folder / "capabilities.yaml").write_text("added: [x/y]\n")
    found, note = findings(p)
    paths = {f.where for f in found}
    assert any(w.endswith("2026-10-01-bad/tcw-work-item.yaml") for w in paths)
    assert any(w.endswith("2026-10-01-blocked/tcw-work-item.yaml") for w in paths)
    assert any(w.endswith("2026-10-01-caps/capabilities.yaml") for w in paths)
    assert len(by_severity(found, "error")) == 2
    assert "2026-10-01-bad/tcw-work-item.yaml" in note


def test_a_config_error_is_one_finding(tmp_path):
    # Reported once, by the configuration check that leads `validate`; the
    # work checks no longer repeat it (TCW-72 Design 5.5).
    from tcw.validate import config_findings
    p = make_project(tmp_path, "p", config={"tracker": {}})
    [error] = config_findings(p)
    assert error.severity == "error" and "work.tracker" in error.message
    assert findings(p) == ([], None)


def test_two_projects_with_one_work_path(tmp_path):
    p = make_project(tmp_path, "p")
    q = make_project(tmp_path, "q", config={"path": "../p/docs/work"})
    connect(p, q, "children")
    connect(q, p, "parent")
    [finding] = _store_overlaps(Locator.of(p))
    line = str(finding)
    assert "the work store of project 'q'" in line and "the work store of project 'p'" \
        in line and "is the same folder as" in line
    assert str((p / "docs" / "work").resolve()) in line


def test_distinct_work_paths_are_fine(tmp_path):
    p = make_project(tmp_path, "p")
    q = make_project(tmp_path, "q")
    connect(p, q, "children")
    connect(q, p, "parent")
    assert _store_overlaps(Locator.of(p)) == []


# -- through the command (AC 15) ------------------------------------------------------

def run_validate(capsys, monkeypatch, root):
    from tcw.cli import main
    monkeypatch.chdir(root)
    code = main(["validate"])
    captured = capsys.readouterr()
    return code, captured.out + captured.err


def test_validate_counts_only_errors(tmp_path, capsys, monkeypatch):
    p = make_project(tmp_path, "p", config=TAGS)
    write_item(p, "2026-10-01-tagged", {"title": "d", "stage": "request",
                                       "tags": ["unregistered"]})
    code, text = run_validate(capsys, monkeypatch, p)
    assert code == 0, text
    assert "warning:" in text and "2026-10-01-tagged/tcw-work-item.yaml" in text
    write_item(p, "2026-10-01-bad", {"title": "b", "stage": "request",
                                    "created": "2026-10-01"})
    code, text = run_validate(capsys, monkeypatch, p)
    assert code == 1
    assert "2026-10-01-bad/tcw-work-item.yaml" in text and "created" in text


def test_validate_reports_a_status_folder_as_reserved(tmp_path, capsys, monkeypatch):
    p = make_project(tmp_path, "p")
    (p / "docs" / "work" / "inbox").mkdir()
    code, text = run_validate(capsys, monkeypatch, p)
    assert code == 1 and "'inbox' is reserved in the work store" in text
