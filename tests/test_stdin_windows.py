"""The Windows standard-input reader (TCW-204).

On Windows `select` accepts only network sockets, so the reader polls a pipe
with `PeekNamedPipe` and reads a redirected file straight to its end. Windows
cannot be run in this suite, so most of these tests simulate it on real macOS
and Linux pipes and files (`tests/stdin_windows_sim.py` says how); they are
marked `simulated`. The tests marked `on_windows` use the real `PeekNamedPipe`
and `msvcrt`, and run only on Windows.

The Windows path is therefore confirmed by simulation only until the
`on_windows` tests are run on a Windows machine.
"""

import os
import subprocess
import sys
import threading
import time
from pathlib import Path

import pytest

import tcw.stdin
from tcw.stdin import StdinTruncated, StdinUnreadable, read_piped_stdin
from tests import stdin_windows_sim as sim
from tests.test_stdin import FAST, _Stdin

simulated = pytest.mark.skipif(sys.platform == "win32",
                               reason="simulates Windows with fcntl")
on_windows = pytest.mark.skipif(sys.platform != "win32",
                                reason="needs the real PeekNamedPipe")


@pytest.fixture
def at(monkeypatch):
    """Point `sys.stdin` at a descriptor for the duration of one test."""
    def _use(fd, tty=False):
        monkeypatch.setattr("sys.stdin", _Stdin(fd, tty))
    return _use


@pytest.fixture
def windows(monkeypatch):
    sim.simulate(monkeypatch)
    sim.binary_calls.clear()
    yield
    sim.binary_calls.clear()


def counting(monkeypatch, answers):
    """Replace `_peek` with a stand-in that records each call.

    `answers` is a callable of the descriptor, or a list whose items are
    returned in turn (an item may itself be a callable of the descriptor)."""
    calls = []

    def peek(fd):
        calls.append(fd)
        if callable(answers):
            return answers(fd)
        answer = answers[min(len(calls), len(answers)) - 1]
        return answer(fd) if callable(answer) else answer

    monkeypatch.setattr(tcw.stdin, "_peek", peek)
    return calls


def _raiser(error):
    def raise_(*args, **kwargs):
        raise error
    return raise_


# -- the three endings, simulated -------------------------------------------

@simulated
def test_eof_returns_the_text(windows, at, monkeypatch, capsys):
    r, w = os.pipe()
    os.write(w, b"piped body\n")
    os.close(w)
    events = []

    def record_binary(fd):
        events.append(("binary", fd))
        sim.binary_calls.append(fd)

    def peek(fd):
        events.append(("peek", fd))
        return sim.fake_peek(fd)

    monkeypatch.setattr(tcw.stdin, "_set_binary", record_binary)
    monkeypatch.setattr(tcw.stdin, "_peek", peek)
    at(r)
    assert read_piped_stdin(FAST) == "piped body\n"
    assert capsys.readouterr().err == ""
    assert sim.binary_calls == [r]
    assert events[0] == ("binary", r)          # binary mode before the first peek
    assert ("peek", r) in events
    os.close(r)


@simulated
def test_nothing_arrives_proceeds_with_a_warning(windows, at, capsys):
    r, w = os.pipe()
    at(r)
    start = time.monotonic()
    assert read_piped_stdin(FAST) == ""
    elapsed = time.monotonic() - start
    assert FAST <= elapsed < FAST + 2
    assert capsys.readouterr().err.startswith("warning: no piped input")
    os.close(r)
    os.close(w)


@simulated
def test_a_stalled_stream_is_refused(windows, at):
    r, w = os.pipe()
    os.write(w, b"first")
    at(r)
    with pytest.raises(StdinTruncated) as excinfo:
        read_piped_stdin(FAST)
    message = str(excinfo.value)
    assert "5 byte" in message
    assert "TCW_STDIN_TIMEOUT" in message
    os.close(r)
    os.close(w)


# -- streaming, simulated ----------------------------------------------------

@simulated
def test_a_slow_producer_within_the_gap_is_not_dropped(windows, at):
    r, w = os.pipe()

    def produce():
        time.sleep(FAST / 2)
        os.write(w, b"slow body\n")
        os.close(w)

    threading.Thread(target=produce, daemon=True).start()
    at(r)
    assert read_piped_stdin(FAST) == "slow body\n"
    os.close(r)


@simulated
def test_total_duration_may_exceed_the_bound_if_the_gaps_do_not(windows, at):
    r, w = os.pipe()

    def produce():
        for i in range(3):
            time.sleep(FAST * 0.6)
            os.write(w, f"chunk{i} ".encode())
        os.close(w)

    threading.Thread(target=produce, daemon=True).start()
    at(r)
    start = time.monotonic()
    assert read_piped_stdin(FAST) == "chunk0 chunk1 chunk2 "
    assert time.monotonic() - start > FAST
    os.close(r)


