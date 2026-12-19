# Implement round 1 — Name the personal manifest that is read in a linked worktree

## What was done

On the branch `fix/lookup-messages`, with six other items.

- `personal_manifest` in `tcw/store/project.py` gives the file that is read, and every message that advises an entry there uses it.

New tests were run against the code before the change too, where the ones for this item fail.

## Test result

The full suite, on the merged code of all seventeen items that go out together: 10,643 passed, 201 skipped, none failed, on Python 3.14.6 and the same on 3.12.13.

## What the plan or the spec got wrong

`_changed_answer` first took the worktree from the project that asked, and the lookup takes it from the active one. Found by the review, and mended with a test. Two texts that state the general rule for an absolute path, in `tcw/config.py` and `tcw/store/manifest.py`, still name the file by its short name: they are read before it is known which project asks.

## Records

None changed, as the spec says.

## Rejections answered

None.

## Autonomous decisions

- The item was moved out of request on Brian's word of 2026-12-18, "Work autonomously on the backlog".
