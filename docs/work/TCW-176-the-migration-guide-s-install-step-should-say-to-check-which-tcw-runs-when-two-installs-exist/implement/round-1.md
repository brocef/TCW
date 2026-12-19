# Implement round 1 — The migration guide's install step should say to check which tcw runs when two installs exist

## What was done

On the branch `fix/guide-corrections`, TCW-94, 176 and 216 together; TCW-143 on `main`, since it changes only a work item's document.

- Step 4 of "Before you start" says what a 3.x version still printed means, how to list every install, and the two ways out.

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
- The README is left alone: it describes a first install, and the setup skill has the procedure for a `tcw` that is already there.
