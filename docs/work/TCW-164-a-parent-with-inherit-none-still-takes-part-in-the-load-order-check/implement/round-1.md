# Implement round 1 — Leave a parent that passes nothing out of a load-order conflict

## What was done

On the branch `fix/parents-and-closed`, with TCW-121, 136 and 258 together, and TCW-164 on `fix/load-order-none` on top of it.

- `_c3_passing` in `tcw/store/base.py`: when no order keeps every list, the links that pass nothing are left out and the merge is tried again. What only they reach is placed first.
- The families in `tests/migrate/test_migrate_extends.py` pass capabilities, so that their conflicts are real.

## Test result

The full suite, on the merged code of all seventeen items that go out together: 10,643 passed, 201 skipped, none failed, on Python 3.14.6 and the same on 3.12.13. After the last corrections, the tests of every file they touch pass on both.

On the code before this change, 3 tests of `tests/test_load_order.py` fail. All pass now.

## What the plan or the spec got wrong

The spec did not know that `tcw migrate` asks the same function whether to reorder a converted project's parents. Nine of its tests failed, the code was taken out of its batch, and the item went back to spec. The migration's code needed no change: a list without a conflict needs no reordering. The tests had made their conflicts with upstreams that pass nothing.

## Records

`cli/read-ancestors-in-one-load-order`: what happens when no order keeps every list.

## Rejections answered

None.

## Autonomous decisions

- The item was moved out of request on Brian's word of 2026-12-18, "Work autonomously on the backlog".
- Such links are left out only when there is a conflict. Leaving them out always would be simpler, and could change a value in a project that has no conflict today.
- `tcw migrate` writes the list as converted where only such a link conflicts. It used to move the upstream to the front to avoid the warning.
