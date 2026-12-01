"""`run_generate` and SIGTERM, in-process (TCW-181).

While a `generate` hook runs, `run_generate` catches SIGTERM in the main
thread, kills the hook's process group, puts the previous handler back and
sends SIGTERM to its own process again, so the previous handler decides:
the default ends the process, as it always did; a caller's own handler runs.

These tests send SIGTERM to the pytest process itself. Each installs its own
handler first (and `restore_sigterm` puts the original back), so a missing
fix fails the test instead of ending the run. They wait on files the hook
writes, never on a fixed time.
"""

from __future__ import annotations

import os
import signal
import subprocess
import sys
import threading
import time
from pathlib import Path

import pytest

import tcw.work.generate as generate
from tcw.work.generate import GenerateError, run_generate
from tests.test_interrupt import _assert_gone, _kill_leftover, _ready_hook

pytestmark = pytest.mark.skipif(sys.platform == "win32",
                                reason="process groups and SIGTERM are POSIX")

WAIT = 60          # seconds: generous, for a loaded machine


def _call(command: str, tmp_path: Path, timeout: int = 60):
    return run_generate(command, tmp_path, dict(os.environ), "",
                        timeout=timeout, output_cap=65536)


def _send_when_ready(ready: Path, then=None) -> threading.Thread:
    """Once `ready` exists, send SIGTERM to this process; then call `then`."""
    def wait_and_send() -> None:
        deadline = time.monotonic() + WAIT
        while not ready.exists():
            if time.monotonic() > deadline:
                return
            time.sleep(0.05)
        os.kill(os.getpid(), signal.SIGTERM)
        if then is not None:
            then()

    sender = threading.Thread(target=wait_and_send, daemon=True)
    sender.start()
    return sender


@pytest.fixture
def restore_sigterm():
    original = signal.getsignal(signal.SIGTERM)
    yield
    signal.signal(signal.SIGTERM, original)


def test_sigterm_chains_to_the_callers_handler_after_killing_the_hook(
        tmp_path, restore_sigterm):
    class Stop(Exception):
        pass

    calls = []

    def handler(signum, frame):
        calls.append(signum)
        raise Stop

    signal.signal(signal.SIGTERM, handler)
    hook, ready = _ready_hook(tmp_path)
    try:
        _send_when_ready(ready)
        with pytest.raises(Stop):
            _call(hook, tmp_path)
        assert calls == [signal.SIGTERM]
        _assert_gone(int(ready.read_text()))
        assert signal.getsignal(signal.SIGTERM) is handler
    finally:
        _kill_leftover(ready)


def test_a_callers_handler_that_returns_gets_a_generate_error(
        tmp_path, restore_sigterm):
    calls = []

    def handler(signum, frame):
        calls.append(signum)

    signal.signal(signal.SIGTERM, handler)
    hook, ready = _ready_hook(tmp_path)
    try:
        _send_when_ready(ready)
        with pytest.raises(GenerateError, match="SIGTERM") as raised:
            _call(hook, tmp_path, timeout=5)
        assert "timeout" not in str(raised.value)
        assert calls == [signal.SIGTERM]
        _assert_gone(int(ready.read_text()))
        assert signal.getsignal(signal.SIGTERM) is handler
    finally:
        _kill_leftover(ready)


def test_an_ignored_sigterm_stays_ignored(tmp_path, restore_sigterm):
    signal.signal(signal.SIGTERM, signal.SIG_IGN)
    ready, aside, go = tmp_path / "ready", tmp_path / "ready.tmp", tmp_path / "go"
    hook = (f"printf %s $$ > {aside}; mv {aside} {ready}; "
            f"while [ ! -e {go} ]; do sleep 0.05; done; printf done")
    try:
        _send_when_ready(ready, then=go.touch)
        assert _call(hook, tmp_path).text == "done"
        assert signal.getsignal(signal.SIGTERM) is signal.SIG_IGN
    finally:
        _kill_leftover(ready)


