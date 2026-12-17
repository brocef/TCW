"""Running a `generate` hook, with the resource contract actually enforced.

**Why this is not `subprocess.run`.** `run(capture_output=True)` buffers all of a
child's output before returning, so an output cap checked afterwards is a cap on
the *result* and not on memory: a script printing forever exhausts the machine
before any check fires. Bounding it means reading incrementally and killing the
child the moment it goes over, which is `Popen` plus two reader threads.

The other things that go wrong here, each addressed below: draining only
stdout deadlocks as soon as the child fills the stderr pipe; a `shell=True`
pipeline leaves grandchildren behind unless the whole process *group* is killed;
a script that exits without reading stdin makes the parent's write raise
`BrokenPipeError`, which is the script's business and not a crash; and the
script runs in its own session, so a Ctrl-C or a SIGTERM that stops `tcw` never
reaches it unless `tcw` kills it on the way out (TCW-139, TCW-181).

Trust model unchanged (`hooks.py:11-14`): `tcw-config.yaml` is the user's own
file and runs as they do. None of this is a sandbox — it is a bound on
accidents.
"""

from __future__ import annotations

import os
import signal
import subprocess
import sys
import threading
import time
from dataclasses import dataclass
from pathlib import Path

from tcw import process_tree


class GenerateError(Exception):
    """A `generate` hook did not produce usable text. The message says why."""


@dataclass(frozen=True)
class GenerateResult:
    text: str
    stderr: str


def _drain(stream, limit: int, out: list[bytes], overflow: threading.Event,
           stop_at_limit: bool) -> None:
    """Read `stream`, retaining at most `limit` bytes and flagging the overflow.

    Runs in its own thread per stream so neither pipe can fill while the other is
    being read — the deadlock a stdout-only reader hits against a chatty script.

    `stop_at_limit` is the difference between the two streams, and it matters:

    - **stdout** stops. Exceeding the cap is a hard failure, the caller kills the
      process group immediately, and reading further would be reading output
      nobody will use.
    - **stderr** keeps reading to EOF and throws the excess away. Closing the
      pipe on a script that is still writing diagnostics sends it `SIGPIPE`, so
      a merely chatty generator would die with exit -13 and its perfectly good
      stdout would be discarded for it.
    """
    total = 0
    try:
        while True:
            chunk = stream.read(8192)
            if not chunk:
                return
            total += len(chunk)
            if total > limit:
                if not overflow.is_set():
                    out.append(chunk[:max(0, limit - (total - len(chunk)))])
                    overflow.set()
                if stop_at_limit:
                    return
                continue                # keep draining; drop the excess
            out.append(chunk)
    except (OSError, ValueError):
        return                      # pipe closed under us by the kill below
    finally:
        try:
            stream.close()
        except Exception:
            pass


def _kill_group(proc: subprocess.Popen) -> None:
    """Kill the child *and* anything it started.

    `shell=True` means the child is a shell; its pipeline members are separate
    processes that survive killing the shell alone, keeping the pipes open and
    hanging the reader threads.

    Windows has no process groups (`os.killpg` does not exist there, and
    `start_new_session` is ignored), so there the child's Job Object is
    ended, with `taskkill /T` for anything outside it (`tcw.process_tree`,
    TCW-237).
    """
    killpg = getattr(os, "killpg", None)
    if killpg is None:
        if sys.platform == "win32":
            process_tree.end(proc)
            return
        try:
            proc.kill()
        except (ProcessLookupError, OSError):
            pass
        return
    try:
        killpg(proc.pid, signal.SIGKILL)
    except (ProcessLookupError, PermissionError, OSError):
        try:
            proc.kill()
        except ProcessLookupError:
            pass


class _Terminated(BaseException):
    """SIGTERM while a hook runs (TCW-181). A `BaseException`, like
    `KeyboardInterrupt`, so no `except Exception` on the way out of the wait
    swallows it."""


