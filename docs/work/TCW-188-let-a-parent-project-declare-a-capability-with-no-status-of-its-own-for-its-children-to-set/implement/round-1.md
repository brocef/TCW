# Implement round 1 — The status Delegated

## What was done

On the branch `auto/next`, together with the other five items of the run.

- A sixth status, `Delegated`. `tcw validate` warns each project that inherits such a capability and has not set a status of its own.
- `Gaps` and `Blocked by` on it are an error, and `add` refuses them.

## Test result

`python scripts/run_tests.py` on the final commit 42aba73d1, on macOS with Python 3.12: 11703 passed, 201 skipped, none failed. The results on Windows and in CI are in the review round.

## What the plan or the spec got wrong

The spec did not say what a record that only clears the status with `null` means. It has not set one, and is told so.

## Records

`capabilities/set-a-capabilitys-status`, `capabilities/add-a-capability`, `capabilities/validate-capabilities`, and the term `capability/status`.

## Rejections answered

None.

## Autonomous decisions

- Moved out of request on Brian's choice of 2026-12-22 for this run.
- The name, and no check that the project has children, which the issue asked for: the advisor agreed with both.
- The warning names the inherited capability where the project has no record of its own. The check on Windows found that the first version named a folder that does not exist.
