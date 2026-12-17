"""The `generate` resource contract.

These are the criteria the spec called the riskiest in C3, and they are written
so the failure modes that do not announce themselves — unbounded memory, a
deadlocked drain, an orphaned grandchild — fail loudly rather than hang.
"""

import shlex
import os
import signal
import subprocess
import sys
import time
from pathlib import Path

import pytest

from tcw.work import generate
from tcw.work.generate import GenerateError, run_generate

ENV = dict(os.environ)


def _run(command, tmp_path, *, stdin="", timeout=10, cap=64 * 1024):
    return run_generate(command, tmp_path, ENV, stdin, timeout, cap)


def test_stdout_becomes_the_text(tmp_path):
    assert _run("printf 'hello'", tmp_path).text == "hello"


def test_stdin_is_delivered(tmp_path):
    assert _run("cat", tmp_path, stdin='{"item": 1}').text == '{"item": 1}'


def test_a_script_that_never_reads_stdin_does_not_raise_brokenpipe(tmp_path):
    """The parent writes into a pipe nobody is reading. That is the script's
    choice, not a TCW crash."""
    big = "x" * (1024 * 1024)          # larger than a pipe buffer, so the write blocks
    assert _run("printf 'done'", tmp_path, stdin=big).text == "done"


def test_a_non_zero_exit_discards_everything_it_printed(tmp_path):
    with pytest.raises(GenerateError) as e:
        _run("printf 'half a prompt'; exit 3", tmp_path)
    assert "exit 3" in str(e.value)
    assert "discarded" in str(e.value)
    # The failure carries no text at all — an implementation that returned the
    # partial output *and* raised would pass a status-only check.
    assert not hasattr(e.value, "text")


def test_exactly_the_cap_succeeds_and_one_byte_over_fails(tmp_path):
    cap = 1024
    assert len(_run(f"printf 'a%.0s' $(seq {cap})", tmp_path, cap=cap).text) == cap
    with pytest.raises(GenerateError) as e:
        _run(f"printf 'a%.0s' $(seq {cap + 1})", tmp_path, cap=cap)
    assert str(cap) in str(e.value) and "output cap" in str(e.value)


def test_the_cap_counts_bytes_not_characters(tmp_path):
    """A cap on characters is not a cap on memory. Three-byte characters make
    the difference observable: 400 of them are 1200 bytes."""
    with pytest.raises(GenerateError):
        _run("printf '好%.0s' $(seq 400)", tmp_path, cap=1000)
    assert _run("printf '好%.0s' $(seq 400)", tmp_path, cap=2000).text == "好" * 400


def test_an_unbounded_generator_fails_promptly_instead_of_buffering(tmp_path):
    """The property no functional assertion catches.

    `yes` never ends. An implementation that buffers until the child exits — what
    `subprocess.run(capture_output=True)` does — never returns here, so the
    wall-clock bound turns a hang into a failure. The timeout is far longer than
    the bound, so passing this means the *cap* ended it, not the clock.
    """
    started = time.monotonic()
    with pytest.raises(GenerateError) as e:
        _run("yes 'aaaaaaaaaaaaaaaa'", tmp_path, timeout=60, cap=64 * 1024)
    elapsed = time.monotonic() - started
    assert "output cap" in str(e.value), "ended by the timeout, not the cap"
    assert elapsed < 15, f"took {elapsed:.1f}s — output is being buffered"


def test_a_chatty_stderr_does_not_deadlock(tmp_path):
    """Draining stdout alone blocks forever once the child fills the stderr pipe.

    512 KiB is comfortably past any platform's pipe buffer (64 KiB on Linux,
    smaller on macOS), so a single-stream reader hangs here and a concurrent one
    does not.
    """
    script = tmp_path / "chatty.sh"
    script.write_text(
        "#!/bin/sh\n"
        "i=0; while [ $i -lt 8192 ]; do "
        "printf 'noisy diagnostics line %d\\n' $i >&2; i=$((i+1)); done\n"
        "printf 'the prompt'\n")
    script.chmod(0o755)
    assert _run(shlex.quote(script.as_posix()), tmp_path, timeout=60).text == "the prompt"


def test_the_timeout_fails_rather_than_truncating(tmp_path):
    with pytest.raises(GenerateError) as e:
        _run("printf 'started'; sleep 30", tmp_path, timeout=1)
    assert "timeout" in str(e.value)


def test_the_timeout_is_measured_by_the_clock(tmp_path, monkeypatch):
    """TCW-242: each short wait is made to last 0.1 s longer than it asks,
    as Windows' timer tick makes it last about 1.5 times as long. Counting
    the waits instead of reading the clock would stop the command about 6 s
    after a 1 s timeout."""
    real_wait = subprocess.Popen.wait

    def slow_wait(self, timeout=None):
        if timeout is not None and timeout < 0.5:
            time.sleep(0.1)
        return real_wait(self, timeout=timeout)
    monkeypatch.setattr(subprocess.Popen, "wait", slow_wait)
    started = time.monotonic()
    with pytest.raises(GenerateError) as e:
        _run("sleep 30", tmp_path, timeout=1)
    took = time.monotonic() - started
    assert "timeout" in str(e.value)
    assert took < 2.5, f"stopped {took:.1f}s after a 1s timeout"


