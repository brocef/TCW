# Implement round 1 — `show` says that a name is made up

## What was done

On the branch `auto/fixes`, together with the other items of the run.

- A term or capability that overrides nothing and lacks a part says so: `name: (none declared)`, a warning with the sentence of `tcw validate`, and `missing` in `--json`.
- With its parent not on this machine, `show` says that the name is not known, and calls nothing missing.

## Test result

`python scripts/run_tests.py` on the final commit d06118638, on macOS with Python 3.14.6: 11590 passed, 201 skipped, none failed. The rule was broken in a copy of the tree, and `tests/test_show_incomplete.py` failed for it. The results on Windows and in CI are in the review round.

## What the plan or the spec got wrong

The plan worked out what is missing from the combined record. There an empty description looks like none at all, so it is now worked out from the declaration, in `combine`.

## Records

`taxonomy/read-a-term` and `capabilities/read-a-capability`.

## Rejections answered

None.

## Autonomous decisions

- Moved out of request on Brian's choice of 2026-12-22 for this run, "CI plus small fixes".
- Change `name` in `--json`? Both advisors (Codex, and a Plan subagent; both read-only) agreed with the leaning: no. It stays, and `missing` is added, so no reader breaks.
