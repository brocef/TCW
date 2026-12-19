# Plan — Run the records check when a forced move leaves implementation past the next stage

One agent, on the branch `fix/broken-neighbour`, after TCW-254's code. The tests pass after each step.

## Steps

1. **Which moves run it** (criteria 4, 5, 6). `tcw/work/model.py`: add `passes_records_gate(current, target, enabled)`, and give `gates_for` the stage the item comes from. `tests/work/test_stage_table.py`: the pairs of stages the spec's Design names, each way, with all stages, without `review`, and without `review` and `qa`. Done when they pass, having failed before.
2. **The move** (criteria 1, 2, 3, 7, 8). `tcw/work/advance.py`: `_run_gates` passes the item's stage, and the line naming what was not compared asks `passes_records_gate`. Tests in `tests/work/test_advance.py`. The opening text of `tcw/work/gates.py` says when the gate runs.
3. **The record.** `docs/capabilities/work/advance-a-work-item/description.md`, by the `capabilities-create` procedure.
4. **The whole suite**, as CI runs it, with bare `pytest`.

## Documentation Sync

- `docs/guide/work.md` and `docs/guide/taxonomy-and-capabilities.md`: both say the gate runs on a move into the stage after `implement` (guide topic).
- `skills/configure/references/work.md`: its list of the checks before a move says the same.
- `docs/changelogs/upcoming/TCW-255-run-the-records-check-when-a-forced-move-leaves-implementation-past-the-next-stage.md` and `docs/release-notes/upcoming/TCW-255-run-the-records-check-when-a-forced-move-leaves-implementation-past-the-next-stage.md`.
- No other entry fires: no configuration key, example or project setup changes.

## Verification

By hand, the four scenarios of the QA plan with the checkout's own `tcw`.
