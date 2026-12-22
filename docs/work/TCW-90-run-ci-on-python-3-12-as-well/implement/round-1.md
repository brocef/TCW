# Implement round 1 — Run CI on Python 3.12 as well

## What was done

On the branch `auto/fixes`, together with the other items of the run.

- `.github/workflows/test.yml` runs the suite on Linux with 3.11, 3.12 and 3.14. The comment that explained why 3.12 was left out is replaced.

## Test result

`python scripts/run_tests.py` on the final commit d06118638, on macOS with Python 3.14.6: 11590 passed, 201 skipped, none failed. The results on Windows and in CI are in the review round.

## What the plan or the spec got wrong

Nothing found.

## Records

None. No capability changes.

## Rejections answered

None.

## Autonomous decisions

- Moved out of request on Brian's choice of 2026-12-22 for this run, "CI plus small fixes".
- Is 3.13 needed too? Both advisors (Codex, and a Plan subagent; both read-only) agreed with the leaning: no. It lies between two versions that are run.
