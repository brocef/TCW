# Implement round 1 — Warn about an unknown configuration key

## What was done

On the branch `auto/next`, together with the other five items of the run.

- `tcw validate` warns about a key of `.tcw/tcw-config.yaml` that TCW does not know, at the top level and directly under `taxonomy` and `capabilities`, and names the one it may stand for.

## Test result

`python scripts/run_tests.py` on the final commit 42aba73d1, on macOS with Python 3.12: 11703 passed, 201 skipped, none failed. The results on Windows and in CI are in the review round.

## What the plan or the spec got wrong

The spec first asked for a check of the personal files too. They have one: what they may set is a fixed list.

## Records

`cli/validate-a-project`.

## Rejections answered

None in an earlier round; the review's findings were answered before this round was written.

## Autonomous decisions

- Moved out of request on Brian's choice of 2026-12-22 for this run.
- The two sections were added to the request's top level, since the gap was recorded as one.