class _SigtermCatch:
    """A SIGTERM handler that lives only while one hook runs.

    Installed before `Popen`, it only *records* a SIGTERM until `arm()`:
    Python runs a handler between two steps of Python code, and `Popen` has
    Python code left to run after the child exists, so raising there would
    lose the only handle on a running hook. (A Python handler is reset to the
    default in the child when it starts the shell, unlike a blocked signal,
    which the hook would inherit.) After `arm()` it raises `_Terminated`,
    once; a second SIGTERM while the group is being killed is absorbed, since
    the process is about to end by SIGTERM anyway.

    It installs nothing outside the main thread (Python allows handlers only
    there), when SIGTERM is ignored (the caller chose that; the hook runs to
    its end), or when the current handler was set by C code (`None`: Python
    could not put it back).
    """

    def __init__(self) -> None:
        self.previous = None
        self.installed = False
        self.armed = False
        self.received = False
        self.raised = False

    def install(self) -> None:
        if threading.current_thread() is not threading.main_thread():
            return
        previous = signal.getsignal(signal.SIGTERM)
        if previous is None or previous == signal.SIG_IGN:
            return
        self.previous = previous
        # Marked first, so a `restore` reached from anywhere after the swap
        # puts the previous handler back.
        self.installed = True
        signal.signal(signal.SIGTERM, self._handle)

    def _handle(self, signum, frame) -> None:
        self.received = True
        if self.armed and not self.raised:
            self.raised = True
            raise _Terminated

    def arm(self) -> None:
        """The hook exists and its `Popen` is in hand: from now on raise."""
        self.armed = True
        if self.received and not self.raised:
            self.raised = True
            raise _Terminated

    def restore(self) -> None:
        if self.installed:
            signal.signal(signal.SIGTERM, self.previous)
            self.installed = False


def _resend_sigterm() -> None:
    """Hand the SIGTERM back to whoever had it before the hook ran. With the
    default handler, which the `tcw` command has, the process ends right here,
    killed by SIGTERM, as it would have without `_SigtermCatch`: a parent sees
    -15 and a shell 143. A caller's own Python handler runs inside `os.kill`
    and decides; whatever it raises goes on up."""
    os.kill(os.getpid(), signal.SIGTERM)


def run_generate(command: str, project_root: Path, env: dict[str, str],
                 stdin_text: str, timeout: int, output_cap: int) -> GenerateResult:
    """Run one `generate` hook and return its text, or raise `GenerateError`.

    Every failure mode is a raise, never a partial result: a script that writes
    half a prompt and then dies contributes nothing rather than something
    plausible.
    """
    stopped = GenerateError(f"`{command}` was stopped because tcw received "
                            f"SIGTERM; nothing was used")
    catch = _SigtermCatch()
    try:
        catch.install()
    except BaseException:
        catch.restore()                   # a Ctrl-C during the swap
        raise
    try:
        try:
            result = _run(command, project_root, env, stdin_text, timeout,
                          output_cap, catch)
        finally:
            # A SIGTERM pending as `restore` is entered runs `_handle` before
            # the previous handler is back: armed, it raises `_Terminated`
            # (below); not armed, it is only recorded (after the `try`).
            catch.restore()
    except _Terminated:
        # The hook's group was killed in `_run`. `restore` again, since the
        # signal may have stopped the one in the `finally` before it ran;
        # calling it twice is harmless.
        catch.restore()
        _resend_sigterm()
        raise stopped
    except BaseException:
        if catch.received and not catch.raised:
            # Recorded but never raised (it came before `arm`, or as the
            # handler was being restored): hand it back, then let the error
            # that was already on its way (such as "could not be started")
            # go on, if the previous handler lets the process live.
            catch.raised = True
            _resend_sigterm()
        raise
    if catch.received and not catch.raised:
        catch.raised = True
        _resend_sigterm()
        raise stopped
    return result


