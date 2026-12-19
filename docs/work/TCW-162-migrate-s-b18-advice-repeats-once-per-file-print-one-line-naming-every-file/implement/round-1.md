# Implement round 1 — Say once, for all the files, which git rule would ignore them

## What was done

On the branch `fix/lookup-messages`, with six other items.

- `ignored_blockers` collects the files under their rule and makes one `B18` for each. Files for which no line works are kept apart.

New tests were run against the code before the change too, where the ones for this item fail.

## Test result

The full suite, on the merged code of all seventeen items that go out together: 10,643 passed, 201 skipped, none failed, on Python 3.14.6 and the same on 3.12.13.

## What the plan or the spec got wrong

Nothing in the design. Five tests expected one line for each file and were changed with it.

## Records

None changed, as the spec says.

## Rejections answered

None.

## Autonomous decisions

- The item was moved out of request on Brian's word of 2026-12-18, "Work autonomously on the backlog".
