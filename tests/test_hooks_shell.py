"""TCW-233: a hook or `generate` command runs in `sh` on every system, on
Windows the `sh` of Git for Windows, so one hook works on all three."""

from __future__ import annotations

import os
import shutil
import sys
from pathlib import Path

import pytest

from tcw.work import hooks
from tcw.work.config import Binding
from tcw.work.hooks import run_bindings, shell_args

windows = pytest.mark.skipif(sys.platform != "win32", reason="the Windows shell")


@pytest.fixture(autouse=True)
def fresh_lookup():
    hooks._windows_sh.cache_clear()
    yield
    hooks._windows_sh.cache_clear()


def _run(command: str, tmp_path: Path, env: dict | None = None):
    return run_bindings([Binding("command", command)], tmp_path,
                     {**os.environ, **(env or {})}, timeout=30, label="pre")


@windows
def test_ac1_an_exit_after_a_semicolon_fails_the_hook(tmp_path, capfd):
    failure = _run("printf x; exit 3", tmp_path)
    assert failure is not None and "failed (exit 3)" in str(failure), failure
    assert capfd.readouterr().err == "x"


@windows
def test_ac2_a_variable_is_expanded(tmp_path, capfd):
    assert _run('echo "$TCW_SLUG"', tmp_path, {"TCW_SLUG": "app.work/x"}) is None
    assert capfd.readouterr().err.strip() == "app.work/x"


def test_ac3_off_windows_the_command_goes_to_the_shell_unchanged(monkeypatch):
    monkeypatch.setattr(sys, "platform", "linux")
    assert shell_args("a; b") == ("a; b", True)


def test_ac3_on_windows_the_command_goes_to_sh(monkeypatch, tmp_path):
    sh = tmp_path / "bin" / "sh.exe"
    sh.parent.mkdir()
    sh.write_bytes(b"")
    monkeypatch.setattr(sys, "platform", "win32")
    monkeypatch.setenv("PATH", str(sh.parent))
    assert shell_args("a; b") == ([str(sh), "-c", "a; b"], False)


def test_ac4_the_current_folder_is_never_searched(monkeypatch, tmp_path):
    planted = tmp_path / "sh.exe"
    planted.write_bytes(b"")
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(sys, "platform", "win32")
    monkeypatch.setenv("PATH", os.pathsep.join([".", "", "relative"]))
    assert shell_args("x") == ("x", True)


def test_ac4_the_sh_beside_git_for_windows_is_found(monkeypatch, tmp_path):
    git = tmp_path / "Git" / "cmd" / "git.exe"
    sh = tmp_path / "Git" / "bin" / "sh.exe"
    bash = tmp_path / "Git" / "cmd" / "bash.exe"
    for f in (git, sh, bash):
        f.parent.mkdir(parents=True, exist_ok=True)
        f.write_bytes(b"")
    monkeypatch.setattr(sys, "platform", "win32")
    monkeypatch.setenv("PATH", str(git.parent))
    args, shell = shell_args("x")
    assert (args, shell) == ([str(sh.resolve()), "-c", "x"], False)
    assert "bash" not in Path(args[0]).name


def test_ac5_with_no_sh_and_no_git_cmd_runs_it(monkeypatch, tmp_path):
    monkeypatch.setattr(sys, "platform", "win32")
    monkeypatch.setenv("PATH", str(tmp_path))
    assert shell_args("x") == ("x", True)


@windows
def test_the_sh_found_here_is_not_wsl_bash():
    found = hooks._windows_sh()
    if found is None and shutil.which("git") is None:
        pytest.skip("no Git for Windows on this machine")
    assert found is not None
    assert Path(found).name.lower() == "sh.exe"
    assert "system32" not in found.lower()