@simulated
def test_a_multibyte_character_split_across_writes_survives(windows, at):
    r, w = os.pipe()
    payload = "héllo wörld ✓\n".encode("utf-8")

    def produce():
        os.write(w, payload[:5])
        time.sleep(FAST / 6)
        os.write(w, payload[5:])
        os.close(w)

    threading.Thread(target=produce, daemon=True).start()
    at(r)
    assert read_piped_stdin(FAST) == "héllo wörld ✓\n"
    os.close(r)


# -- the bound of zero, files and devices, simulated ------------------------

@simulated
def test_a_zero_bound_peeks_exactly_once(windows, at, monkeypatch, capsys):
    monkeypatch.setenv("TCW_STDIN_TIMEOUT", "0")
    calls = counting(monkeypatch, sim.fake_peek)
    r, w = os.pipe()
    at(r)
    start = time.monotonic()
    assert read_piped_stdin() == ""
    assert time.monotonic() - start < 0.2
    assert capsys.readouterr().err == ""
    assert calls == [r]
    os.close(r)
    os.close(w)


@simulated
def test_a_regular_file_is_read_without_peeking(windows, at, monkeypatch, tmp_path):
    monkeypatch.setattr(tcw.stdin, "_peek",
                        _raiser(AssertionError("a file was peeked")))
    p = tmp_path / "intake.txt"
    p.write_text("from a file\n", encoding="utf-8")
    fd = os.open(p, os.O_RDONLY)
    at(fd)
    assert read_piped_stdin(FAST) == "from a file\n"
    assert sim.binary_calls == [fd]
    os.close(fd)


@simulated
def test_a_file_read_that_fails_after_bytes_is_refused_as_truncated(
        windows, at, monkeypatch, tmp_path):
    """A redirected file whose read fails part-way: bytes had arrived, so the
    refusal is the truncated one, naming the byte count (TCW-204 review 1)."""
    p = tmp_path / "intake.txt"
    p.write_text("x" * 10, encoding="utf-8")
    fd = os.open(p, os.O_RDONLY)
    at(fd)
    reads = iter([b"first", OSError(5, "Access is denied")])

    def flaky_read(_fd, _n):
        item = next(reads)
        if isinstance(item, BaseException):
            raise item
        return item

    monkeypatch.setattr("tcw.stdin.os.read", flaky_read)
    with pytest.raises(StdinTruncated) as caught:
        read_piped_stdin(FAST)
    assert "5 byte(s)" in str(caught.value)
    assert "Access is denied" in str(caught.value)
    os.close(fd)


@simulated
def test_a_character_device_is_not_read(windows, at, monkeypatch, capsys):
    """`NUL` on Windows; `/dev/null` stands in for it here."""
    monkeypatch.setattr("tcw.stdin.os.read",
                        _raiser(AssertionError("a device was read")))
    fd = os.open(os.devnull, os.O_RDONLY)
    at(fd)
    start = time.monotonic()
    assert read_piped_stdin(FAST) == ""
    assert time.monotonic() - start < FAST
    assert capsys.readouterr().err == ""
    os.close(fd)


# -- the PeekNamedPipe wrapper ----------------------------------------------

def _windows_call(ok, waiting=0):
    """A stand-in for `kernel32.PeekNamedPipe`: (handle, buffer, size, read,
    available, left), setting `available` through its `byref` target."""
    def call(handle, buffer, size, read, available, left):
        if ok:
            available._obj.value = waiting
            return 1
        return 0
    return call


def test_peek_handle_returns_the_bytes_waiting():
    assert tcw.stdin._peek_handle(7, _windows_call(True, 42), lambda: 0) == 42


def test_peek_handle_reads_broken_pipe_as_the_end():
    assert tcw.stdin._peek_handle(7, _windows_call(False), lambda: 109) is None


def test_peek_handle_reads_a_listening_pipe_as_nothing_waiting():
    assert tcw.stdin._peek_handle(7, _windows_call(False), lambda: 536) == 0


@pytest.mark.parametrize("code", [233, 5])
def test_peek_handle_raises_on_any_other_failure(code):
    """233 (no process on the other end) included: it does not say the text was
    delivered in full, so treating it as the end could store a fragment."""
    with pytest.raises(OSError) as excinfo:
        tcw.stdin._peek_handle(7, _windows_call(False), lambda: code)
    assert "PeekNamedPipe" in str(excinfo.value)
    assert str(code) in str(excinfo.value)


