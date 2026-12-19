# Implement round 1 — One test for whether a folder declares a TCW project

## What was done

On the branch `fix/lookup-messages`, with six other items.

- `project_kind` and `declares_project` in `tcw/project_files.py`. `find_marker`, the lookup, linked worktrees and `tcw migrate` use them; `_declares_a_project` and `holds_project` are gone.

New tests were run against the code before the change too, where the ones for this item fail.

## Test result

The full suite, on the merged code of all seventeen items that go out together: 10,643 passed, 201 skipped, none failed, on Python 3.14.6 and the same on 3.12.13.

## What the plan or the spec got wrong

Step 1 put the test of `.tcw/` before that of the root file for `tcw migrate` too. On Python 3.12 that stopped a run beside a 3.x project whose `.tcw/` this user may not open. Found by the review, and mended with a test.

## Records

None changed, as the spec says.

## Rejections answered

None.

## Autonomous decisions

- The item was moved out of request on Brian's word of 2026-12-18, "Work autonomously on the backlog".
- `tcw migrate` no longer takes a project's own `.tcw/` for a 3.x project. It is the one difference, and was never wanted.
