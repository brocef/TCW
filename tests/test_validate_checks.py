"""What `tcw validate` says of each check: passed, failed, or skipped and why
(TCW-14). A check that did not run must never read as passed."""

from __future__ import annotations

import os
import sys

import pytest

from tcw.findings import CHECKS, Finding, Run, counted
from tests.objectcli import findings, item, obj, project, store, tcw  # noqa: F401  (a fixture)
from tests.projectfiles import config_file

FILES = [check for check in CHECKS if check != "jira"]


def closing(ran) -> dict[str, str]:
    """Each check's closing line by its name, in the order printed."""
    out = {}
    for line in ran.err.splitlines():
        name, colon, rest = line.partition(": ")
        if colon and name in CHECKS:
            assert name not in out, ran
            out[name] = rest
    assert list(out) == [check for check in CHECKS if check in out], ran
    return out


def full(tmp_path):
    root = project(tmp_path, work={})
    obj(root, "taxonomy", "till", name="Till")
    obj(root, "capabilities", "pay", name="Pay", Status="Supported")
    item(root, "2026-01-01-x")
    return root


def add(root, text: str) -> None:
    path = config_file(root)
    path.write_text(path.read_text() + text)


def test_a_clean_project_passes_every_check(tcw, tmp_path):  # noqa: F811
    ran = tcw(["validate"], full(tmp_path))
    assert (ran.code, ran.out) == (0, ""), ran
    assert closing(ran) == {check: "pass" for check in FILES}, ran
    assert ran.err.splitlines()[-1] == "0 errors, 0 warnings, 0 unresolved"


def test_a_store_the_project_does_not_keep_is_left_out(tcw, tmp_path):  # noqa: F811
    import shutil
    root = full(tmp_path)
    for name in ("taxonomy", "capabilities", "work"):
        shutil.rmtree(store(root, name))
    said = closing(tcw(["validate"], root))
    assert list(said) == ["configuration", "projects", "stores", "files", "links"], said


def test_each_finding_is_counted_at_its_check(tcw, tmp_path):  # noqa: F811
    root = full(tmp_path)
    (store(root, "taxonomy") / "till" / "description.md").write_text(
        "[x](tcw://demo.taxonomy/never-was)\n")
    obj(root, "capabilities", "owe", name="Owe", Status="Nonsense")
    obj(root, "work", "2026-01-02-y", title="y", stage="request", parent="demo.work/nothing")
    ran = tcw(["validate"], root)
    said = closing(ran)
    assert said["links"] == "fail (1 error)" and said["taxonomy"] == "pass", ran
    assert said["capabilities"].startswith("fail ("), ran
    assert said["work"] == "pass (1 warning)", ran


def test_a_project_not_here_is_unresolved_and_passes(tcw, tmp_path):  # noqa: F811
    root = full(tmp_path)
    add(root, "children: [shop]\n")
    ran = tcw(["validate"], root)
    assert ran.code == 0 and closing(ran)["projects"] == "pass (1 unresolved)", ran


def test_a_problem_with_the_projects_skips_the_rest(tcw, tmp_path):  # noqa: F811
    root = full(tmp_path)
    add(root, "parents: [demo]\n")
    ran = tcw(["validate"], root)
    said = closing(ran)
    assert ran.code == 1 and said["projects"].startswith("fail ("), ran
    for check in ("stores", "files", "links", "taxonomy", "capabilities", "work"):
        assert said[check] == "skip: a problem with the projects stops it", ran


def test_stores_that_overlap_skip_the_rest(tcw, tmp_path):  # noqa: F811
    root = full(tmp_path)
    add(root, "capabilities:\n  path: docs/taxonomy\n")
    ran = tcw(["validate"], root)
    said = closing(ran)
    assert ran.code == 1 and said["stores"].startswith("fail ("), ran
    for check in ("files", "links", "taxonomy", "capabilities", "work"):
        assert said[check] == "skip: a problem with the stores stops it", ran


