# Implement round 2

Answers review round 1 (`review/round-1.md`), which rejected the item, by hand on `fix/windows-442`.

## What was done

1. **F1, accepted.**
   - `end` runs `taskkill /F /T` before it ends the job, as the spec's Design said it would.
   - `process_tree.run` calls `prepare()` before `Popen`, so `contain` is quick.
   - The details, the new test (`tests/test_process_tree.py`) and the reviewer's reproduction run again are in TCW-237 implement round 3, which shares this fix: `TimeoutExpired` after 3.1 s, and nothing left running in 6 of 6 cold runs.
2. **The module docstring** now says what `end` does, in that order.

## Tests

Run just now, on Windows 11, at e56caa37: `pytest -n 10 -q -p no:cacheprovider` gave **10035 passed, 196 skipped, 0 failed**. Not run on macOS or Linux, since the Mac session is paused; nothing in this round changes a POSIX path.

## What the plan or spec got wrong

- **The order inside `end`.** The spec's Design said `end` "still runs `taskkill /T`" for a process outside the job. Round 1 ran it after ending the job, when it could no longer follow the parent.

## Records changed

None.

## Rejections answered

`review/round-1.md`: F1 is fixed.
