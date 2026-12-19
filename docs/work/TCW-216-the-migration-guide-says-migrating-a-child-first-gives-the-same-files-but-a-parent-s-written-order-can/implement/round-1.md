# Implement round 1 — The migration guide says migrating a child first gives the same files, but a parent's written order can differ

## What was done

On the branch `fix/guide-corrections`, TCW-94, 176 and 216 together; TCW-143 on `main`, since it changes only a work item's document.

- The guide says that a `parents:` list can be written in another order when a child goes first, for which projects, and that parents first gives the order the D8 reports describe.

## Test result

The full suite, on the merged code of all seventeen items that go out together: 10,643 passed, 201 skipped, none failed, on Python 3.14.6 and the same on 3.12.13. After the last corrections, the tests of every file they touch pass on both.

## What the plan or the spec got wrong

Nothing.

## Records

None declared, and none changed.

## Rejections answered

None.

## Autonomous decisions

- The item was moved out of request on Brian's word of 2026-12-18, "Work autonomously on the backlog".
- The guide is corrected, and the command is not. A run reads the related projects as they are at that moment; an order that does not depend on that would need every run to work out the final state of all of them.
