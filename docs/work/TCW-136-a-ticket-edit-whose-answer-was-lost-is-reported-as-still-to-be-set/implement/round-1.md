# Implement round 1 — Say that a ticket edit whose answer was lost may have been made

## What was done

On the branch `fix/parents-and-closed`, with TCW-121, 136 and 258 together, and TCW-164 on `fix/load-order-none` on top of it.

- `_set_item` in `tcw/work/jira/backend.py` marks the ticket whose edit was sent and not answered, and the message in `tcw/move.py` names it apart.

## Test result

The full suite, on the merged code of all seventeen items that go out together: 10,643 passed, 201 skipped, none failed, on Python 3.14.6 and the same on 3.12.13. After the last corrections, the tests of every file they touch pass on both.

On the code before this change, 2 tests of `tests/work/jira/test_jira_move.py` fail. All pass now.

## What the plan or the spec got wrong

The plan took every `Unreachable` for a lost answer. Jira turning a request away for its rate is one too, and that edit was not made; it stays "still to be set".

## Records

None changed, as the spec says.

## Rejections answered

None.

## Autonomous decisions

- The item was moved out of request on Brian's word of 2026-12-18, "Work autonomously on the backlog".
