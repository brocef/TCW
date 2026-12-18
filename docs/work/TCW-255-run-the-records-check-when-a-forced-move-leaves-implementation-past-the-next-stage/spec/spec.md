# Spec — Run the records check when a forced move leaves implementation past the next stage

## Capability changes

Changed: `tcw.capabilities/work/advance-a-work-item`, which will say that the records check runs on any move that takes an item past the implementation, and not only on the move into the next stage.

## Reproduction

Run on 2026-12-18 with the `tcw` of `main` at `cd9f2478d`, on items at `implement` whose `capabilities.yaml` holds `changed: [pay]`, an entry the records check refuses.

1. `tcw work advance <item> --force --to review --reason why` prints `forced past: records gate: …`, and the comment on the item lists it.
2. The same with `--to qa` prints and records nothing about the records.
3. The same with `--to completed` names the completion gate only.
4. An item discarded from `implement` and then moved with `--to qa --reason again`, with no `--force`, arrives at `qa`. Nothing is said about the records.

## Problem

`gates_for` (`tcw/work/model.py:453`) adds the records gate only when the target is `records_gate_stage`, the stage after the implementation. It is not told where the item comes from. So a move that passes over that stage passes over the check, though the record `work/advance-a-work-item` says "A forced move still runs every check, and records the reason and every check it went past".

`advance` uses the same comparison (`tcw/work/advance.py:331`) to name the declared changes it could not compare, so those are not named either.

Reopening a discarded item needs a reason and no `--force` (`_check_direction`, the `TERMINAL` row), so case 4 goes past the check with nothing recorded.

## Goals

- No item gets past the implementation without its declared records being checked, or the trace saying that the check failed and was forced.

## Non-goals

- The `pre` hooks of a stage that is passed over. They belong to arriving at that stage, and a project may bind anything to them.
- Whether an implementation round exists (TCW-187).
- A move made by hand in Jira, which runs no check. `tcw validate --remote` reports the records there.

## Design

The records gate belongs to crossing a line, the one between the implementation and the stage after it. `gates_for(current, target, enabled)` gives it to:

- a move into the stage after the implementation, from anywhere, as today;
- a move to a stage later than that one, `completed` included, from a stage before the line, from `discarded`, or from no stage. For the last two it is not known whether the check was ever made.

It does not apply to a move to `discarded`, to a move that stays before the line, or to one that starts after it, such as `qa` to `completed` or `completed` to `qa`, since the item passed the check on its way there.

`advance` asks the same function whether to name what was not compared. The gate fails as it does today: refused without `--force`, and with it named on standard error and in the comment.

## Abstraction litmus test

No new operation. The rule compares two stages in the stage table, which both backends share.

## Use cases

- **S-1 and S-6 (who decides; unattended runs):** a person who reads the trace of a forced move now sees that the records were not right.
- **S-3 (which backend):** the same in both. In Jira, `qa` is a stage the ticket keeps, and the move there by `tcw` runs the check.
- Others: none. The check itself does not change.

## Acceptance criteria

With an item whose declaration the records check refuses, and all stages enabled:

1. From `implement`, `--force --to qa` and `--force --to completed` move it, print `forced past: records gate`, and list the records gate in the comment. The second also names the completion gate.
2. From `plan`, and from an item with no stage, `--force --to qa` does the same.
3. From `discarded`, `--to qa --reason …` without `--force` is refused with exit 3 and changes nothing.
4. From `qa` to `completed`, and from `completed` back to `qa`, the records gate does not run.
5. A move to `discarded` runs no records gate.
6. With `review` disabled, the line lies before `qa`; with `review` and `qa` disabled, before `completed`.
7. A forced move from `implement` to `qa` names the declared changes it could not compare.
8. `--dry-run` of the moves in 1 and 3 says the same and changes nothing.

## Risks

- Reopening a discarded item straight to `qa` or `completed` can now be refused where it was not. The message names the records, and `--force` is the way on.
