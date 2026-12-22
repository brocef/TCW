# Implement round 1 — What an object that settles a clash takes

## What was done

On the branch `auto/next`, together with the other five items of the run.

- The guide and the two skills say that such an object is an override: a field it leaves out comes from the parent that was used, and `null` clears it.
- A test holds both halves.

## Test result

`python scripts/run_tests.py` on the final commit 42aba73d1, on macOS with Python 3.12: 11703 passed, 201 skipped, none failed. The results on Windows and in CI are in the review round.

## What the plan or the spec got wrong

Nothing.

## Records

None. What TCW does is unchanged.

## Rejections answered

None.

## Autonomous decisions

- Moved out of request on Brian's choice of 2026-12-22 for this run. Brian also decided that the behavior stays.
