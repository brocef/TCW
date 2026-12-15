"""Reading piped intake without ever blocking on a stdin nobody will close.

`sys.stdin.isatty()` being false does **not** mean "a pipe carrying data". It
means "not a terminal", which also covers a pipe an ancestor process holds open
and never writes to — a subprocess, a CI runner, a hook. A bare
`sys.stdin.read()` on one of those waits for an EOF that never arrives, which is
how an automated caller gets stranded rather than failed.

So the read is bounded, and the bound is a **gap in the stream**, not a total
duration: `select` is polled before every chunk, so a producer that streams for a
minute is read in full while one that never starts gives up after one interval.

Three endings, deliberately distinct — conflating any two of them loses data:

* **EOF** — the producer finished. Return the text.
* **Nothing arrived** — ambiguous (usually no intake was intended), so proceed
  without it and say so on stderr.
* **Something arrived, then it stalled** — unambiguous: intake *was* intended and
  the rest is gone. Refuse, rather than store a fragment as though it were the
  document.

And one outcome that is not an ending: standard input that cannot be polled or
read at all is **refused**, with `StdinUnreadable` (or `StdinTruncated` if some
bytes had already arrived). A failed poll proves nothing about whether text was
sent, so going on without it would silently lose text that was.

**This module owns file descriptor 0.** Call `read_piped_stdin()` before anything
touches `sys.stdin`, and do not read `sys.stdin` afterwards: bytes are taken with
`os.read` off the raw descriptor, so anything already pulled into the text
layer's buffer would be lost.

**On Windows** `select` accepts only network sockets, so it cannot poll standard
input there. Instead: a redirected regular file is read straight to its end (a
file there always ends); a pipe is polled with `PeekNamedPipe`, with the same
gap bound and the same endings; standard input is set to binary mode first; and
a character device that is not a terminal, such as `NUL`, is not read. On macOS
and Linux nothing changed: every kind of input goes through `select`.

**Two paths, split on whether a real descriptor exists.** Everything above
describes the descriptor path. A `sys.stdin` with no `fileno()` — an embedder
substituting `io.StringIO`, pytest's captured stdin — is not an operating-system
stream at all, so it cannot be the inherited pipe this module guards against, and
it is read plainly. Getting that wrong is not theoretical: requiring a descriptor
silently broke in-process `main()` callers, and the suite caught it.
"""

from __future__ import annotations

import os
import select
import stat
import sys
import time
from typing import NoReturn

DEFAULT_TIMEOUT = 2.0
TIMEOUT_ENV = "TCW_STDIN_TIMEOUT"
_CHUNK = 65536

# Which way to wait for input. A module global, so tests can simulate Windows.
_WINDOWS = sys.platform == "win32"
_PEEK_INTERVAL = 0.02             # seconds between peeks at a Windows pipe
# The two `PeekNamedPipe` failures that are not failures to read.
_ERROR_BROKEN_PIPE = 109          # every writer has closed the pipe: the end
_ERROR_PIPE_LISTENING = 536       # a named pipe's writer has not connected yet:
                                  # nothing is waiting, keep polling
# ERROR_PIPE_NOT_CONNECTED (233) is deliberately not the end: it says no process
# is on the other end, not that the text was delivered in full, so treating it
# as the end could store a fragment as though it were whole. It is a failure.


class StdinTruncated(ValueError):
    """Piped input stopped arriving before EOF.

    A `ValueError` subclass on purpose. Every command that reads intake does so
    before it creates anything, and `tcw.cli.main` reports any `ValueError` as
    `tcw <command>: <message>` with exit 1 (the `except (ValueError,
    MultipleMatch)` clause in `tcw/cli.py`), so refusing a partial read creates
    nothing, without a line of new error handling.
    """


class StdinUnreadable(ValueError):
    """Standard input could not be polled or read at all.

    Whether text was sent is then unknown, and going on as though nothing came
    is exactly how sent text gets lost (TCW-204: on Windows `select` raised on
    every pipe, and the text was dropped behind a false "no piped input"
    warning). So the command refuses and says how to send nothing on purpose.
    A `ValueError` for the same reason as `StdinTruncated`.
    """


