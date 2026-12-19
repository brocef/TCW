# Implement round 1 — Predict a related project's parent order from what its own run will see

## What was done

On the branch `fix/batch-f2`.

- `_keep_every_order` in `tcw/migrate/config.py` looks, for a related project, only at the projects that its own run places.

## Test result

The full suite on commit e03d2779e, whose code is what was merged, on macOS: 11,280 passed, 201 skipped, none failed, on Python 3.12.13 and on 3.14.6.

The test fails without the change.

## What the plan or the spec got wrong

The first test and the spec's first example proved nothing once TCW-211 was in: both came out right without the change. Both were replaced.

## Records

None declared, and none changed.

## Rejections answered

None.

## Autonomous decisions

- The item was moved out of request on Brian's word of 2026-12-18, "Work autonomously on the backlog".