@pytest.mark.skipif(sys.platform == "win32", reason="os.kill(pid, 0) terminates a process on Windows rather than probing it, and $$ there is an MSYS pid; test_a_grandchild_does_not_survive_the_kill_on_windows covers the tree kill")
def test_a_grandchild_does_not_survive_the_timeout(tmp_path):
    """`shell=True` means the child is a shell; killing it alone leaves the
    pipeline it started running, holding the pipes open."""
    marker = tmp_path / "grandchild.pid"
    script = tmp_path / "spawner.sh"
    script.write_text(
        f"#!/bin/sh\n"
        f"sh -c 'echo $$ > {marker}; sleep 30' &\n"
        f"sleep 30\n")
    script.chmod(0o755)
    with pytest.raises(GenerateError):
        _run(str(script), tmp_path, timeout=2)

    assert marker.is_file(), "the grandchild never started; the test proves nothing"
    pid = int(marker.read_text().strip())
    # Poll rather than sleeping once: the kill is delivered synchronously but the
    # process is only *gone* once it has been reaped, and on a loaded machine that
    # took longer than a fixed wait allowed. A deadline fails just as hard on a
    # grandchild that genuinely survives, and stops failing on a slow reaper.
    deadline = time.monotonic() + 10
    while time.monotonic() < deadline:
        try:
            os.kill(pid, 0)           # raises only once the process is gone
        except ProcessLookupError:
            return
        time.sleep(0.05)
    pytest.fail(f"grandchild {pid} outlived the timeout that killed its parent")


def test_invalid_utf8_is_replaced_rather_than_fatal(tmp_path):
    # Octal, not `\xff`: the command runs under `shell=True`, i.e. `/bin/sh`,
    # which is dash on Debian and on the CI runner. Dash's `printf` has no `\x`
    # escape and emits the four characters literally, so the hook under test
    # received valid UTF-8 and the assertion below had nothing to replace.
    # `\NNN` is POSIX and means the same byte in dash and bash alike.
    out = _run(r"printf 'ok\377\376'", tmp_path).text
    assert out.startswith("ok")
    assert "�" in out


def test_stderr_is_forwarded_not_swallowed(tmp_path, capfd):
    _run("printf 'text'; printf 'a warning' >&2", tmp_path)
    assert "a warning" in capfd.readouterr().err


def test_a_command_that_cannot_start_is_an_error_not_a_traceback(tmp_path):
    with pytest.raises(GenerateError):
        _run("this-command-does-not-exist-anywhere; exit 127", tmp_path)


def test_the_limits_are_named_by_their_configuration_keys(tmp_path):
    """Pre-freeze clean-up, T1: the keys are `work.hooks.*`; the 2.x
    `work.lifecycle.*` spellings are gone."""
    with pytest.raises(GenerateError) as over:
        _run("printf 'abcd'", tmp_path, cap=3)
    assert "(work.hooks.output-cap)" in str(over.value)
    with pytest.raises(GenerateError) as slow:
        _run("sleep 30", tmp_path, timeout=1)
    assert "(work.hooks.timeout)" in str(slow.value)
    assert "work.lifecycle" not in str(over.value) + str(slow.value)


def test_a_timed_out_hook_is_killed_where_there_are_no_process_groups(
        monkeypatch):
    """Windows has no `os.killpg`. Killing a hook that went over its timeout
    raised AttributeError there, which nothing caught, so `tcw` crashed with
    a traceback instead of reporting the timeout. Where there are no process
    groups the hook's whole process tree is ended another way."""
    monkeypatch.delattr(generate.os, "killpg", raising=False)
    proc = subprocess.Popen([sys.executable, "-c", "import time; time.sleep(60)"])
    try:
        generate._kill_group(proc)
        assert proc.wait(timeout=10) is not None
    finally:
        if proc.poll() is None:
            proc.kill()


@pytest.mark.skipif(sys.platform != "win32",
                    reason="the process-tree kill used where there are no process groups")
