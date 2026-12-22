"""The order of `tcw validate`'s output (TCW-206): the overrides in effect
first, then the findings, then the lines about the run, then one line for
each check (TCW-14), then the closing count. The defect showed only with both streams in one pipe, where Python
holds standard output back, so most of these run the command as its own
process with standard error sent into standard output's pipe."""

from __future__ import annotations

import io
import os
import subprocess
import sys

from tests.objectcli import obj, project, store
from tests.projectfiles import write_config, write_manifest
from tests.statefiles import TAXONOMY_STATE

SKIPPED = "taxonomy and capabilities checks skipped: a YAML problem above stops them"
NOT_CHECKED = "references in these files were not checked, because the files could not be read"


#: The closing lines of a project with one YAML problem in its taxonomy.
CHECKED = ["configuration: pass", "projects: pass", "stores: pass", "files: fail (1 error)",
           "links: pass", "taxonomy: skip: a YAML problem stops it",
           "capabilities: skip: a YAML problem stops it", "work: pass",
           "1 error, 0 warnings, 0 unresolved"]


def combined(root, env=None) -> tuple[int, list[str]]:
    """`tcw validate` in `root` as its own process, with both streams in one
    pipe: its exit code and its lines in the order a reader of that pipe
    sees them."""
    result = subprocess.run([sys.executable, "-m", "tcw.cli", "validate"], cwd=root,
                            stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True,
                            timeout=120, env=env)
    return result.returncode, result.stdout.splitlines()


def is_finding(line: str) -> bool:
    return line.startswith(("error: ", "warning: ", "unresolved: "))


def assert_findings_then_run_lines(lines: list[str], *run_lines: str) -> None:
    """Every finding comes before every line about the run, which come in
    the given order, and the closing count is the last line."""
    assert lines and lines[-1].endswith(" unresolved"), lines
    at = [next(i for i, line in enumerate(lines) if line.startswith(text))
          for text in run_lines]
    assert at == sorted(at), lines
    last_finding = max(i for i, line in enumerate(lines) if is_finding(line))
    assert last_finding < at[0], lines


def test_the_yaml_problem_comes_before_the_note_that_points_above_it(tmp_path):
    """AC 1: the YAML error, then the note, then the count, last."""
    root = project(tmp_path, work={})
    obj(root, "taxonomy", "invoice", name="Invoice")
    (store(root, "taxonomy") / "invoice" / TAXONOMY_STATE).write_text("a: [unclosed\n")
    code, lines = combined(root)
    assert code == 1, lines
    assert lines[0].startswith(f"error: docs/taxonomy/invoice/{TAXONOMY_STATE}: "), lines
    assert lines[1] == SKIPPED
    assert lines[2:] == CHECKED


def test_the_unread_files_note_follows_every_finding(tmp_path):
    """AC 2: an item file that cannot be read gives the note that its
    references were not checked; it comes after the findings, before the
    count."""
    root = project(tmp_path, work={})
    obj(root, "taxonomy", "invoice", name="Invoice")
    item = root / "docs" / "work" / "2026-01-01-broken"
    item.mkdir(parents=True)
    (item / "tcw-work-item.yaml").write_text("title: [unclosed\n")
    code, lines = combined(root)
    assert code == 1, lines
    assert any(line.startswith(NOT_CHECKED) for line in lines), lines
    assert_findings_then_run_lines(lines, NOT_CHECKED)


def test_an_override_is_still_said_first(tmp_path, monkeypatch, capsys):
    """AC 5: a `TCW_PROJECT_<ID>` override line comes before every finding,
    as it did before TCW-206. Run in process with both streams sent to one
    buffer, which records the order of the writes. The finding is the
    manifest entry the override replaces, reported as `unresolved`."""
    from tcw.cli import main
    orchestrator = tmp_path / "orchestrator"
    core = tmp_path / "core"
    for root, body, where in (
            (orchestrator, "id: root-project\nchildren:\n- core-project\n",
             {"core-project": "./core"}),
            (core, "id: core-project\nparents:\n- root-project\n",
             {"root-project": "../orchestrator"})):
        root.mkdir()
        write_config(root, body, encoding="utf-8")
        write_manifest(root, where)
    monkeypatch.setenv("XDG_CACHE_HOME", str(tmp_path / "cache"))
    monkeypatch.setenv("TCW_PROJECT_CORE_PROJECT", str(core))
    monkeypatch.chdir(orchestrator)
    one = io.StringIO()
    monkeypatch.setattr(sys, "stdout", one)
    monkeypatch.setattr(sys, "stderr", one)
    main(["validate"])
    lines = one.getvalue().splitlines()
    assert lines[0].startswith("connected project 'core-project' is overridden by "
                               "TCW_PROJECT_CORE_PROJECT"), lines
    assert any(is_finding(line) for line in lines), lines
    assert lines[-1].endswith(" unresolved"), lines


def test_a_reader_that_stops_early_still_leaves_the_count(tmp_path):
    """When whoever reads standard output has closed it before the findings
    are written (`tcw validate | head -0`), the flush before the run lines
    fails; the run lines and the count still go to standard error, as the
    count did before TCW-206, and the exit code is 1."""
    root = project(tmp_path, work={})
    obj(root, "taxonomy", "invoice", name="Invoice")
    (store(root, "taxonomy") / "invoice" / TAXONOMY_STATE).write_text("a: [unclosed\n")
    read, write = os.pipe()
    os.close(read)                  # the reader is gone before anything is written
    try:
        result = subprocess.run([sys.executable, "-m", "tcw.cli", "validate"], cwd=root,
                                stdout=write, stderr=subprocess.PIPE, text=True,
                                timeout=120)
    finally:
        os.close(write)
    assert result.returncode == 1, result.stderr
    lines = result.stderr.splitlines()
    assert lines[-len(CHECKED) - 1:] == [SKIPPED, *CHECKED], result.stderr
    assert "Traceback" not in result.stderr
