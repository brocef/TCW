"""`tcw migrate`'s check after the local phases leaves the command state as it
found it (TCW-215).

The check drops what the command had read, since the run has just rewritten
the files, by ending the command and starting another. Under `tcw migrate`
the CLI ends that second one. Called from Python with no command open, it
used to start one and leave it open for the rest of the process, so every
later `FsProjectRegistry.open` of the same folder returned the first registry
made, stale.
"""

from __future__ import annotations

import pytest

from tcw import config as layered
from tcw.migrate import execute
from tcw.store import project
from tests.projectfiles import write_config


def _project(tmp_path):
    root = tmp_path / "app"
    write_config(root, "id: app\n")
    return root


def test_check_after_leaves_no_command_open(tmp_path):
    root = _project(tmp_path)
    assert layered.command_state() is None
    execute.check_after(root, [], work=False)
    assert layered.command_state() is None, "check_after left a command open"
    assert project._OPEN is None, "check_after left the registry cache on"


def test_check_after_keeps_a_command_open(tmp_path):
    root = _project(tmp_path)
    layered.begin_command()
    try:
        layered.command_state()["marker"] = True
        execute.check_after(root, [], work=False)
        state = layered.command_state()
        assert state is not None, "check_after ended the caller's command"
        assert "marker" not in state, "check_after kept what the command had read"
        assert project._OPEN is not None
    finally:
        layered.end_command()


def test_check_after_that_raises_leaves_no_command_open(tmp_path, monkeypatch):
    """The command `check_after` began is ended on the way out of a check
    that raises, not only one that returns."""
    root = _project(tmp_path)

    def broken(*args, **kwargs):
        raise RuntimeError("the check failed")

    monkeypatch.setattr(execute, "_check_after", broken)
    assert layered.command_state() is None
    with pytest.raises(RuntimeError, match="the check failed"):
        execute.check_after(root, [], work=False)
    assert layered.command_state() is None, "check_after left a command open"
    assert project._OPEN is None, "check_after left the registry cache on"