def test_a_grandchild_does_not_survive_the_kill_on_windows(tmp_path):
    """Killing the hook alone leaves what it started running, holding the
    pipes open. Where there are no process groups the whole tree is ended."""
    marker = tmp_path / "grandchild.pid"
    grandchild = "import time; time.sleep(60)"
    child = (f"import subprocess, sys, time; "
             f"p = subprocess.Popen([sys.executable, '-c', {grandchild!r}]); "
             f"open({str(marker)!r}, 'w').write(str(p.pid)); time.sleep(60)")
    proc = subprocess.Popen([sys.executable, "-c", child])
    try:
        deadline = time.monotonic() + 30
        while not (marker.is_file() and marker.read_text().strip()):
            assert time.monotonic() < deadline, "the grandchild never started"
            time.sleep(0.05)
        pid = marker.read_text().strip()
        generate._kill_group(proc)
        deadline = time.monotonic() + 10
        while time.monotonic() < deadline:
            listed = subprocess.run(
                ["tasklist", "/FI", f"PID eq {pid}", "/NH"], capture_output=True,
                text=True, encoding="utf-8", errors="replace",
                stdin=subprocess.DEVNULL).stdout
            if f" {pid} " not in listed:
                return
            time.sleep(0.1)
        subprocess.run(["taskkill", "/F", "/PID", pid], capture_output=True,
                       stdin=subprocess.DEVNULL)
        pytest.fail(f"grandchild {pid} outlived the kill of its parent")
    finally:
        if proc.poll() is None:
            proc.kill()


@pytest.mark.skipif(sys.platform != "win32",
                    reason="the tree kill through Git's sh on Windows (TCW-237)")
def test_a_grandchild_started_through_sh_does_not_survive_the_timeout_on_windows(tmp_path):
    """On Windows a `generate` command runs in Git's `sh` (TCW-233), which
    starts what it runs as native processes. When the command times out, the
    whole tree is ended, so nothing it started holds the pipes open
    (TCW-181's hang). Since TCW-237 round 2 the Job Object alone ends this
    one; `taskkill /T` alone ended it before, so it goes red only with both
    removed."""
    from tcw.work import hooks
    if hooks._windows_sh() is None:
        pytest.skip("no sh on PATH or beside git.exe: the command would run in cmd")
    marker = tmp_path / "grandchild.pid"
    program = (f"import os, time; open({marker.as_posix()!r}, 'w').write(str(os.getpid())); "
               "time.sleep(60)")
    command = f'"{Path(sys.executable).as_posix()}" -c "{program}" & sleep 30'
    pid = None
    try:
        with pytest.raises(GenerateError) as e:
            _run(command, tmp_path, timeout=2)
        assert "timeout" in str(e.value)
        assert marker.is_file() and marker.read_text().strip(), \
            "the grandchild never started; the test proves nothing"
        pid = marker.read_text().strip()
        deadline = time.monotonic() + 10
        while time.monotonic() < deadline:
            listed = subprocess.run(
                ["tasklist", "/FI", f"PID eq {pid}", "/NH"], capture_output=True,
                text=True, encoding="utf-8", errors="replace",
                stdin=subprocess.DEVNULL).stdout
            if f" {pid} " not in listed:
                return
            time.sleep(0.1)
        pytest.fail(f"grandchild {pid}, started through sh, outlived the timeout")
    finally:
        if pid is not None:
            subprocess.run(["taskkill", "/F", "/PID", pid], capture_output=True,
                           stdin=subprocess.DEVNULL)


@pytest.mark.skipif(sys.platform != "win32", reason="MSYS processes exist only on Windows")
def test_an_msys_program_a_script_started_does_not_survive_the_timeout_on_windows(tmp_path):
    """TCW-237 QA: Git's `sh` starts an MSYS program, here `sleep`, from a
    process that then exits, so its parent id names nothing and `taskkill /T`
    cannot reach it. It held the output pipes open, so each reader waited its
    full 5 s, and it outlived the timeout."""
    from tcw.work import hooks
    if hooks._windows_sh() is None:
        pytest.skip("no sh on PATH or beside git.exe: the command would run in cmd")
    (tmp_path / "wait.sh").write_text(
        "sleep 30 &\nsleep 1\ncat /proc/$!/winpid > sleep.pid\nwait\n", encoding="utf-8", newline="\n")
    pid = None
    try:
        started = time.monotonic()
        with pytest.raises(GenerateError) as e:
            _run("sh wait.sh", tmp_path, timeout=3)
        took = time.monotonic() - started
        assert "timeout" in str(e.value)
        pid = (tmp_path / "sleep.pid").read_text().strip()
        assert pid, "the script never wrote its sleep's pid; the test proves nothing"
        assert took < 8, f"returned {took:.1f}s after a 3s timeout"
        deadline = time.monotonic() + 5
        while time.monotonic() < deadline:
            listed = subprocess.run(
                ["tasklist", "/FI", f"PID eq {pid}", "/NH"], capture_output=True,
                text=True, encoding="utf-8", errors="replace",
                stdin=subprocess.DEVNULL).stdout
            if f" {pid} " not in listed:
                return
            time.sleep(0.1)
        pytest.fail(f"the script's sleep ({pid}) outlived the timeout")
    finally:
        if pid:
            subprocess.run(["taskkill", "/F", "/PID", pid], capture_output=True,
                           stdin=subprocess.DEVNULL)
