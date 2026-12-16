"""`tcw` writes UTF-8 to a pipe or a file whatever the system's encoding.

On Windows, Python gives a redirected stdout the system's ANSI code page
(cp1252 on an English install). Stage instructions hold characters it cannot
encode, such as `→`, so `tcw work stage prompt implement > file` failed with
"'charmap' codec can't encode character", and an agent reading a stage's text
through a pipe got none of it. `PYTHONIOENCODING=cp1252` reproduces that
stream on any system.
"""

from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path

import pytest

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


def test_an_error_message_reaches_a_pipe_in_utf8(tmp_path):
    """stderr gets the same treatment: an error naming a non-ASCII argument
    is written, not replaced by an encoding traceback."""
    root = make_project(tmp_path, "demo")
    done = _tcw(root, "work", "show", f"no{ARROW}such", encoding="cp1252")
    stderr = done.stderr.decode("utf-8")
    assert "codec can't encode" not in stderr, stderr
    assert "Traceback" not in stderr, stderr
    assert f"no{ARROW}such" in stderr, stderr
