"""An interrupted `tcw` command (Ctrl-C) ends with one line, no traceback,
and by SIGINT, as an interrupted program normally does (TCW-139).

In-process, `main` returns 130 (`tcw.exit.INTERRUPTED`) and leaves the
process alone, because the suite and the eval harness call it that way. The
console command goes through `run`, which ends the process by SIGINT, so a
shell shows status 130 and a shell loop around `tcw` stops.

The tests that send a real interrupt wait for the hook to say it is running
(a file it writes), never for a fixed time, so a loaded machine only makes
them slower.
"""

from __future__ import annotations

import os
import signal
import subprocess
import sys
import textwrap
import time
from pathlib import Path

import pytest

from tcw.exit import INTERRUPTED
from tests.work.projects import make_project

pytestmark = pytest.mark.skipif(sys.platform == "win32",
                                reason="process groups and SIGINT are POSIX")

WAIT = 60          # seconds: generous, for a loaded machine


def _env(tmp_path: Path) -> dict[str, str]:
    env = dict(os.environ)
    env["HOME"] = str(tmp_path / "home")
    env["XDG_CONFIG_HOME"] = str(tmp_path / "xdg")
    env["TCW_STDIN_TIMEOUT"] = "0"
    return env


def _tcw(argv: list[str], cwd: Path, tmp_path: Path) -> subprocess.CompletedProcess:
    return subprocess.run([sys.executable, "-m", "tcw.cli", *argv], cwd=cwd,
                          env=_env(tmp_path), stdin=subprocess.DEVNULL,
                          capture_output=True, text=True, timeout=WAIT)


def _new_item(project: Path, tmp_path: Path) -> str:
    made = _tcw(["work", "new", "Thing"], project, tmp_path)
    assert made.returncode == 0, made.stderr
    return made.stdout.strip().splitlines()[-1]


def _default_sigint() -> None:
    """In the child, before `tcw` starts: put Ctrl-C back to its default.
    A suite started as a background job of a non-interactive shell runs
    with SIGINT ignored, and a child inherits that, so without this the
    signal these tests send would never reach `tcw` (review of TCW-139)."""
    signal.signal(signal.SIGINT, signal.SIG_DFL)


def _interrupted(argv: list[str], cwd: Path, tmp_path: Path,
                 ready: Path) -> tuple[int, str, str]:
    """Run `tcw <argv>` in its own process group, as a terminal runs its
    foreground job; once `ready` exists, send SIGINT to that whole group, as
    a terminal's Ctrl-C does. Return the return code and both streams."""
    child = subprocess.Popen(
        [sys.executable, "-m", "tcw.cli", *argv], cwd=cwd, env=_env(tmp_path),
        stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
        text=True, process_group=0, preexec_fn=_default_sigint)
    try:
        deadline = time.monotonic() + WAIT
        while not ready.exists():
            if child.poll() is not None:
                out, err = child.communicate()
                pytest.fail(f"tcw ended before its hook ran ({child.returncode}):\n"
                            f"{out}\n{err}")
            if time.monotonic() > deadline:
                pytest.fail(f"the hook did not start within {WAIT}s")
            time.sleep(0.05)
        os.killpg(child.pid, signal.SIGINT)
        out, err = child.communicate(timeout=WAIT)
        return child.returncode, out, err
    finally:
        if child.poll() is None:
            try:
                os.killpg(child.pid, signal.SIGKILL)
            except ProcessLookupError:
                pass
            child.communicate()


def _assert_one_line(err: str, command: str) -> None:
    """The one line, and none of what it replaces."""
    assert err.splitlines()[-1] == f"{command}: interrupted", err
    assert "Traceback" not in err, err
    assert "KeyboardInterrupt" not in err, err


def _ready_hook(tmp_path: Path) -> tuple[str, Path]:
    """A shell command that writes its own process number to `ready`, in one
    step (written aside, then renamed), and then becomes a long sleep."""
    ready = tmp_path / "ready"
    aside = tmp_path / "ready.tmp"
    return f"printf %s $$ > {aside}; mv {aside} {ready}; exec sleep 60", ready


# -- main, in process ----------------------------------------------------------------------


def test_main_turns_an_interrupt_into_one_line_and_130(monkeypatch, capsys, tmp_path):
    import tcw.cli
    elsewhere = tmp_path / "elsewhere"
    elsewhere.mkdir()
    monkeypatch.chdir(tmp_path)

    def interrupted(args, command):
        os.chdir(elsewhere)
        raise KeyboardInterrupt

    monkeypatch.setattr(tcw.cli, "_dispatch", interrupted)
    assert tcw.cli.main(["work", "list"]) == INTERRUPTED == 130
    captured = capsys.readouterr()
    assert captured.err == "tcw work list: interrupted\n"
    assert captured.out == ""
    assert Path.cwd() == tmp_path


