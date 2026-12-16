"""`tcw` writes UTF-8 to a pipe or a file whatever the system's encoding.

On Windows, Python gives a redirected stdout the system's ANSI code page
(cp1252 on an English install). Stage instructions hold characters it cannot
encode, such as `→`, so `tcw work stage prompt implement > file` failed with
"'charmap' codec can't encode character", and an agent reading a stage's text
through a pipe got none of it. `PYTHONIOENCODING=cp1252` reproduces that
stream on any system.
"""

from __future__ import annotations

import io
import os
import subprocess
import sys
from pathlib import Path

import pytest

from tcw.cli import _is_terminal, _write_utf8
from tests.work.projects import make_project

ARROW = "→"


def _tcw(cwd: Path, *args: str, encoding: str | None) -> subprocess.CompletedProcess:
    env = {k: v for k, v in os.environ.items()
           if k not in ("PYTHONIOENCODING", "PYTHONUTF8")}
    if encoding is not None:
        env["PYTHONIOENCODING"] = encoding
    env["TCW_STDIN_TIMEOUT"] = "0"
    return subprocess.run([sys.executable, "-m", "tcw.cli", *args], cwd=cwd,
                          env=env, capture_output=True, stdin=subprocess.DEVNULL)


def _assert_utf8_output(done: subprocess.CompletedProcess) -> str:
    stderr = done.stderr.decode("utf-8", "replace")
    assert "codec can't encode" not in stderr, stderr
    assert done.returncode == 0, stderr
    return done.stdout.decode("utf-8")


TITLE = f"Export {ARROW} CSV \u2014 caf\u00e9"


@pytest.mark.parametrize("encoding", ["cp1252", "ascii", None],
                         ids=["code page 1252", "ascii", "the system's own"])
def test_non_ascii_output_reaches_a_pipe_whole(tmp_path, encoding):
    root = make_project(tmp_path, "demo")
    slug = _assert_utf8_output(
        _tcw(root, "work", "new", TITLE, encoding=None)).strip()
    text = _assert_utf8_output(
        _tcw(root, "work", "show", slug, encoding=encoding))
    assert TITLE in text, text


def test_output_sent_to_the_null_device_does_not_stop_the_command(tmp_path):
    """On Windows `isatty()` is true for every character device, the null
    device `NUL` included, so a check for a terminal that asked only that
    left `> NUL` in cp1252, and the command stopped with "'charmap' codec
    can't encode"."""
    root = make_project(tmp_path, "demo")
    slug = _assert_utf8_output(
        _tcw(root, "work", "new", TITLE, encoding=None)).strip()
    env = {k: v for k, v in os.environ.items()
           if k not in ("PYTHONIOENCODING", "PYTHONUTF8")}
    env.update(PYTHONIOENCODING="cp1252", TCW_STDIN_TIMEOUT="0")
    with open(os.devnull, "w") as null:
        done = subprocess.run([sys.executable, "-m", "tcw.cli", "work", "show", slug],
                              cwd=root, env=env, stdout=null, stderr=subprocess.PIPE,
                              stdin=subprocess.DEVNULL)
    stderr = done.stderr.decode("utf-8", "replace")
    assert "codec can't encode" not in stderr, stderr
    assert done.returncode == 0, stderr


def test_the_null_device_is_not_a_terminal():
    with open(os.devnull, "w") as null:
        assert not _is_terminal(null)


def test_an_error_message_reaches_a_pipe_in_utf8(tmp_path):
    """stderr gets the same treatment: an error naming a non-ASCII argument
    is written, not replaced by an encoding traceback."""
    root = make_project(tmp_path, "demo")
    done = _tcw(root, "work", "show", f"no{ARROW}such", encoding="cp1252")
    stderr = done.stderr.decode("utf-8")
    assert "codec can't encode" not in stderr, stderr
    assert "Traceback" not in stderr, stderr
    assert f"no{ARROW}such" in stderr, stderr


class _Terminal(io.TextIOWrapper):
    def isatty(self) -> bool:
        return True


def _stream(errors: str, kind=io.TextIOWrapper) -> io.TextIOWrapper:
    return kind(io.BytesIO(), encoding="cp1252", errors=errors)


def test_each_stream_keeps_its_error_handler(monkeypatch):
    """`reconfigure(encoding=...)` alone resets the handler to `strict`, so a
    lone surrogate (a folder name that is not valid text, which `tcw
    validate` reports) stopped the command instead of being written."""
    out, err = _stream("surrogateescape"), _stream("backslashreplace")
    monkeypatch.setattr(sys, "stdout", out)
    monkeypatch.setattr(sys, "stderr", err)
    _write_utf8()
    assert (out.encoding, out.errors) == ("utf-8", "surrogateescape")
    assert (err.encoding, err.errors) == ("utf-8", "backslashreplace")
    err.write("bad\udc80name")
    err.flush()
    assert err.buffer.getvalue() == b"bad\\udc80name"


def test_a_terminal_is_left_in_its_own_encoding(monkeypatch):
    """A terminal already gets what it expects; only a pipe or a file is
    changed."""
    term = _stream("strict", _Terminal)
    monkeypatch.setattr("tcw.cli._is_terminal", lambda stream: stream is term)
    monkeypatch.setattr(sys, "stdout", term)
    monkeypatch.setattr(sys, "stderr", term)
    _write_utf8()
    assert term.encoding == "cp1252"


@pytest.mark.skipif(sys.platform != "win32", reason="a Windows console")
def test_a_windows_console_is_a_terminal(tmp_path):
    """A child given a console of its own, its output not redirected, finds
    it a terminal; the same child's `NUL` is not."""
    report = tmp_path / "report.txt"
    script = ("import sys; from tcw.cli import _is_terminal; "
              f"open({str(report)!r}, 'w').write("
              "str(_is_terminal(sys.stdout)) + ' ' + str(_is_terminal(open('NUL', 'w'))))")
    subprocess.run([sys.executable, "-c", script], check=True, timeout=60,
                   creationflags=subprocess.CREATE_NEW_CONSOLE)
    assert report.read_text() == "True False"
