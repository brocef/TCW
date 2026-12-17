"""`tcw.process_tree`: a command and everything it started end together
(TCW-237, TCW-243)."""

from __future__ import annotations

import subprocess
import sys
import time

import pytest

from tcw import process_tree

windows = pytest.mark.skipif(sys.platform != "win32", reason="Job Objects exist only on Windows")


def _running(pid: str) -> bool:
    listed = subprocess.run(["tasklist", "/FI", f"PID eq {pid}", "/NH"], capture_output=True,
                            text=True, encoding="utf-8", errors="replace",
                            stdin=subprocess.DEVNULL).stdout
    return f" {pid} " in listed


@windows
def test_end_reaches_a_child_started_before_the_job(tmp_path):
    """A child the command starts before `contain` returns is outside the job.
    `taskkill /T` reaches it through its parent, but only while the parent
    still runs, so it must come before the job is ended (review round 1 of
    TCW-243, F1: ending the job first left such a child running)."""
    marker = tmp_path / "child.pid"
    program = ("import subprocess, sys, time; "
               "child = subprocess.Popen([sys.executable, '-c', 'import time; time.sleep(60)']); "
               f"open({str(marker)!r}, 'w').write(str(child.pid)); time.sleep(60)")
    proc = subprocess.Popen([sys.executable, "-c", program], stdin=subprocess.DEVNULL)
    pid = None
    try:
        deadline = time.monotonic() + 20
        while not (marker.is_file() and marker.read_text().strip()):
            assert time.monotonic() < deadline, "the child never started; the test proves nothing"
            time.sleep(0.05)
        pid = marker.read_text().strip()
        process_tree.contain(proc)        # the child already runs, outside the job
        assert getattr(proc, process_tree._JOB, None), "the command was not put in a job"
        process_tree.end(proc)
        proc.wait(timeout=10)
        deadline = time.monotonic() + 5
        while _running(pid) and time.monotonic() < deadline:
            time.sleep(0.1)
        assert not _running(pid), f"the child ({pid}) started before the job outlived end()"
    finally:
        process_tree.release(proc)
        if proc.poll() is None:
            proc.kill()
        if pid:
            subprocess.run(["taskkill", "/F", "/PID", pid], capture_output=True,
                           stdin=subprocess.DEVNULL)
