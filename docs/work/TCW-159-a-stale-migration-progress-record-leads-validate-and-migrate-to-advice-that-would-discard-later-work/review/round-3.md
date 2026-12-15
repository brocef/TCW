---
verdict: rejected
judges: 3
---

# Review round 3

Reviewed by a separate read-only agent (`tcw:reviewer`), judging implement round 3 (written by the coordinating session). Recorded by the coordinating session of the autonomous bug run on 2026-12-15.

## Checks run for this round

- `tests/migrate` and `tests/test_static_guards.py`: 446 passed.
- Hands-on: a run stopped after phase C, in a folder whose path holds a space; the written file edited; the advice's command copied exactly and run through `/bin/sh` from the project folder: exit 0, the file byte for byte as the run wrote it; `tcw migrate` then exited 0. Also run under a pipx-installed Python, whose path holds a space (`…/Application Support/pipx/venvs/tcw-cli/bin/python`): long but on one quoted line, copyable, and it worked.

## Review round 2's list

1. Done: "gone too" only when the old place is gone as well.
2. Done: `shlex.quote(sys.executable) -c shlex.quote(program)`, and the test runs the printed text with no substitution.

## Why rejected

- **A third case still describes what happened falsely.** Stopped before the move, the person deleted `docs/capabilities/ov` by hand: the advice said "docs/capabilities/auth, where the run had moved docs/capabilities/ov, is gone too … delete docs/capabilities/auth again", but the run never moved `ov` and `auth` never existed. The record does not say which steps are done, so this cannot be told apart from "moved, then both deleted"; what the person is told to do is harmless, but the sentence must be true either way.
- **The Windows note is wrong.** It said to use WSL; natively on Windows `sys.executable` is a `C:\…\python.exe` path, which a WSL shell cannot run as written. (Reasoned from how the paths behave, not run on Windows.)

## What implement must do

Belongs to this change:
1. Word the both-places-gone sentence so it is true whether or not the move happened, with a test where `ov` is deleted before the move.
2. Fix the Windows note in the "written" advice and in the migration guide: on Windows, copy the text out of the record by hand.

Needs a separate change: none.

## Autonomous decisions

- Rejected on the reviewer's recommendation. This is the third rejection in a row, each finding a hole in the previous round's fix rather than in the original work, so after making the two wording fixes (implement round 4) the coordinating session stopped looping and brought the split to Brian.
