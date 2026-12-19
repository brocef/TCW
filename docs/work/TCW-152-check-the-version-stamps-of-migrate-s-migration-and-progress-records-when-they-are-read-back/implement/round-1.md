# Implement round 1 — Check the version stamps of migrate's records when they are read back

## What was done

On the branch `fix/record-versions`, TCW-152 and 153 together.

- `read_record` in `tcw/migrate/record.py` raises `RecordUnusable` for a migration record that cannot be read, is no mapping, gives a key twice, has a section of the wrong kind, or has no version, a malformed one or that of a newer TCW. The run then has blocker B21, for its own record when it would add to it, and for that of a project it extends when it needs it.
- `load` in `tcw/migrate/progress.py` raises `ProgressNewer` for a newer TCW's progress record, before its steps are read. B17 then says to upgrade, and not to restore the project.
- A rename or move of a capability is refused while the migration record cannot be used.

## Test result

The full suite, on the merged code of all seventeen items that go out together: 10,643 passed, 201 skipped, none failed, on Python 3.14.6 and the same on 3.12.13. After the last corrections, the tests of every file they touch pass on both.

On the code before this change, 25 of the tests written first fail. Of those added after the review, 31 cases fail on the code that was reviewed. All pass now.

## What the plan or the spec got wrong

Nothing in the design. The request spoke of a record read as this version's; writing the spec showed that it was also written over, and the ids in it lost.

## Records

None changed, as the spec says.

## Rejections answered

None.

## Autonomous decisions

- The item was moved out of request on Brian's word of 2026-12-18, "Work autonomously on the backlog".
- A damaged record stops the run as well, not only one of another version: it was written over too, and nothing else keeps the ids.
- `tcw validate` does not check the migration record, since only `tcw migrate` and a rename use it.
