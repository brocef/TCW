# Implement round 1 — One exit code for a project ID that nothing has

## What was done

On the branch `auto/next`, together with the other five items of the run.

- `cover` in `tcw/scope.py` raises `UnknownProject`, exit code 1, for a `--project` no project has. `tcw serve` still answers 400.

## Test result

`python scripts/run_tests.py` on the final commit 42aba73d1, on macOS with Python 3.12: 11703 passed, 201 skipped, none failed. The results on Windows and in CI are in the review round.

## What the plan or the spec got wrong

Nothing in the design. Two test names in its table were wrong, and are corrected.

## Records

`cli/choose-which-projects-a-list-or-show-command-covers`.

## Rejections answered

None.

## Autonomous decisions

- Moved out of request on Brian's choice of 2026-12-22 for this run.
- `show nosuch.work/x --project other` stays 2, and a write to another project's object stays 3: both are refused before any project is looked for. The advisor had suggested changing the first.