def test_a_yaml_problem_skips_the_two_ledgers(tcw, tmp_path):  # noqa: F811
    root = full(tmp_path)
    (store(root, "taxonomy") / "till" / "sample.yaml").write_text("a: [unclosed\n")
    ran = tcw(["validate"], root)
    said = closing(ran)
    assert said["files"] == "fail (1 error)" and said["work"] == "pass", ran
    assert said["taxonomy"] == said["capabilities"] == "skip: a YAML problem stops it", ran


def test_a_configuration_problem_skips_the_work(tcw, tmp_path):  # noqa: F811
    root = project(tmp_path, work={"stages": 5})
    item(root, "2026-01-01-x")
    ran = tcw(["validate"], root)
    said = closing(ran)
    assert ran.code == 1 and said["configuration"].startswith("fail ("), ran
    assert said["work"] == "skip: a problem in the configuration stops it", ran


def test_a_store_that_is_no_folder_is_skipped(tcw, tmp_path):  # noqa: F811
    root = full(tmp_path)
    (root / "notes.txt").write_text("x")
    add(root, "taxonomy:\n  path: notes.txt\n")
    ran = tcw(["validate"], root)
    assert ran.code == 1 and closing(ran)["stores"].startswith("fail ("), ran
    assert closing(ran)["taxonomy"] == "skip: its store cannot be opened", ran


def test_a_store_not_fetched_is_skipped(tcw, tmp_path, monkeypatch):  # noqa: F811
    import shutil
    monkeypatch.setenv("XDG_CACHE_HOME", str(tmp_path / "cache"))
    root = full(tmp_path)
    shutil.rmtree(store(root, "taxonomy"))
    add(root, "taxonomy:\n  repository:\n    url: https://example.invalid/terms.git\n")
    ran = tcw(["validate"], root)
    assert closing(ran)["taxonomy"] == "skip: its store has not been fetched", ran
    assert "fail" not in closing(ran)["stores"], ran


@pytest.mark.skipif(sys.platform == "win32" or not hasattr(os, "geteuid") or os.geteuid() == 0,
                    reason="needs a folder its owner may not read")
@pytest.mark.parametrize("name", ["taxonomy", "capabilities", "work"])
def test_a_store_that_cannot_be_read_is_skipped(tcw, tmp_path, name):  # noqa: F811
    root = full(tmp_path)
    store(root, name).chmod(0)
    try:
        ran = tcw(["validate"], root)
    finally:
        store(root, name).chmod(0o755)
    assert ran.code == 1 and closing(ran)[name].startswith("skip"), ran


def test_a_parent_not_here_skips_what_inherits_from_it(tcw, tmp_path):  # noqa: F811
    root = full(tmp_path)
    add(root, "parents: [shop]\n")
    ran = tcw(["validate"], root)
    said = closing(ran)
    assert ran.code == 0 and said["projects"] == "pass (1 unresolved)", ran
    for check in ("taxonomy", "capabilities"):
        assert said[check] == "skip: a project it inherits from is not available here", ran


def test_the_closing_lines_count_every_finding(tcw, tmp_path):  # noqa: F811
    """Every finding names its check, so the closing lines count them all."""
    root = full(tmp_path)
    add(root, "children: [shop]\n")
    obj(root, "capabilities", "owe", name="Owe", Status="Nonsense")
    (store(root, "taxonomy") / "till" / "description.md").write_text("[x](tcw://C/y)\n")
    ran = tcw(["validate"], root)
    total = sum(int(word) for line in closing(ran).values() if "(" in line
                for word in line[line.index("(") + 1:line.index(")")].split() if word.isdigit())
    assert total == len(findings(ran)) > 2, ran


def test_the_run_record():
    run = Run()
    run.did("files", "links", "taxonomy")
    run.skip("first", "taxonomy")
    run.skip("second", "taxonomy")
    error = Finding("error", "x", "m", "files")
    assert run.lines([error]) == ["files: fail (1 error)", "links: pass", "taxonomy: skip: first"]
    assert counted([error]) == "1 error, 0 warnings, 0 unresolved"
    assert error == Finding("error", "x", "m"), "the check is no part of what a finding says"
