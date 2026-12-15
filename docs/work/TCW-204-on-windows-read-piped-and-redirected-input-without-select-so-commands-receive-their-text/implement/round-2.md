# Implement round 2

A fix folded in from review round 1's one finding, by the coordinating session of the autonomous bug run (2026-12-15).

## What changed

- `tcw/stdin.py`: `_read_to_end(fd, data)` now adds the bytes it reads to the caller's buffer instead of its own. A redirected file whose read fails part-way on Windows therefore refuses as truncated (`StdinTruncated`, naming the byte count and the error), as Design 2 and Design 4 say, instead of as unreadable (`StdinUnreadable`). Nothing was stored in either case; only the message was wrong.
- `tests/test_stdin_windows.py`: new `test_a_file_read_that_fails_after_bytes_is_refused_as_truncated` (simulated Windows; the read returns 5 bytes, then raises). It fails on round 1's code and passes now. It also checks that the error's own text is in the message, which review round 1 noted no Windows test checked.
- `tests/test_stdin.py`: `test_read_to_end_reads_a_real_file` passes the new buffer argument.

- `tests/test_stdin_windows.py`, `test_a_listening_pipe_keeps_waiting`: failed in the full-suite run after the fix above (1 failed, 9316 passed, 118 skipped), and 2 runs in 5 on its own. Traced: under the machine's load each 20 ms sleep overshot, so three peeks used the whole 0.3 s gap and the reader took the "nothing arrived" ending. The reader was right; the test's bound was too tight for what it checks (that "nothing waiting yet" keeps polling). It now uses a 5 s bound: 0 failures in 25 runs.
- `tests/stdin_windows_sim.py`, `fake_peek`: while tracing, a separate gap in the stand-in was closed: a writer that writes and closes between its byte count and its readable check read as an end with the bytes unread. It now counts again after the readable check. The real `PeekNamedPipe` answers both in one call.

## Checks

- `tests/test_stdin.py` and `tests/test_stdin_windows.py`: 52 passed, 3 skipped.
- Full suite: run after this change; its result is recorded in review round 1, which judges this round.

## Autonomous decisions

- Review round 1 recommended accepting and offered this as a fold-in or a rejection; folded in, since it is a few lines and the project prefers small follow-ups done inside the item being closed.
