# Implement round 1 — Say when migrate cannot know whether TCW 3 passed a project's terms

## What was done

On the branch `fix/batch-d`.

- D1 has a second sentence, for a project above one that was migrated earlier: whether TCW 3 passed its terms is not known.
- The upgrade guide says why.

## Test result

The full suite on the merged commit 309fc2fec, on macOS: 11,194 passed, 201 skipped, none failed, on Python 3.12.13 and on 3.14.6.

## What the plan or the spec got wrong

Nothing.

## Records

None declared, and none changed.

## Rejections answered

None.

## Autonomous decisions

- The item was moved out of request on Brian's word of 2026-12-18, "Work autonomously on the backlog".
- Not known is said, and no mark is left in a migrated file to make it known: the file is the person's, and D1 is read once.
