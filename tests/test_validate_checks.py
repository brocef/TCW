"""What `tcw validate` says of each check: passed, failed, or skipped and why
(TCW-14). A check that did not run must never read as passed."""

from __future__ import annotations

import os
import shutil
import sys

import pytest
import yaml

from tcw.findings import CHECKS, Finding, Run, counted
from tests.objectcli import findings, item, obj, project, store, tcw  # noqa: F401  (a fixture)
from tests.projectfiles import config_file, write_config
from tests.test_inherited_config import jira_mode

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
    root = full(tmp_path)
    for name in ("taxonomy", "capabilities", "work"):
        shutil.rmtree(store(root, name))
    said = closing(tcw(["validate"], root))
    assert said == dict.fromkeys(["configuration", "projects", "stores", "files", "links"],
                                 "pass"), said


def test_a_work_store_that_cannot_be_opened_was_not_read(tcw, tmp_path):  # noqa: F811
    root = full(tmp_path)
    (root / "notes.txt").write_text("x")
    config = config_file(root)
    data = yaml.safe_load(config.read_text())
    data["work"] = {**(data.get("work") or {}), "path": "notes.txt"}
    config.write_text(yaml.safe_dump(data, sort_keys=False))
    said = closing(tcw(["validate"], root))
    assert said["work"] == "skip: its store cannot be opened", said
    assert said["links"] == "skip: the work store was not read", said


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
    (store(root, "taxonomy") / "till" / "tcw-taxonomy.yaml").write_text("a: [unclosed\n")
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


# -- a check that could not finish is never `pass` ------------------------------------

needs_modes = pytest.mark.skipif(
    sys.platform == "win32" or not hasattr(os, "geteuid") or os.geteuid() == 0,
    reason="needs a folder its owner may not read")


def capability_on_till(root) -> None:
    path = store(root, "capabilities") / "pay" / "tcw-capability.yaml"
    path.write_text(path.read_text() + "Subject: [demo.taxonomy/till]\n")


def not_a_folder(root):
    (root / "notes.txt").write_text("x")
    add(root, "taxonomy:\n  path: notes.txt\n")


def not_fetched(root):
    shutil.rmtree(store(root, "taxonomy"))
    add(root, "taxonomy:\n  repository:\n    url: https://example.invalid/terms.git\n")


@pytest.mark.parametrize("broken, code", [(not_a_folder, 1), (not_fetched, 0)])
def test_a_taxonomy_that_was_not_read(tcw, tmp_path, monkeypatch, broken, code):  # noqa: F811
    """The capabilities name its entries, and its files were not scanned."""
    monkeypatch.setenv("XDG_CACHE_HOME", str(tmp_path / "cache"))
    root = full(tmp_path)
    capability_on_till(root)
    broken(root)
    ran = tcw(["validate"], root)
    said = closing(ran)
    assert ran.code == code, ran
    assert said["capabilities"].startswith("skip") and \
        said["capabilities"].endswith(": the taxonomy its records name was not read"), ran
    for check in ("files", "links"):
        assert said[check] == "skip: the taxonomy store was not read", ran


@needs_modes
def test_stores_in_a_closed_folder_were_not_read(tcw, tmp_path):  # noqa: F811
    root = full(tmp_path)
    (root / "docs").chmod(0)
    try:
        ran = tcw(["validate"], root)
    finally:
        (root / "docs").chmod(0o755)
    said = closing(ran)
    assert ran.code == 1 and said["stores"].startswith("fail"), ran
    for check in ("files", "links"):
        assert said[check] == \
            "skip: the taxonomy and capabilities and work stores were not read", ran
    for check in ("taxonomy", "capabilities", "work"):
        assert said[check].startswith("skip"), ran


@needs_modes
@pytest.mark.parametrize("folder", ["till", ".hidden"])
def test_a_folder_in_a_store_that_cannot_be_read(tcw, tmp_path, folder):  # noqa: F811
    root = full(tmp_path)
    shut = store(root, "taxonomy") / folder
    shut.mkdir(exist_ok=True)
    (shut / "notes.md").write_text("x")
    shut.chmod(0o444)
    try:
        ran = tcw(["validate"], root)
    finally:
        shut.chmod(0o755)
    for check in ("files", "links"):
        assert closing(ran)[check].startswith("skip") and \
            closing(ran)[check].endswith(": a folder could not be read"), ran


def test_a_text_that_cannot_be_read_holds_links_nobody_checked(tcw, tmp_path):  # noqa: F811
    root = full(tmp_path)
    (store(root, "taxonomy") / "till" / "description.md").write_bytes(b"\xff\xfe")
    ran = tcw(["validate"], root)
    said = closing(ran)
    assert ran.code == 1 and said["files"] == "fail (1 error)", ran
    assert said["links"] == "skip: a file could not be read", ran
    assert said["stores"] == "pass", ran             # the store opened


@pytest.mark.parametrize("text", ["id: [demo\n", "id: demo\nid: demo\n"])
def test_a_configuration_that_cannot_be_read_was_not_checked(tcw, tmp_path, text):  # noqa: F811
    root = full(tmp_path)
    config_file(root).write_text(text)
    ran = tcw(["validate"], root)
    said = closing(ran)
    assert ran.code == 1 and said["projects"].startswith("fail"), ran
    assert said["configuration"] == "skip: .tcw/tcw-config.yaml cannot be read", ran


