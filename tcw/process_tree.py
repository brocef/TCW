"""Ending a command together with everything it started (TCW-237, TCW-243).

On macOS and Linux, a command run in its own session is ended with its
process group (`os.killpg`). Windows has no process groups. There a command
is put in a Job Object as soon as it starts: every process it then starts
joins the same job, whatever its parent id says, so ending the job ends them
all. `taskkill /T` follows parent ids, so it cannot reach a program that Git
for Windows' `sh` (MSYS) starts: the process that started it has already
exited, and its parent id names nothing.

A process the command starts before `contain` returns is not in the job.
`prepare`, called before the command starts, keeps that window to a fraction
of a millisecond; Git's `sh` takes far longer to start anything. `end` runs
`taskkill /T` before it ends the job, while the command still runs, so a
process that escaped the job is reached through its parent.
"""

from __future__ import annotations

import os
import subprocess
import sys
from functools import lru_cache

_JOB = "_tcw_job"
_PROCESS_TERMINATE = 0x0001
_PROCESS_SET_QUOTA = 0x0100


@lru_cache(maxsize=1)
def _kernel32():
    import ctypes
    from ctypes import wintypes

    kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
    kernel32.CreateJobObjectW.restype = wintypes.HANDLE
    kernel32.CreateJobObjectW.argtypes = (wintypes.LPVOID, wintypes.LPCWSTR)
    kernel32.OpenProcess.restype = wintypes.HANDLE
    kernel32.OpenProcess.argtypes = (wintypes.DWORD, wintypes.BOOL, wintypes.DWORD)
    kernel32.AssignProcessToJobObject.restype = wintypes.BOOL
    kernel32.AssignProcessToJobObject.argtypes = (wintypes.HANDLE, wintypes.HANDLE)
    kernel32.TerminateJobObject.restype = wintypes.BOOL
    kernel32.TerminateJobObject.argtypes = (wintypes.HANDLE, wintypes.UINT)
    kernel32.CloseHandle.restype = wintypes.BOOL
    kernel32.CloseHandle.argtypes = (wintypes.HANDLE,)
    return kernel32


def prepare() -> None:
    """On Windows, load what `contain` needs before the command starts, so
    that `contain` itself is quick: the first load takes milliseconds, time
    in which a command could start a child outside the job."""
    if sys.platform == "win32":
        try:
            _kernel32()
        except (OSError, AttributeError):
            pass


def contain(proc: subprocess.Popen) -> None:
    """On Windows, put `proc` in a new Job Object, kept on `proc` for `end`
    and `release`. Elsewhere, or when Windows refuses, nothing is done, and
    `end` falls back to `taskkill /T`."""
    if sys.platform != "win32":
        return
    try:
        kernel32 = _kernel32()
        job = kernel32.CreateJobObjectW(None, None)
        if not job:
            return
        process = kernel32.OpenProcess(_PROCESS_TERMINATE | _PROCESS_SET_QUOTA, False, proc.pid)
        if not process:
            kernel32.CloseHandle(job)
            return
        try:
            assigned = kernel32.AssignProcessToJobObject(job, process)
        finally:
            kernel32.CloseHandle(process)
        if not assigned:
            kernel32.CloseHandle(job)
            return
        setattr(proc, _JOB, job)
    except (OSError, AttributeError):
        return


def end(proc: subprocess.Popen) -> None:
    """Windows only: end `proc` and everything it started. `taskkill /T`
    first, which follows parent ids and so reaches a process that escaped
    the job only while `proc` still runs; then the job, which holds what
    `taskkill /T` cannot reach, such as a program Git's `sh` started; then
    `proc` itself."""
    # By full path: Windows searches the working folder first.
    taskkill = os.path.join(os.environ.get("SystemRoot", r"C:\Windows"),
                            "System32", "taskkill.exe")
    subprocess.run([taskkill, "/F", "/T", "/PID", str(proc.pid)],
                   stdin=subprocess.DEVNULL,
                   stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                   check=False)
    job = getattr(proc, _JOB, None)
    if job:
        try:
            _kernel32().TerminateJobObject(job, 1)
        except OSError:
            pass
    try:
        proc.kill()
    except (ProcessLookupError, OSError):
        pass


def release(proc: subprocess.Popen) -> None:
    """Close `proc`'s job, if it has one. What is still running in it goes
    on running: a job is ended only by `end`."""
    job = getattr(proc, _JOB, None)
    if job:
        setattr(proc, _JOB, None)
        try:
            _kernel32().CloseHandle(job)
        except OSError:
            pass


def run(args, *, timeout: float, stdin, **popen_args) -> subprocess.CompletedProcess:
    """`subprocess.run(args, capture_output=True, timeout=timeout, ...)`,
    except that on Windows a timeout or an interrupt ends everything the
    command started, not only the command. There `subprocess.run` kills the
    command alone and then waits for its output pipes to close, which they do
    only when whatever it started ends by itself. `stdin` is required, so
    each caller says what the command reads (`tests/test_subprocess_stdin.py`)."""
    if sys.platform != "win32":
        return subprocess.run(args, capture_output=True, timeout=timeout, stdin=stdin,
                              **popen_args)
    prepare()
    proc = subprocess.Popen(args, stdin=stdin, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                            **popen_args)
    contain(proc)
    try:
        try:
            out, err = proc.communicate(timeout=timeout)
        except subprocess.TimeoutExpired:
            end(proc)
            try:
                proc.communicate(timeout=5)
            except subprocess.TimeoutExpired:
                pass                # something outside the job holds the pipes
            raise
        except BaseException:
            end(proc)
            raise
        return subprocess.CompletedProcess(args, proc.returncode, out, err)
    finally:
        release(proc)
