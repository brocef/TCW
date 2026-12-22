# Implement round 1 — Say why the user-wide file takes no version

## What was done

On the branch `auto/fixes`, together with the other items of the run.

- `tcw-version` in the user-wide file is still refused. The message now says why, and to remove the line.

## Test result

`python scripts/run_tests.py` on the final commit d06118638, on macOS with Python 3.14.6: 11590 passed, 201 skipped, none failed. The rule was broken in a copy of the tree, and `tests/config/test_user_wide_version.py` failed for it. The results on Windows and in CI are in the review round.

## What the plan or the spec got wrong

Nothing found.

## Records

`cli/override-the-team-configuration-for-myself`.

## Rejections answered

None.

## Autonomous decisions

- Moved out of request on Brian's choice of 2026-12-22 for this run, "CI plus small fixes".
- Accept the line, or refuse it with a better message? Both advisors (Codex, and a Plan subagent; both read-only) agreed with the leaning: refuse. TCW 3 reads the same file and refuses it too.
