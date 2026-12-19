# Implement round 1 — Warn when a stage's instructions near Claude Code's inline output limit

## What was done

On the branch `fix/batch-c`.

- `tcw work stage prompt` writes one line to standard error before a text of more than 28,000 characters.

## Test result

The full suite on the merged commit 0cb8dd4f6, on macOS: 11,123 passed, 201 skipped, none failed, on Python 3.12.13 and on 3.14.6.

Three lines of the change were broken in turn, and a test fails for each.

## What the plan or the spec got wrong

The paragraph of the two stage skills that the request quotes was already gone (TCW-228).

## Records

Changed: `work/run-a-lifecycle-stage`. As declared.

## Rejections answered

None.

## Autonomous decisions

- The item was moved out of request on Brian's word of 2026-12-18, "Work autonomously on the backlog".
- The limits of the other harnesses were read, as the ticket asks: Codex shows 10,000 tokens, and Pi 50 KB or 2,000 lines. Claude Code's is the lowest, so one line serves all three.
- The number is fixed. `tcw` does not know which harness runs it, or what the person set there.