def test_from_another_thread_it_runs_as_before(tmp_path):
    outcome: dict = {}

    def call() -> None:
        try:
            outcome["result"] = _call("printf hi", tmp_path)
        except BaseException as e:          # reported below, not lost
            outcome["error"] = e

    worker = threading.Thread(target=call)
    worker.start()
    worker.join(WAIT)
    assert "error" not in outcome, outcome.get("error")
    assert outcome["result"].text == "hi"


# -- a SIGTERM while the hook is being started ---------------------------------------------


@pytest.mark.parametrize("when", ["before", "after"])
def test_sigterm_while_the_hook_starts_is_not_lost(
        tmp_path, monkeypatch, restore_sigterm, when):
    """`before`: the signal arrives before the hook exists. `after`: it
    arrives after the hook exists but before `Popen` has returned it, where
    an exception would lose the only handle on a running hook."""
    calls = []

    def handler(signum, frame):
        calls.append(signum)

    signal.signal(signal.SIGTERM, handler)
    real_popen = subprocess.Popen
    started = []

    def popen(*args, **kwargs):
        if when == "before":
            os.kill(os.getpid(), signal.SIGTERM)
        proc = real_popen(*args, **kwargs)
        started.append(proc)
        if when == "after":
            os.kill(os.getpid(), signal.SIGTERM)
        return proc

    monkeypatch.setattr(generate.subprocess, "Popen", popen)
    try:
        with pytest.raises(GenerateError, match="SIGTERM"):
            _call("exec sleep 60", tmp_path, timeout=5)
        assert calls == [signal.SIGTERM]
        _assert_gone(started[0].pid)
        assert signal.getsignal(signal.SIGTERM) is handler
    finally:
        for proc in started:
            if proc.poll() is None:
                proc.kill()
                proc.wait()


def test_sigterm_then_a_failed_start(tmp_path, monkeypatch, restore_sigterm):
    calls = []

    def handler(signum, frame):
        calls.append(signum)

    signal.signal(signal.SIGTERM, handler)

    def popen(*args, **kwargs):
        os.kill(os.getpid(), signal.SIGTERM)
        raise OSError("no such shell")

    monkeypatch.setattr(generate.subprocess, "Popen", popen)
    with pytest.raises(GenerateError, match="could not be started"):
        _call("printf hi", tmp_path)
    assert calls == [signal.SIGTERM]
    assert signal.getsignal(signal.SIGTERM) is handler


def _fail_to_start(*args, **kwargs):
    raise OSError("no shell")


@pytest.mark.parametrize("command, popen", [
    ("printf hi", None),                 # a hook that succeeds
    ("exit 1", None),                    # a hook that fails
    ("printf hi", _fail_to_start),       # a hook that cannot start
])
def test_sigterm_as_the_handler_is_put_back_is_handed_on(
        tmp_path, monkeypatch, restore_sigterm, command, popen):
    """A SIGTERM that arrives as `run_generate` puts the previous handler
    back is still handed to that handler, which stays installed afterwards
    (found at TCW-181's review: it used to be absorbed, leaving
    `run_generate`'s own handler in place for good)."""
    calls = []

    def handler(signum, frame):
        calls.append(signum)

    signal.signal(signal.SIGTERM, handler)
    if popen is not None:
        monkeypatch.setattr(generate.subprocess, "Popen", popen)
    real_restore = generate._SigtermCatch.restore

    def restore_after_a_sigterm(self):
        if self.installed and not getattr(self, "sent", False):
            self.sent = True
            os.kill(os.getpid(), signal.SIGTERM)   # runs before the restore
        real_restore(self)

    monkeypatch.setattr(generate._SigtermCatch, "restore", restore_after_a_sigterm)
    said = "could not be started" if popen is not None else "SIGTERM"
    with pytest.raises(GenerateError, match=said):
        _call(command, tmp_path)
    assert calls == [signal.SIGTERM]
    assert signal.getsignal(signal.SIGTERM) is handler
