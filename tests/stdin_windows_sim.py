"""Simulate the Windows standard-input reader on macOS and Linux (TCW-204).

Windows cannot be run in this suite, so its reading path is exercised here on
real POSIX pipes and files, with the three Windows-only pieces replaced:

* `tcw.stdin._WINDOWS` is set true, so the reader takes the Windows path.
* `tcw.stdin._peek`, the wrapper around `PeekNamedPipe`, is replaced by
  `fake_peek`, which answers from the real pipe with `PeekNamedPipe`'s contract:
  the number of bytes waiting, `None` when the writer has gone and nothing is
  left, otherwise 0.
* `tcw.stdin._set_binary`, which calls `msvcrt.setmode`, is replaced by a
  recorder, since `msvcrt` exists only on Windows.

`select.select` is replaced by a function that fails the test, which shows the
Windows path does not use it.

This is faithful to `PeekNamedPipe`'s documented contract, not to Windows
itself; the real path is covered by the tests marked `on_windows`.

Run as a script, it is `tcw` with the simulation in place, so a test can give it
a real inherited descriptor as a shell would. Setting `TCW_SIM_PEEK_FAILS`
makes every peek fail.
"""

from __future__ import annotations

import os
import select
import struct
import sys

_REAL_SELECT = select.select      # captured before any test replaces it

binary_calls: list[int] = []


def fake_peek(fd: int) -> int | None:
    """What `PeekNamedPipe` would say about `fd`, read off a real POSIX pipe."""
    import fcntl                  # imported here, so this module imports on Windows
    import termios
    def waiting_now() -> int:
        return struct.unpack("i", fcntl.ioctl(fd, termios.FIONREAD, b"\0" * 4))[0]

    waiting = waiting_now()
    if waiting > 0:
        return waiting
    if _REAL_SELECT([fd], [], [], 0)[0]:
        # Readable: either bytes arrived since the count above, or the writer
        # is gone. Count again, because a writer that writes and closes between
        # the two checks would otherwise read as an end with its bytes unread.
        # The real `PeekNamedPipe` answers both in one call, so it has no such
        # gap; only this stand-in does.
        waiting = waiting_now()
        return waiting if waiting > 0 else None
    return 0


def refuse_select(*args, **kwargs):
    raise AssertionError("the Windows path called select")


def record_binary(fd: int) -> None:
    binary_calls.append(fd)


def simulate(monkeypatch=None) -> None:
    import tcw.stdin
    replacements = [
        (tcw.stdin, "_WINDOWS", True),
        (tcw.stdin, "_peek", fake_peek),
        (tcw.stdin, "_set_binary", record_binary),
        (select, "select", refuse_select),
    ]
    for target, name, value in replacements:
        if monkeypatch is not None:
            monkeypatch.setattr(target, name, value)
        else:
            setattr(target, name, value)


if __name__ == "__main__":
    simulate()
    if os.environ.get("TCW_SIM_PEEK_FAILS"):
        import tcw.stdin

        def _failing_peek(fd):
            raise OSError("PeekNamedPipe failed (Windows error 6)")

        tcw.stdin._peek = _failing_peek
    import tcw.cli
    sys.exit(tcw.cli.main(sys.argv[1:]))