@simulated
def test_a_listening_pipe_keeps_waiting(windows, at, monkeypatch):
    r, w = os.pipe()

    def write_late():
        os.write(w, b"late\n")
        os.close(w)

    def third_zero(fd):
        threading.Thread(target=write_late, daemon=True).start()
        time.sleep(0.05)
        return 0

    # Three "nothing waiting" answers, as 536 is mapped; the writer connects
    # and closes after the third; then the real pipe answers.
    calls = counting(monkeypatch, [0, 0, third_zero, sim.fake_peek])
    at(r)
    # A generous bound: this checks that "nothing waiting yet" keeps polling,
    # not how fast. With FAST (0.3 s) the test failed on a loaded machine,
    # where each 20 ms sleep overshot enough to spend the whole gap in three
    # peeks (TCW-204 review 1).
    assert read_piped_stdin(5.0) == "late\n"
    assert len(calls) >= 4
    os.close(r)


# -- standard input that cannot be read, simulated --------------------------

@simulated
@pytest.mark.parametrize("zero_bound", [False, True])
def test_a_failed_peek_is_refused(windows, at, monkeypatch, capsys, zero_bound):
    monkeypatch.setattr(tcw.stdin, "_peek",
                        _raiser(OSError("PeekNamedPipe failed (Windows error 6)")))
    if zero_bound:
        monkeypatch.setenv("TCW_STDIN_TIMEOUT", "0")
    r, w = os.pipe()
    at(r)
    with pytest.raises(StdinUnreadable) as excinfo:
        read_piped_stdin(None if zero_bound else FAST)
    message = str(excinfo.value)
    assert "could not read standard input" in message
    assert "Windows error 6" in message
    assert "< /dev/null" in message
    assert capsys.readouterr().err == ""
    os.close(r)
    os.close(w)


@simulated
def test_a_failed_setmode_is_refused(windows, at, monkeypatch, capsys):
    monkeypatch.setattr(tcw.stdin, "_set_binary",
                        _raiser(OSError(9, "bad descriptor")))
    r, w = os.pipe()
    at(r)
    with pytest.raises(StdinUnreadable) as excinfo:
        read_piped_stdin(FAST)
    assert "bad descriptor" in str(excinfo.value)
    assert "< /dev/null" in str(excinfo.value)
    assert capsys.readouterr().err == ""
    os.close(r)
    os.close(w)


@simulated
def test_a_failed_fstat_is_refused(windows, at, monkeypatch, capsys):
    # Only the reader's `os` fails `fstat`: replacing `os.fstat` itself would
    # also break pytest's own output capture, which calls it.
    class _Os:
        fstat = staticmethod(_raiser(OSError(9, "bad descriptor")))

        def __getattr__(self, name):
            return getattr(os, name)

    monkeypatch.setattr(tcw.stdin, "os", _Os())
    r, w = os.pipe()
    at(r)
    with pytest.raises(StdinUnreadable) as excinfo:
        read_piped_stdin(FAST)
    assert "bad descriptor" in str(excinfo.value)
    assert "< /dev/null" in str(excinfo.value)
    assert capsys.readouterr().err == ""
    os.close(r)
    os.close(w)


@simulated
def test_a_peek_that_fails_after_bytes_is_refused(windows, at, monkeypatch):
    r, w = os.pipe()
    os.write(w, b"first")
    counting(monkeypatch, [sim.fake_peek,
                           _raiser(OSError("PeekNamedPipe failed (Windows error 6)"))])
    at(r)
    with pytest.raises(StdinTruncated) as excinfo:
        read_piped_stdin(FAST)
    message = str(excinfo.value)
    assert "could not be read after" in message
    assert "5 byte" in message
    os.close(r)
    os.close(w)


# -- the Windows path is never taken elsewhere ------------------------------

def test_the_windows_path_is_never_taken_elsewhere(at, monkeypatch):
    """Not simulated: `_WINDOWS` keeps its real value, false off Windows."""
    if sys.platform == "win32":
        pytest.skip("on Windows the Windows path is the right one")
    monkeypatch.setattr(tcw.stdin, "_peek", _raiser(AssertionError("peeked")))
    monkeypatch.setattr(tcw.stdin, "_set_binary",
                        _raiser(AssertionError("set binary mode")))
    r, w = os.pipe()
    os.write(w, b"piped body\n")
    os.close(w)
    at(r)
    assert read_piped_stdin(FAST) == "piped body\n"
    os.close(r)


# -- end to end, simulated ---------------------------------------------------
# These run a real subprocess, so standard input is a descriptor the command
# inherits, as from a shell: `echo … | tcw …` and `tcw … < file`.

