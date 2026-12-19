# Implement round 1 — Set the parent of an existing term with a command

## What was done

On the branch `fix/parents-and-closed`, with TCW-121, 136 and 258 together, and TCW-164 on `fix/load-order-none` on top of it.

- `tcw taxonomy set --parent`, alone or with `--label`. `set_labels` of the taxonomy store takes `parent`.
- The check for a loop of parents moved from the capabilities store to what both tree stores share.
- The warning for an object in another's folder names the command that sets its parent.

## Test result

The full suite, on the merged code of all seventeen items that go out together: 10,643 passed, 201 skipped, none failed, on Python 3.14.6 and the same on 3.12.13. After the last corrections, the tests of every file they touch pass on both.

On the code before this change, 11 cases of `tests/test_tree_parents.py` fail. All pass now.

## What the plan or the spec got wrong

Nothing in the design. The review found that the warning for a folder was lost when a parent project is not on this machine, and two texts that still knew only labels.

## Records

`taxonomy/change-a-terms-parent` is new. `taxonomy/rename-or-move-a-term` says that a move changes no parent, and names the new one.

## Rejections answered

None.

## Autonomous decisions

- The item was moved out of request on Brian's word of 2026-12-18, "Work autonomously on the backlog".
- `move --into` does not set the parent. A folder's place never declares one, for any kind of record, and the warning now gives the command.
