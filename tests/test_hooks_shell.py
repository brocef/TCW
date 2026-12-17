"""TCW-233: a hook or `generate` command runs in `sh` on every system, on
Windows the `sh` of Git for Windows, so one hook works on all three."""

from __future__ import annotations

import os
import shutil
import subprocess
import sys
import time
from pathlib import Path

import pytest

from tcw.work import hooks
from tcw.work.config import Binding
from tcw.work.hooks import run_bindings, shell_args

windows = pytest.mark.skipif(sys.platform != "win32", reason="the Windows shell")


@pytest.fixture(autouse=True)
def fresh_lookup():
    hooks._windows_sh.cache_clear()
    hooks._warn_no_sh.cache_clear()
    yield
    hooks._windows_sh.cache_clear()
    hooks._warn_no_sh.cache_clear()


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


def _files(*paths: Path) -> None:
    for f in paths:
        f.parent.mkdir(parents=True, exist_ok=True)
        f.write_bytes(b"")


@pytest.mark.parametrize("where", ["tools", "ProgramData/chocolatey/bin"])
def test_ac4_a_git_outside_a_git_install_names_no_sh(monkeypatch, tmp_path, where):
    """A `git.exe` that is not in a Git for Windows install, such as one in
    `C:\\tools` or a package manager's shim, leads to no `sh`: climbing from
    it would reach a folder any user may write to, where a planted
    `bin/sh.exe` would then run every hook (review round 1, finding 1)."""
    git = tmp_path / where / "git.exe"
    planted = [tmp_path / "bin" / "sh.exe", tmp_path / "usr" / "bin" / "sh.exe",
               git.parent / "bin" / "sh.exe", git.parent.parent / "usr" / "bin" / "sh.exe",
               git.parent.parent.parent / "bin" / "sh.exe"]
    _files(git, *planted)
    monkeypatch.setattr(sys, "platform", "win32")
    monkeypatch.setenv("PATH", str(git.parent))
    assert shell_args("x") == ("x", True)


def test_ac4_a_folder_named_bin_is_not_an_install_without_cmd_git(monkeypatch, tmp_path):
    git = tmp_path / "Planted" / "bin" / "git.exe"
    _files(git, tmp_path / "Planted" / "usr" / "bin" / "sh.exe")
    monkeypatch.setattr(sys, "platform", "win32")
    monkeypatch.setenv("PATH", str(git.parent))
    assert shell_args("x") == ("x", True)


@pytest.mark.parametrize("git_in", ["cmd", "bin", "mingw64/bin"])
def test_ac4_every_git_of_an_install_leads_to_its_sh(monkeypatch, tmp_path, git_in):
    root = tmp_path / "Git"
    sh = root / "usr" / "bin" / "sh.exe"
    _files(root / "cmd" / "git.exe", root / git_in / "git.exe", sh)
    monkeypatch.setattr(sys, "platform", "win32")
    monkeypatch.setenv("PATH", str(root / git_in))
    assert shell_args("x") == ([str(sh.resolve()), "-c", "x"], False)


def test_a_path_entry_in_quotes_is_searched(monkeypatch, tmp_path):
    sh = tmp_path / "Program Files" / "Git" / "usr" / "bin" / "sh.exe"
    _files(sh)
    monkeypatch.setattr(sys, "platform", "win32")
    monkeypatch.setenv("PATH", f'"{sh.parent}"')
    assert shell_args("x") == ([str(sh), "-c", "x"], False)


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


# --- TCW-237: running a hook in cmd is said, once -------------------------------

NO_SH = ("warning: no sh was found on PATH or beside git.exe, so hooks and generate "
         "commands run in cmd.exe, which reads a command written for sh differently; "
         "install Git for Windows, or put its sh on PATH\n")


def test_with_no_sh_a_warning_is_printed_once(monkeypatch, tmp_path, capsys):
    monkeypatch.setattr(sys, "platform", "win32")
    monkeypatch.setenv("PATH", str(tmp_path))
    assert shell_args("x") == ("x", True)
    assert shell_args("y") == ("y", True)
    printed = capsys.readouterr()
    assert printed.err == NO_SH and printed.out == ""


def test_with_sh_nothing_is_printed(monkeypatch, tmp_path, capsys):
    sh = tmp_path / "bin" / "sh.exe"
    sh.parent.mkdir()
    sh.write_bytes(b"")
    monkeypatch.setattr(sys, "platform", "win32")
    monkeypatch.setenv("PATH", str(sh.parent))
    assert shell_args("x") == ([str(sh), "-c", "x"], False)
    assert capsys.readouterr() == ("", "")


def test_off_windows_nothing_is_printed(monkeypatch, tmp_path, capsys):
    monkeypatch.setattr(sys, "platform", "linux")
    monkeypatch.setenv("PATH", str(tmp_path))
    assert shell_args("x") == ("x", True)
    assert capsys.readouterr() == ("", "")


def _running(pid: str) -> bool:
    """Whether Windows process `pid` is still running."""
    listed = subprocess.run(["tasklist", "/FI", f"PID eq {pid}", "/NH"], capture_output=True,
                            text=True, encoding="utf-8", errors="replace",
                            stdin=subprocess.DEVNULL).stdout
    return f" {pid} " in listed


def test_a_hook_over_its_timeout_is_stopped_at_the_timeout(tmp_path):
    """TCW-243: on Windows `tcw` used to wait for a timed-out hook to end by
    itself, since only `sh` was killed and the `sleep` it started kept the
    output pipes open."""
    if sys.platform == "win32" and hooks._windows_sh() is None:
        pytest.skip("no sh on PATH or beside git.exe")
    started = time.monotonic()
    failure = run_bindings([Binding("command", "sleep 30")], tmp_path, dict(os.environ),
                           timeout=1, label="pre")
    took = time.monotonic() - started
    assert failure is not None and "exceeded the 1s timeout" in str(failure), failure
    assert took < 6, f"returned {took:.1f}s after a 1s timeout"


@windows
def test_a_hook_over_its_timeout_leaves_nothing_it_started_running(tmp_path):
    """TCW-243: what a script started, an MSYS `sleep` whose parent has exited
    and which `taskkill /T` cannot reach, is ended with the hook."""
    if hooks._windows_sh() is None:
        pytest.skip("no sh on PATH or beside git.exe")
    (tmp_path / "wait.sh").write_text(
        "sleep 30 &\nsleep 1\ncat /proc/$!/winpid > sleep.pid\nwait\n", encoding="utf-8", newline="\n")
    pid = None
    try:
        started = time.monotonic()
        failure = run_bindings([Binding("command", "sh wait.sh")], tmp_path, dict(os.environ),
                               timeout=3, label="pre")
        took = time.monotonic() - started
        assert failure is not None and "exceeded the 3s timeout" in str(failure), failure
        pid = (tmp_path / "sleep.pid").read_text().strip()
        assert pid, "the script never wrote its sleep's pid; the test proves nothing"
        assert took < 8, f"returned {took:.1f}s after a 3s timeout"
        deadline = time.monotonic() + 5
        while _running(pid) and time.monotonic() < deadline:
            time.sleep(0.1)
        assert not _running(pid), f"the hook's sleep ({pid}) outlived the timeout"
    finally:
        if pid:
            subprocess.run(["taskkill", "/F", "/PID", pid], capture_output=True,
                           stdin=subprocess.DEVNULL)
