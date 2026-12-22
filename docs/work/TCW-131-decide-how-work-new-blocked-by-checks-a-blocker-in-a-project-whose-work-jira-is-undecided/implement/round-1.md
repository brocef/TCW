# Implement round 1 — A blocker in a project whose Jira settings are not all here

## What was done

On the branch `auto/fixes`, together with the other items of the run.

- `existing_item` in `tcw/work/open.py` answers a full identifier of another project from the item's folder, and returns the identifier alone.
- An active project in Jira mode still opens the other project, and stops with exit 7 before any request.
- After the first review: `--unblocked-by` opens no project for a full identifier, so the same reference can be removed.

## Test result

`python scripts/run_tests.py` on the final commit d06118638, on macOS with Python 3.14.6: 11590 passed, 201 skipped, none failed. The rule was broken in a copy of the tree, and `tests/work/test_blocker_undecided.py` failed for it. The results on Windows and in CI are in the review round.

## What the plan or the spec got wrong

Design D2 left out `--unblocked-by`. As first built, a blocker could be added that no command could remove. The spec is corrected.

## Records

`work/manage-blocking-relations`.

## Rejections answered

None.

## Autonomous decisions

- Moved out of request on Brian's choice of 2026-12-22 for this run, "CI plus small fixes".
- Look the item up by its folder, or go on refusing? Both advisors (Codex, and a Plan subagent; both read-only) agreed with the leaning: by its folder, as `tcw validate` does.
- The change was narrowed to projects that keep their work in files, because in Jira mode it made two requests before it refused.
