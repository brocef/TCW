# Implement round 1 — Tidy what TCW-74's reviews left for the eval harness

## What was done

On the branch `fix/batch-c`.

- Case B9 asks about the defect that its fixture has.
- `transcript_absent` fails on a transcript without text.
- Case A7 runs a control arm, graded by the same checks.
- When the runner cannot tell where the agent's `tcw` comes from, it says why. It follows the `#!/bin/sh` form of a console script.
- A test for a result that arrives out of order.

## Test result

The full suite on the merged commit 0cb8dd4f6, on macOS: 11,123 passed, 201 skipped, none failed, on Python 3.12.13 and on 3.14.6.

Each changed check was broken in turn, nine in all, and a test fails for each.

## What the plan or the spec got wrong

Nothing.

## Records

None declared, and none changed.

## Rejections answered

None.

## Autonomous decisions

- The item was moved out of request on Brian's word of 2026-12-18, "Work autonomously on the backlog".
- Running the evals under Codex is TCW-262, since it is much larger than the rest.
- A7's control is graded by the same checks and not by their opposite: an agent that records the person's decision without being told to does well, and should not fail.
- The harness was not run for real, since that costs money. What the changed prompt does to an agent is not known yet.