def test_an_interrupt_before_the_command_line_is_read_says_tcw(monkeypatch, capsys):
    import tcw.cli

    def parser():
        raise KeyboardInterrupt

    monkeypatch.setattr(tcw.cli, "build_parser", parser)
    assert tcw.cli.main(["work", "list"]) == 130
    captured = capsys.readouterr()
    assert captured.err == "tcw: interrupted\n"
    assert captured.out == ""


def test_main_reports_no_interrupt_when_none_happened(monkeypatch, capsys):
    """The flag `run` reads is reset by every call of `main`."""
    import tcw.cli
    monkeypatch.setattr(tcw.cli, "_dispatch",
                        lambda args, command: (_ for _ in ()).throw(KeyboardInterrupt))
    tcw.cli.main(["work", "list"])
    assert tcw.cli._interrupted is True
    monkeypatch.setattr(tcw.cli, "_dispatch", lambda args, command: 0)
    assert tcw.cli.main(["work", "list"]) == 0
    assert tcw.cli._interrupted is False


# -- run, the console command --------------------------------------------------------------


def _run_with(main_body: str, tmp_path: Path) -> subprocess.CompletedProcess:
    """`tcw.cli.run()` in a child Python, with `main` replaced by `main_body`."""
    script = ("import tcw.cli\n\n"
              "def main(argv=None):\n"
              f"{textwrap.indent(main_body, '    ')}\n"
              "tcw.cli.main = main\n"
              "tcw.cli.run()\n")
    return subprocess.run([sys.executable, "-c", script], cwd=tmp_path,
                          capture_output=True, text=True, timeout=WAIT)


def test_run_ends_the_process_by_sigint_after_an_interrupt(tmp_path):
    done = _run_with("print('partial output')\n"
                     "tcw.cli._interrupted = True\n"
                     "return 130\n", tmp_path)
    assert done.returncode == -signal.SIGINT, (done.returncode, done.stderr)
    assert done.stdout == "partial output\n"     # flushed before the signal
    assert "Traceback" not in done.stderr


def test_run_exits_normally_when_main_was_not_interrupted(tmp_path):
    done = _run_with("tcw.cli._interrupted = False\nreturn 130\n", tmp_path)
    assert done.returncode == 130, done.stderr
    done = _run_with("tcw.cli._interrupted = False\nreturn 3\n", tmp_path)
    assert done.returncode == 3, done.stderr


def test_the_console_command_is_run():
    """The installed `tcw` command and `python -m tcw.cli` both go through
    `run`, so both end by SIGINT."""
    import tomllib
    root = Path(__file__).resolve().parent.parent
    scripts = tomllib.loads((root / "pyproject.toml").read_text())["project"]["scripts"]
    assert scripts["tcw"] == "tcw.cli:run"
    assert 'if __name__ == "__main__":\n    run()' in (root / "tcw/cli.py").read_text()


# -- a real interrupt ----------------------------------------------------------------------


def test_a_real_interrupt_during_advance_ends_with_one_line_and_sigint(tmp_path):
    hook, ready = _ready_hook(tmp_path)
    project = make_project(tmp_path, "p", config={
        "stages": {"spec": {"pre": [{"command": hook}]}}})
    item = _new_item(project, tmp_path)

    code, out, err = _interrupted(["work", "advance", item], project, tmp_path, ready)

    assert code == -signal.SIGINT, (code, err)
    assert out == ""
    _assert_one_line(err, "tcw work advance")
    shown = _tcw(["work", "show", item], project, tmp_path)
    assert "stage: request" in shown.stdout, shown.stdout + shown.stderr


def test_a_real_interrupt_kills_a_running_generate_hook(tmp_path):
    hook, ready = _ready_hook(tmp_path)
    project = make_project(tmp_path, "p", config={
        "stages": {"spec": {"prompt": [{"generate": hook}]}}})
    item = _new_item(project, tmp_path)
    pid = None
    try:
        code, out, err = _interrupted(["work", "stage", "prompt", "spec", item],
                                      project, tmp_path, ready)
        pid = int(ready.read_text())
        assert code == -signal.SIGINT, (code, err)
        _assert_one_line(err, "tcw work stage prompt")
        deadline = time.monotonic() + 10
        while True:
            try:
                os.kill(pid, 0)
            except ProcessLookupError:
                break
            assert time.monotonic() < deadline, f"the hook {pid} is still running"
            time.sleep(0.05)
    finally:
        if pid is None and ready.exists():
            pid = int(ready.read_text())
        if pid is not None:
            try:
                os.kill(pid, signal.SIGKILL)
            except ProcessLookupError:
                pass
