# Implement round 1 — Correct TCW-113's spec template for the scope message: it lists two endings, the code has three

## What was done

On the branch `fix/guide-corrections`, TCW-94, 176 and 216 together; TCW-143 on `main`, since it changes only a work item's document.

- A dated note in TCW-113's spec, Design 2.2, names the third ending.

## Test result

The full suite, on the merged code of all seventeen items that go out together: 10,643 passed, 201 skipped, none failed, on Python 3.14.6 and the same on 3.12.13. After the last corrections, the tests of every file they touch pass on both.

## What the plan or the spec got wrong

The request asks for the guide to be corrected too. It lists all three already (`docs/guide/cli.md:203-209`).

## Records

None declared, and none changed.

## Rejections answered

None.

## Autonomous decisions

- The item was moved out of request on Brian's word of 2026-12-18, "Work autonomously on the backlog".
- The template itself stays as it was decided then, with the note under it.