def _configured_timeout() -> float:
    """Seconds to wait for the next chunk. A malformed setting must not break
    item creation, so anything unusable falls back to the default."""
    raw = os.environ.get(TIMEOUT_ENV)
    if raw is None:
        return DEFAULT_TIMEOUT
    try:
        value = float(raw)
    except (TypeError, ValueError):
        return DEFAULT_TIMEOUT
    # NaN fails both comparisons, so this also rejects it.
    return value if value >= 0 else DEFAULT_TIMEOUT


def _unreadable(error: BaseException, chunks: bytearray) -> NoReturn:
    """Refuse standard input that could not be polled or read.

    Before any byte, whether text was sent is unknown: `StdinUnreadable`. After
    some, intake was plainly intended and the rest is lost: `StdinTruncated`.
    """
    if chunks:
        raise StdinTruncated(
            f"piped input could not be read after {len(chunks)} byte(s) "
            f"({error}) — refusing to store a truncated intake.") from error
    raise StdinUnreadable(
        f"could not read standard input ({error}) — refusing rather than going "
        f"on without it. If no text was meant, run the command with "
        f"< /dev/null (< NUL in Windows cmd).") from error


# -- Windows ------------------------------------------------------------------
# `select` on Windows accepts only network sockets; on a pipe or a file it
# raises at once. So there a pipe is polled with `PeekNamedPipe`, which says
# how many bytes are waiting without taking them, and a file is read to its
# end. `msvcrt` and `ctypes` are imported only when this path runs.

def _set_binary(fd: int) -> None:
    """Make sure the C runtime never reads `fd` in text mode, where a read
    could go past the peeked count looking for a `\n` after a `\r`, or stop
    at a Ctrl-Z. CPython normally does this at start-up already."""
    import msvcrt
    msvcrt.setmode(fd, os.O_BINARY)


def _read_to_end(fd: int, data: bytearray) -> str:
    """Read a regular file to its end. Used on Windows only: a file there
    always ends, so it needs no bound. (On Linux a regular-file inode such as
    tracefs's `trace_pipe` can block like a stream, so there files keep the
    bounded `select` loop.) Errors propagate to the caller. The bytes are
    added to the caller's `data`, so that a read failing part-way leaves the
    caller knowing bytes had arrived, and it refuses as truncated."""
    while True:
        block = os.read(fd, _CHUNK)
        if not block:
            return data.decode("utf-8", "replace")
        data += block


def _peek_handle(handle, peek_named_pipe, get_last_error) -> int | None:
    """Ask `PeekNamedPipe` about a pipe: the bytes waiting, `None` when every
    writer has gone, or 0 while a named pipe's writer has not connected.

    The Windows call and `get_last_error` are passed in, so the mapping of
    failure codes can be tested off Windows."""
    import ctypes
    from ctypes import wintypes
    available = wintypes.DWORD(0)
    ok = peek_named_pipe(handle, None, 0, None, ctypes.byref(available), None)
    if not ok:
        code = get_last_error()       # at once, before anything can change it
        if code == _ERROR_BROKEN_PIPE:
            return None
        if code == _ERROR_PIPE_LISTENING:
            return 0
        raise OSError(f"PeekNamedPipe failed (Windows error {code})")
    return available.value


_kernel32_peek_cache = None


def _kernel32_peek():
    """`kernel32.PeekNamedPipe`, declared explicitly so a 64-bit handle is not
    cut to 32 bits, and `ctypes.get_last_error`. Windows only."""
    global _kernel32_peek_cache
    if _kernel32_peek_cache is None:
        import ctypes
        from ctypes import wintypes
        kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
        peek = kernel32.PeekNamedPipe
        peek.argtypes = [wintypes.HANDLE, wintypes.LPVOID, wintypes.DWORD,
                         ctypes.POINTER(wintypes.DWORD),
                         ctypes.POINTER(wintypes.DWORD),
                         ctypes.POINTER(wintypes.DWORD)]
        peek.restype = wintypes.BOOL
        _kernel32_peek_cache = (peek, ctypes.get_last_error)
    return _kernel32_peek_cache


def _peek(fd: int) -> int | None:
    """`PeekNamedPipe` on the descriptor's Windows handle (see `_peek_handle`)."""
    import msvcrt
    return _peek_handle(msvcrt.get_osfhandle(fd), *_kernel32_peek())