_SIM = str(Path(__file__).with_name("stdin_windows_sim.py"))
_MAIN = ("import sys, tcw.cli; tcw.cli._write_utf8(); "
         "sys.exit(tcw.cli.main(sys.argv[1:]))")


def _sim(root, argv, env_extra=None, **kw):
    env = dict(os.environ)
    env["TCW_STDIN_TIMEOUT"] = "2"
    env.update(env_extra or {})
    return subprocess.run([sys.executable, _SIM, *argv], cwd=root,
                          capture_output=True, text=True, encoding="utf-8", timeout=30, env=env, **kw)


def _tcw(root, argv):
    return subprocess.run([sys.executable, "-c", _MAIN, *argv], cwd=root,
                          capture_output=True, text=True, encoding="utf-8", timeout=30,
                          stdin=subprocess.DEVNULL)


@pytest.fixture
def project(tmp_path):
    subprocess.run(["git", "init", "-q", str(tmp_path)], check=True)
    for k, v in (("user.email", "t@t.t"), ("user.name", "t")):
        subprocess.run(["git", "-C", str(tmp_path), "config", k, v], check=True)
    made = _tcw(tmp_path, ["project", "new", "--id", "stdin-windows"])
    assert made.returncode == 0, made.stderr
    new = _tcw(tmp_path, ["work", "new", "Example item"])
    assert new.returncode == 0, new.stderr
    item = new.stdout.strip().splitlines()[-1]
    return tmp_path, item


def _comments(root, item):
    path = _tcw(root, ["work", "path", item])
    assert path.returncode == 0, path.stderr
    folder = Path(root, path.stdout.strip()) / "comments"
    return sorted(folder.iterdir()) if folder.is_dir() else []


@simulated
def test_a_piped_comment_is_stored(project):
    root, item = project
    result = _sim(root, ["work", "comment", item], input="A comment\n")
    assert result.returncode == 0, result.stderr
    files = _comments(root, item)
    assert len(files) == 1
    assert "A comment" in files[0].read_text(encoding="utf-8")


@simulated
def test_a_redirected_comment_is_stored(project):
    root, item = project
    c = root / "c.md"
    c.write_text("A comment\n", encoding="utf-8")
    with open(c, "rb") as handle:
        result = _sim(root, ["work", "comment", item], stdin=handle)
    assert result.returncode == 0, result.stderr
    files = _comments(root, item)
    assert len(files) == 1
    assert "A comment" in files[0].read_text(encoding="utf-8")


@simulated
def test_a_piped_request_is_stored(project):
    root, _ = project
    result = _sim(root, ["work", "new", "Piped item"], input="the request\n")
    assert result.returncode == 0, result.stderr
    item = result.stdout.strip().splitlines()[-1]
    path = _tcw(root, ["work", "path", item])
    request = Path(root, path.stdout.strip()) / "request" / "request.md"
    assert "the request" in request.read_text(encoding="utf-8")


@simulated
def test_an_unreadable_stdin_creates_nothing(project):
    root, _ = project
    result = _sim(root, ["work", "new", "Unreadable item"], input="lost\n",
                  env_extra={"TCW_SIM_PEEK_FAILS": "1"})
    assert result.returncode == 1, (result.stdout, result.stderr)
    assert "could not read standard input" in result.stderr
    listing = _tcw(root, ["work", "list"])
    assert listing.returncode == 0, listing.stderr
    assert "Unreadable item" not in listing.stdout
    assert "unreadable-item" not in listing.stdout


# -- on real Windows ---------------------------------------------------------
# These use the real `PeekNamedPipe` and `msvcrt`. They cannot be run in this
# suite's usual environments; run them on Windows with
# `pytest tests/test_stdin_windows.py -k real`.

@on_windows
def test_real_pipe_eof(at):
    r, w = os.pipe()
    os.write(w, b"piped body\n")
    os.close(w)
    at(r)
    assert read_piped_stdin(FAST) == "piped body\n"
    os.close(r)


@on_windows
def test_real_pipe_held_open(at, capsys):
    r, w = os.pipe()
    at(r)
    start = time.monotonic()
    assert read_piped_stdin(FAST) == ""
    assert time.monotonic() - start >= FAST
    assert capsys.readouterr().err.startswith("warning: no piped input")
    os.close(r)
    os.close(w)


@on_windows
def test_real_redirected_file(at, tmp_path):
    p = tmp_path / "intake.txt"
    p.write_bytes(b"from a file\n")
    fd = os.open(p, os.O_RDONLY | getattr(os, "O_BINARY", 0))
    at(fd)
    assert read_piped_stdin(FAST) == "from a file\n"
    os.close(fd)
