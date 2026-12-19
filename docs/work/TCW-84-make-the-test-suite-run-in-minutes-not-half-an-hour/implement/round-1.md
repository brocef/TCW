# Implement round 1 — Run the test suite in minutes

## What was done

On the branch `fix/batch-e`.

- `scripts/run_tests.py` runs `pytest` on groups of test files, at most eight at a time.
- CI runs it, and the review stage's instructions and `CONTRIBUTING.md` name it.

## Test result

The full suite on the merged commit 28ee56f97, on macOS: 11,236 passed, 201 skipped, none failed, on Python 3.12.13 and on 3.14.6.

## What the plan or the spec got wrong

Nothing.

## Records

None declared, and none changed.

## Rejections answered

None.

## Autonomous decisions

- The item was moved out of request on Brian's word of 2026-12-18, "Work autonomously on the backlog".
- A script, and not `pytest-xdist`, which would be one more package for everyone. Brian may prefer the package; the script can then go.
- It has not been run on Windows. `CONTRIBUTING.md` says so, and still names `pytest-xdist` there.
