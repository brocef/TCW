# Implement round 1 — A stray broken file no longer stops the checks

## What was done

On the branch `auto/fixes`, together with the other items of the run.

- `_record_files` in `tcw/validate.py` names the files that the taxonomy and capabilities checks read. Only a problem in one of them stops those checks.
- When they are stopped, the findings about the shape of the folders are still made.
- A YAML error that the scan did not foresee is a finding, where it ended the run.
- After the first review: a record with a character YAML forbids, or a description that is not UTF-8, is one finding at its own file. `DuplicateKey` names the one error that does not stop the checks.

## Test result

`python scripts/run_tests.py` on the final commit d06118638, on macOS with Python 3.14.6: 11590 passed, 201 skipped, none failed. The rule was broken in a copy of the tree, and `tests/test_validate_stray_yaml.py` failed for it. The results on Windows and in CI are in the review round.

## What the plan or the spec got wrong

The plan did not see that five existing tests used a stray file to make the checks stop. They now break a record. The spec does not mention inherited records, which do stop the checks; the guide and the record say so.

## Records

`cli/validate-a-project`.

## Rejections answered

None.

## Autonomous decisions

- Moved out of request on Brian's choice of 2026-12-22 for this run, "CI plus small fixes".
- Which files may stop the checks? Both advisors (Codex, and a Plan subagent; both read-only) agreed with the leaning: only those the checks read.
