# Implement round 4

Written by the coordinating session of the autonomous bug run on 2026-12-15, answering review round 3. Wording only.

## What changed

- `tcw/migrate/execute.py`: the both-places-gone sentence now reads "{new}, where the run moves {old}, does not exist either: once the run finishes, if your change was deleting it, delete {new}", which is true whether the run had moved the folder or the person deleted the old place before the move (the progress record cannot tell the two apart).
- `tcw/migrate/execute.py`: the "written" advice says to run the command from the project folder in a POSIX shell, and "on Windows, copy the text out of {record} by hand instead". WSL is no longer named.
- `docs/upgrading/migration-guide-3.X-to-4.0.0.md`: the same two changes (step 2's paragraph about the command; step 4's sentence about the folder a move goes to).
- `tests/migrate/test_stale_progress_advice.py`: the both-gone test checks the new wording; two new tests: `ov` deleted before the move is described without "had moved" or "again", and the Windows note says to copy the text by hand and does not name WSL.

## Tests seen failing first

On round 3's code, three tests failed: the two new ones and the reworded both-gone test.

## Checks

- `tests/migrate/test_stale_progress_advice.py` with `tests/test_static_guards.py`: 45 passed. `tests/migrate` with the documentation, wording and migrate-named tests: 2215 passed, 3 skipped.
- Full suite: not rerun for this wording-only round; round 3's run is in progress and will be reported with the verdict.

## Autonomous decisions

- None beyond the reviewer's two items.
