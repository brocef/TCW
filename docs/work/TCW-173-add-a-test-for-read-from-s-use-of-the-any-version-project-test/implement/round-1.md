# Implement round 1 — Test where a clone goes when a worktree's path lands on a 3.x copy

## What was done

On the branch `fix/lookup-messages`, with six other items.

- A test in `tests/test_manifest_worktree.py`: the folder where provisioning would put a clone is the one where the lookup read the entry.

New tests were run against the code before the change too; this item's is checked by breaking the line it covers.

## Test result

The full suite, on the merged code of all seventeen items that go out together: 10,643 passed, 201 skipped, none failed, on Python 3.14.6 and the same on 3.12.13.

## What the plan or the spec got wrong

The spec named `entry_elsewhere` for the placement. That reads the manifests after the project's own, and here the entry is in its own. The test takes the recorded placement, as provisioning does when the lookup refuses.

## Records

None changed, as the spec says.

## Rejections answered

None.

## Autonomous decisions

- The item was moved out of request on Brian's word of 2026-12-18, "Work autonomously on the backlog".