@pytest.mark.parametrize("kept", ["taxonomy", "work"])
@pytest.mark.parametrize("broken", ["parents: [demo]\n", "id: [\n"])
def test_a_store_the_project_does_not_keep_has_no_line(tcw, tmp_path, kept, broken):  # noqa: F811
    root = full(tmp_path)
    for name in {"taxonomy", "capabilities", "work"} - {kept}:
        shutil.rmtree(store(root, name))
    add(root, broken)
    said = closing(tcw(["validate"], root))
    assert [name for name in said if name in ("taxonomy", "capabilities", "work")] == [kept]


@pytest.mark.parametrize("path, code, reason", [
    ("tcw://nobody.path/docs", 1, "its store cannot be opened"),
    ("tcw://shop.path/docs", 0, "its store is not on this machine"),
])
def test_a_store_at_an_address_that_cannot_be_used(tcw, tmp_path, path, code, reason):  # noqa: F811
    root = full(tmp_path)
    add(root, f"children: [shop]\ntaxonomy:\n  path: {path}\n")
    ran = tcw(["validate"], root)
    assert ran.code == code and closing(ran)["taxonomy"] == f"skip: {reason}", ran


def test_a_setting_a_missing_parent_decides(tcw, tmp_path):  # noqa: F811
    """What the parent would pass is not known, so neither check is whole."""
    root = full(tmp_path)
    add(root, "parents: [shop]\n")
    said = closing(tcw(["validate"], root))
    assert said["configuration"] == \
        "skip: a project it inherits from is not available here", said


def test_a_work_setting_a_missing_parent_may_pass(tcw, tmp_path):  # noqa: F811
    root = project(tmp_path, work=jira_mode(jira={"project": "APP"}))
    add(root, "parents: [shop]\n")
    ran = tcw(["validate"], root)
    assert closing(ran)["work"] == "skip: a setting it needs is not available here", ran


def test_a_work_item_that_cannot_be_read_hides_its_references(tcw, tmp_path):  # noqa: F811
    root = full(tmp_path)
    (store(root, "work") / "2026-01-01-x" / "tcw-work-item.yaml").write_text("stage: [\n")
    ran = tcw(["validate"], root)
    assert ran.code == 1 and "references in these files were not checked" in ran.err, ran
    assert closing(ran)["work"] == "skip (1 error): a file could not be read", ran


def test_a_graph_problem_stops_the_jira_check_too(tcw, tmp_path):  # noqa: F811
    root = project(tmp_path, work={"backend": "jira", "jira": {"project": "ABC"}})
    add(root, "parents: [demo]\n")
    ran = tcw(["validate"], root)
    assert closing(ran)["jira"] == "skip: a problem with the projects stops it", ran


def test_the_run_record():
    run = Run()
    run.did("files", "links", "taxonomy")
    run.skip("first", "taxonomy")
    run.skip("second", "taxonomy")
    error = Finding("error", "x", "m", "files")
    assert run.lines([error]) == ["files: fail (1 error)", "links: pass", "taxonomy: skip: first"]
    assert counted([error]) == "1 error, 0 warnings, 0 unresolved"
    assert error == Finding("error", "x", "m"), "the check is no part of what a finding says"


def test_a_resource_that_is_no_text_was_not_checked_for_links(tcw, tmp_path):  # noqa: F811
    root = full(tmp_path)
    folder = obj(root, "taxonomy", "till", name="Till") / "resources"
    folder.mkdir()
    (folder / "a.md").write_bytes(b"\xff")
    ran = tcw(["validate"], root)
    assert ran.code == 0, ran
    assert closing(ran)["links"] == "skip (1 warning): a file could not be read"


def test_an_allowed_link_says_so_on_a_skipped_line_too(tcw, tmp_path):  # noqa: F811
    root = full(tmp_path)
    folder = obj(root, "taxonomy", "till", name="Till")
    (folder / "description.md").write_text("[a](tcw://demo.taxonomy/never-was)\n",
                                           encoding="utf-8")
    (folder / "resources").mkdir()
    (folder / "resources/a.md").write_bytes(b"\xff")
    ran = tcw(["validate", "--allow", "dangling-links"], root)
    assert ran.code == 0, ran
    assert closing(ran)["links"] == \
        "skip (1 error, 1 warning), allowed: a file could not be read"


def test_a_stop_at_the_stores_names_only_the_stores_kept(tcw, tmp_path):  # noqa: F811
    """Two stores in one folder stop the run: no line for the third, which the
    project does not keep."""
    root = project(tmp_path, work={})
    for name in ("taxonomy", "capabilities", "work"):
        shutil.rmtree(store(root, name))
    (root / "docs/one").mkdir(parents=True)
    write_config(root, "id: demo\ntaxonomy:\n  path: docs/one\n"
                       "capabilities:\n  path: docs/one\n")
    said = closing(tcw(["validate"], root))
    assert said["taxonomy"] == said["capabilities"] == \
        "skip: a problem with the stores stops it", said
    assert "work" not in said, said
