# Implement round 1 — Jira settings in a parent that keeps its work in files

## What was done

On the branch `auto/next`, together with the other five items of the run.

- `work.jira` without `backend: jira` is no finding of itself. Every problem in the block is still an error, except a key that is missing (`problems_for_children` in `tcw/work/jira/config.py`).

## Test result

`python scripts/run_tests.py` on the final commit 42aba73d1, on macOS with Python 3.12: 11703 passed, 201 skipped, none failed. The results on Windows and in CI are in the review round.

## What the plan or the spec got wrong

The first version of the spec checked only the names of keys. A wrong value then failed no validation, while every work command of the child failed. The spec is corrected.

## Records

`cli/inherit-configuration-from-parents` and `work/keep-work-items-in-jira`.

## Rejections answered

None in an earlier round; the review's findings were answered before this round was written.

## Autonomous decisions

- Moved out of request on Brian's choice of 2026-12-22 for this run.
- No finding when the project lists no children: a parent never has to name them. The advisor, a separate read-only agent, agreed.
