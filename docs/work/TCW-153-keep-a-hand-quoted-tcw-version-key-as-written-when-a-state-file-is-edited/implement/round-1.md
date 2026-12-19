# Implement round 1 — Keep a hand-quoted "tcw-version" key as written when a state file is edited

## What was done

On the branch `fix/record-versions`, TCW-152 and 153 together.

- `_VERSION_LINE` in `tcw/object_folders.py` takes the key in single or double quotes too, and `version_line_in` keeps the line only when it gives a version by itself.

## Test result

The full suite, on the merged code of all seventeen items that go out together: 10,643 passed, 201 skipped, none failed, on Python 3.14.6 and the same on 3.12.13. After the last corrections, the tests of every file they touch pass on both.

The tests for a quoted key fail on the code before this change, and the three for a version that is not on a line of its own fail on the code that was reviewed. All pass now.

## What the plan or the spec got wrong

Nothing.

## Records

None changed, as the spec says.

## Rejections answered

None.

## Autonomous decisions

- The item was moved out of request on Brian's word of 2026-12-18, "Work autonomously on the backlog".
- The request asked to decide whether an edit keeps the key as written. It does for every other spelling of the line, so it does for this one.
