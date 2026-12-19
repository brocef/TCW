# Implement round 1 — Say which manifest entry the lookup passed over, and why

## What was done

On the branch `fix/lookup-messages`, with six other items.

- `_answer` keeps the problem of each entry it passes over and the error starts with them.
- `_landing_note` adds the folder a worktree's path landed on and was not read, for a wrong folder and for one that is not there. It and a store's path share `passed_over_message`.

New tests were run against the code before the change too, where the ones for this item fail.

## Test result

The full suite, on the merged code of all seventeen items that go out together: 10,643 passed, 201 skipped, none failed, on Python 3.14.6 and the same on 3.12.13.

## What the plan or the spec got wrong

The review found that the guide and the capability record promised more than the code does: an entry passed over is not named when another entry's folder is only missing. Both, and the spec, now say when it is. One thing was added: the second note is given only when the folder the path lands on holds a project, since a remote would not help otherwise.

## Records

`cli/find-a-projects-folder-from-its-id`: what the error names.

## Rejections answered

None.

## Autonomous decisions

- The item was moved out of request on Brian's word of 2026-12-18, "Work autonomously on the backlog".
