# Implement round 1 — Refuse the move into review until the item has an implement round

## What was done

On the branch `fix/lookup-messages`, with six other items.

- `.tcw/hooks/require_artifact.py` reads the newest `round-<number>.md` when `tcw work path` prints a folder.
- `.tcw/tcw-config.yaml` binds it before `review`. `AGENTS.md` says so in its table.

New tests were run against the code before the change too, where the ones for this item fail.

## Test result

The full suite, on the merged code of all seventeen items that go out together: 10,643 passed, 201 skipped, none failed, on Python 3.14.6 and the same on 3.12.13.

## What the plan or the spec got wrong

The request and the first reading gave `scripts/` for the script's folder. It is `.tcw/hooks/` since TCW-196.

## Records

None changed, as the spec says.

## Rejections answered

None.

## Autonomous decisions

- The item was moved out of request on Brian's word of 2026-12-18, "Work autonomously on the backlog".
- The check is this repository's alone. Making TCW refuse the move for every project is a decision about the product, and was left to Brian.