def _peek_wait(fd: int, wait: float) -> int | None:
    """Wait up to `wait` seconds for a Windows pipe, with `select`'s meaning:
    the bytes waiting, `None` once the pipe has ended, or 0 if the gap passed
    with nothing. A wait of 0 peeks exactly once."""
    deadline = time.monotonic() + wait
    while True:
        available = _peek(fd)        # a module global, looked up each call
        if available is None or available > 0:
            return available         # ended, or that many bytes waiting
        left = deadline - time.monotonic()
        if left <= 0:
            return 0                 # the gap passed with nothing
        time.sleep(min(_PEEK_INTERVAL, left))


def _select_wait(fd: int, wait: float) -> int:
    """Wait up to `wait` seconds with `select` (macOS and Linux): `_CHUNK` if
    the descriptor is readable, else 0. It never says "ended": an end shows as
    `os.read` returning `b""`."""
    return _CHUNK if select.select([fd], [], [], wait)[0] else 0


def read_piped_stdin(timeout: float | None = None) -> str:
    """Piped intake, or `""` when there is none. Never blocks indefinitely.

    Raises `StdinTruncated` when bytes arrived and then stopped without EOF, or
    could not be read after some arrived; `StdinUnreadable` when standard input
    could not be polled or read before any byte arrived.
    """
    wait = _configured_timeout() if timeout is None else timeout

    try:
        stdin = sys.stdin
        if stdin is None or stdin.isatty():
            return ""                    # a terminal is never intake
    except (OSError, ValueError):
        return ""

    try:
        fd = stdin.fileno()
    except (OSError, ValueError):
        # No operating-system descriptor, so this cannot be the inherited pipe
        # this module exists to survive — it is an in-memory or synthetic stream
        # (an embedder substituting `io.StringIO`, pytest's captured stdin).
        # Reading it cannot wait on an EOF from another process, so the plain
        # read is both safe and the only thing that works.
        #
        # This is the *only* fallback to a blocking read, and the distinction is
        # exact: a descriptor that exists but cannot be polled is still an OS
        # stream and must never be read this way. Ceiling: a synthetic object
        # that hides a real pipe behind a `read()` and no `fileno()` would still
        # block. Nothing in TCW does that, and no caller can reach it by accident.
        try:
            return stdin.read()
        except (AttributeError, OSError, ValueError):
            return ""     # not readable at all

    chunks = bytearray()
    wait_for = _select_wait
    if _WINDOWS:
        try:
            mode = os.fstat(fd).st_mode
            if stat.S_ISREG(mode):
                _set_binary(fd)
                return _read_to_end(fd, chunks)  # a file on Windows always ends
            if not stat.S_ISFIFO(mode):
                # A character device such as NUL: reading NUL gives nothing,
                # and any other device could block for ever, with no way to
                # poll it. So it is not read.
                return ""
            _set_binary(fd)
        except (OSError, ValueError) as error:
            _unreadable(error, chunks)
        wait_for = _peek_wait
    while True:
        try:
            size = wait_for(fd, wait)
            if size is None:
                return chunks.decode("utf-8", "replace")     # the writer is gone
            if size == 0:
                break                    # the bound expired
            block = os.read(fd, min(size, _CHUNK))
        except (OSError, ValueError) as error:
            # An unusable descriptor. Never retry with a blocking read: a
            # fallback that reintroduces the hang is not a fallback. And never
            # treat it as "nothing arrived": that drops text that was sent.
            _unreadable(error, chunks)
        if not block:
            return chunks.decode("utf-8", "replace")     # EOF: the complete end
        chunks += block

    if chunks:
        raise StdinTruncated(
            f"piped input stopped after {len(chunks)} byte(s) without ending — "
            f"refusing to store a truncated intake. If the producer is simply "
            f"slow, raise {TIMEOUT_ENV} (seconds, currently {wait:g}).")
    if wait:                             # 0 is an explicit opt-out, not a mistake
        print(f"warning: no piped input after {wait:g}s — proceeding without it "
              f"(close stdin, or set {TIMEOUT_ENV} to wait longer)",
              file=sys.stderr)
    return ""
