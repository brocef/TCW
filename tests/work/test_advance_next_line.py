"""After `tcw work advance` moves an item onto a stage with instructions, one
standard-error line names how to load them; standard output stays the stage
name alone. The Jira twin is in `tests/work/jira/test_jira_advance.py`."""

import io
import sys

import pytest

from tcw import exit as codes
from tcw.cli import main
from tcw.work import cli as work_cli
from tcw.work.advance import Outcome
from tests.work.projects import make_project

NEXT = "next: before working the "


def run(argv, cwd, monkeypatch, capsys, stdin=""):
    monkeypatch.chdir(cwd)
    monkeypatch.setattr(sys, "stdin", io.StringIO(stdin))
    try:
        code = main(argv)
    except SystemExit as stop:
        code = stop.code if isinstance(stop.code, int) else 1
    captured = capsys.readouterr()
    return code, captured.out, captured.err


def next_lines(err: str) -> list[str]:
    return [line for line in err.splitlines() if line.startswith(NEXT)]


def project(tmp_path, monkeypatch, capsys, stages=None):
    """A filesystem project with spec and plan enabled, and one item at
    request whose request is written."""
    root = make_project(tmp_path, "p", config={"stages": stages if stages is not None else {
        "spec": {"enabled": True}, "plan": {"enabled": True}}})
    code, out, err = run(["work", "new", "Refund a payment"], root, monkeypatch,
                         capsys, stdin="Refund a payment when asked.\n")
    assert code == 0, err
    return root, out.strip()


def test_a_move_names_the_next_stage_instructions(tmp_path, monkeypatch, capsys):
    root, slug = project(tmp_path, monkeypatch, capsys)
    code, out, err = run(["work", "advance", slug], root, monkeypatch, capsys)
    assert code == codes.OK, err
    assert out == "spec\n"
    assert next_lines(err) == [
        f"next: before working the `spec` stage, load its instructions in full "
        f"with `tcw work stage prompt spec {slug}` (where the TCW plugin is "
        f"installed, the `stage-prompt` skill)."]


def test_a_move_with_a_failed_post_hook_still_names_them(tmp_path, monkeypatch,
                                                         capsys):
    root, slug = project(tmp_path, monkeypatch, capsys, stages={
        "spec": {"enabled": True, "post": [{"command": "exit 1"}]}})
    code, out, err = run(["work", "advance", slug], root, monkeypatch, capsys)
    assert code == codes.MOVED_WITH_PROBLEM, err
    assert out == "spec\n"
    assert len(next_lines(err)) == 1
    assert f"`tcw work stage prompt spec {slug}`" in next_lines(err)[0]


def test_a_move_back_to_inbox_names_the_command_with_no_item(tmp_path, monkeypatch,
                                                             capsys):
    root, slug = project(tmp_path, monkeypatch, capsys)
    code, out, err = run(["work", "advance", slug, "--to", "inbox", "--force",
                          "--reason", "not yet"], root, monkeypatch, capsys)
    assert code == codes.OK, err
    assert out == "inbox\n"
    assert len(next_lines(err)) == 1
    assert "`tcw work stage prompt inbox`" in next_lines(err)[0]
    assert slug not in next_lines(err)[0]


def test_a_dry_run_names_nothing(tmp_path, monkeypatch, capsys):
    root, slug = project(tmp_path, monkeypatch, capsys)
    code, out, err = run(["work", "advance", slug, "--dry-run"], root, monkeypatch,
                         capsys)
    assert code == codes.OK, err
    assert "would move" in err
    assert next_lines(err) == []


def test_a_refused_move_names_nothing(tmp_path, monkeypatch, capsys):
    root, slug = project(tmp_path, monkeypatch, capsys)
    code, _, err = run(["work", "advance", slug, "--to", "implement"], root,
                       monkeypatch, capsys)
    assert code == codes.REFUSED, err
    assert next_lines(err) == []


def test_a_move_to_completed_names_nothing(tmp_path, monkeypatch, capsys):
    root, slug = project(tmp_path, monkeypatch, capsys, stages={
        "review": {"enabled": False}, "qa": {"enabled": False}})
    for _ in range(4):
        code, out, err = run(["work", "advance", slug], root, monkeypatch, capsys)
        assert code == codes.OK, err
        if out == "completed\n":
            break
    assert out == "completed\n"
    assert next_lines(err) == []


def test_an_error_names_nothing(tmp_path, monkeypatch, capsys):
    """The backend reported a stage other than the one asked for."""
    root, slug = project(tmp_path, monkeypatch, capsys)
    monkeypatch.setattr(work_cli, "advance_item", lambda *a, **k: Outcome(
        codes.ERROR, "spec", ("asked the backend to move it, but it reports spec",)))
    code, _, err = run(["work", "advance", slug], root, monkeypatch, capsys)
    assert code == codes.ERROR
    assert next_lines(err) == []
