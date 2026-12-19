# Implement round 1 — Run the records check when a forced move leaves implementation past the next stage

## What was done

1. `passes_records_gate` in `tcw/work/model.py` says whether a move passes the line the records gate guards, and `gates_for` takes the stage the item comes from.
2. `tcw/work/advance.py` uses it for the gate and for the line that names what was not compared.
3. Tests in `tests/work/test_stage_table.py` and `tests/work/test_advance.py`.
4. The record `work/advance-a-work-item`, the two guides, the `configure` skill, the changelog and the release note.

## Checks

- Against the code before the change, nine of the tests in `test_advance.py` fail: the forced moves name no records gate, and a discarded item goes to `qa` and `completed`.
- Bare `pytest`: `10347 passed, 199 skipped, 1 failed` at `de6d5623a`, on Python 3.14, the files split over eight `pytest` commands run at the same time. The one failure was `tests/test_no_node.py`, whose list of functions that may say "node" lacked a new one; it was added in `277e57ac8`, which changes that test file alone, and the file passes. The fixes after it (`dfa4b1b4c`) were tested with the 126 test files that use the changed code or read TCW's source, all passing. CI ran the whole suite on what was merged, `5a51bec77`, on Python 3.11 and 3.14: passed, both jobs and the web build (run 50423220824).
- The QA plan by hand: every scenario passed.

## What the plan or the spec got wrong

- Nothing in the design. One test left out the accepted rounds that a move to `completed` needs first, so the completion gate refused it before the records gate; the test now has them.
- The code was written before its tests were first run, because the computer was busy with another session's measurements. The tests were then run against the old code.

## Autonomous decisions

- **Moving the item out of `request`.** Brian, on 2026-12-18: "Work autonomously on the backlog".
- **A discarded item counts as not yet checked**, since it may have been discarded from any stage.
