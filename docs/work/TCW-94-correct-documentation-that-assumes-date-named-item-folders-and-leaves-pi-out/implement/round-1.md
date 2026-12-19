# Implement round 1 — Correct documentation that assumes date-named item folders and leaves Pi out

## What was done

On the branch `fix/guide-corrections`, TCW-94, 176 and 216 together; TCW-143 on `main`, since it changes only a work item's document.

- The changelog reference of the `documentation-sync` skill says what a folder name starts with in each mode.
- The configuration guide names Pi beside Claude Code and Codex.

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