def _run(command: str, project_root: Path, env: dict[str, str],
         stdin_text: str, timeout: int, output_cap: int,
         catch: _SigtermCatch) -> GenerateResult:
    from tcw.work.hooks import shell_args
    args, shell = shell_args(command)
    process_tree.prepare()              # Windows: so `contain` below is quick
    try:
        proc = subprocess.Popen(
            args, shell=shell, cwd=str(project_root), env=env,
            stdin=subprocess.PIPE, stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            start_new_session=True)     # its own process group, for the kill
    except OSError as e:
        # A SIGTERM recorded meanwhile is handed back by `run_generate`.
        raise GenerateError(f"`{command}` could not be started: {e}")

    # Everything from here until the hook is collected is one region for the
    # kill below: not only the wait loop but the joins after it, because a
    # hook whose shell has exited can leave a child holding its output pipe
    # open, and the joins wait on that child (TCW-181). It starts right after
    # `Popen`, so a Ctrl-C while the buffers below are made cannot lose the
    # hook either.
    try:
        process_tree.contain(proc)      # Windows: its Job Object, for the kill
        out_chunks: list[bytes] = []
        err_chunks: list[bytes] = []
        out_over, err_over = threading.Event(), threading.Event()
        killed_for = ""
        catch.arm()
        readers = [
            threading.Thread(target=_drain, daemon=True,
                             args=(proc.stdout, output_cap, out_chunks, out_over, True)),
            threading.Thread(target=_drain, daemon=True,
                             args=(proc.stderr, output_cap, err_chunks, err_over, False)),
        ]
        for t in readers:
            t.start()

        def _write_stdin() -> None:
            try:
                proc.stdin.write(stdin_text.encode("utf-8"))
            except (BrokenPipeError, OSError, ValueError):
                pass                      # the script exited without reading; fine
            finally:
                try:
                    proc.stdin.close()
                except Exception:
                    pass

        writer = threading.Thread(target=_write_stdin, daemon=True)
        writer.start()

        # Wait for the cap or the child, whichever comes first. Polling rather
        # than `proc.wait(timeout)` because the cap has to end the run *while*
        # the child is still happily printing — that is the whole point of
        # bounding it. The timeout is read from the clock, not counted in
        # steps: a short wait lasts longer than it asks, about half as long
        # again on Windows, whose timer ticks every 15.6 ms (TCW-242).
        step = 0.02
        started = time.monotonic()
        while True:
            if out_over.is_set():
                killed_for = "cap"
                _kill_group(proc)
                break
            if proc.poll() is not None:
                break
            if time.monotonic() - started >= timeout:
                killed_for = "timeout"
                _kill_group(proc)
                break
            # `wait` with a short timeout sleeps *and* reaps, so a child exiting
            # between polls is noticed immediately rather than after the next tick.
            try:
                proc.wait(timeout=step)
            except subprocess.TimeoutExpired:
                pass

        for t in (*readers, writer):
            t.join(timeout=5)
        returncode = proc.poll()
        if returncode is None:
            try:
                returncode = proc.wait(timeout=5)
            except subprocess.TimeoutExpired:
                returncode = -1
    except BaseException:
        # An interrupt (Ctrl-C) or SIGTERM before the hook was collected. The
        # hook has its own session, so neither signal reached it: kill it, and
        # what it started, before the signal goes on to `tcw.cli.main`
        # (TCW-139) or to `run_generate`, which hands SIGTERM back (TCW-181).
        # A SIGTERM from here on must not interrupt the kill.
        catch.raised = True
        _kill_group(proc)
        try:
            proc.wait(timeout=1)
        except BaseException:
            pass                      # collected later, or by the system
        raise
    finally:
        process_tree.release(proc)

    stderr_text = b"".join(err_chunks).decode("utf-8", errors="replace")

    if killed_for == "cap" or out_over.is_set():
        raise GenerateError(
            f"`{command}` produced more than the {output_cap}-byte output cap "
            f"(work.hooks.output-cap); nothing was used")
    if killed_for == "timeout":
        raise GenerateError(
            f"`{command}` exceeded the {timeout}s timeout "
            f"(work.hooks.timeout); nothing was used")
    if returncode != 0:
        # Everything is discarded, deliberately. Half a prompt reads like a
        # whole one to whoever gets it next.
        raise GenerateError(
            f"`{command}` failed (exit {returncode}); its output was discarded")

    if stderr_text:
        # Forwarded, not swallowed — a generator's diagnostics are how its
        # author debugs it, and this is what `run_bindings` already does.
        sys.stderr.write(stderr_text)
    # UTF-8 with replacement: failing on one bad byte in an otherwise fine
    # prompt trades a usable result for a purity nobody asked for.
    return GenerateResult(
        text=b"".join(out_chunks).decode("utf-8", errors="replace"),
        stderr=stderr_text)
