# Implement round 3

Written by the coordinating session of the autonomous bug run on 2026-12-15, answering review round 2.

## What changed

- `tcw/migrate/execute.py`, `advice`: for a move whose new place is missing, the "gone too" sentence is added only when the old place is gone as well (the run had moved the folder and the person deleted the new place). When the old place is still there, the move has not happened, and the advice is the plain "before" advice.
- `tcw/migrate/execute.py`, `_write_back`: the command now names the interpreter tcw itself runs under (`shlex.quote(sys.executable)`), which has PyYAML, and quotes the program with `shlex.quote`, so a path holding a space or an apostrophe survives. The "written" advice says to run it from the project folder in a POSIX shell (on Windows, WSL or another such shell); it no longer asks for "a Python that has PyYAML".
- `docs/upgrading/migration-guide-3.X-to-4.0.0.md`: the paragraph about the command says the same, and that on Windows the text can also be copied out of the record by hand.
- `tests/migrate/test_stale_progress_advice.py`: the helper that follows the advice now runs the exact command the advice prints, through `/bin/sh`, and checks that it names tcw's own interpreter (before, it swapped `python3` for the test's Python). Two new tests: a move not yet made (stopped before step 2, `ov` edited) gets no "gone too" and no "delete … again"; and the command writes back a file whose path holds an apostrophe and a space.

## Tests seen failing first

With each fix taken back out, four tests failed: the new move test (it said "gone too"), the apostrophe test, and the two existing tests that follow a write-back command (the helper now refuses a command that does not name tcw's interpreter).

## Checks

- `tests/migrate`: 426 passed. Documentation, wording and source guards: 1696 passed, 3 skipped. (The word "Git" is forbidden in TCW's own messages by an existing guard, so the Windows note says WSL.)
- Full suite: in the review round that follows.

## Autonomous decisions

- Making the two changes as an implement round rather than folding them into a review verdict / decided without consulting, so that the advice text, which can cost a user their work, gets a separate review; not significant otherwise.
