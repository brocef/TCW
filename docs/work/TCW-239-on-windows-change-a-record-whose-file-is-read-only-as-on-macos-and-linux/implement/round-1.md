# Implement round 1 — On Windows, change a record whose file is read-only, as on macOS and Linux

## What was done

On the branch `fix/batch-c`.

- `replace_file` in `tcw/removal.py` moves a file over another. On Windows, one with the read-only attribute is made writable first, by the rules that deleting already has.
- A temporary file that is read-only is removed when a write fails.

## Test result

The full suite on the merged commit 0cb8dd4f6, on macOS: 11,123 passed, 201 skipped, none failed, on Python 3.12.13 and on 3.14.6.

Eight lines of the change were broken in turn, and a test fails for each. Two tests had to be made stricter for this.

## What the plan or the spec got wrong

Nothing.

## Records

None declared, and none changed.

## Rejections answered

None.

## Autonomous decisions

- The item was moved out of request on Brian's word of 2026-12-18, "Work autonomously on the backlog".
- The file stays read-only afterwards, as on macOS and Linux.
- Three places that write a ticket's document in place were left: they fail on a read-only file on every system.
