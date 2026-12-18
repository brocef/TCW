# Implement round 1 — Allow the Skill tool in eval runs so stage skills load again

## What was done

1. **Tests first**, in `tests/test_eval_runner.py`.
2. `skill_rules` in `evals/run_evals.py` gives one `Skill(tcw:<name>)` rule for each skill that ships, from the one listing in `evals/coverage.py`.
3. `AGENTS.md`, which says what the sandbox allows, and the changelog.

## Checks

On the branch `fix/small-backlog`, which holds TCW-21, 160, 240 and 208:

- Bare `pytest`: `10226 passed, 199 skipped`, none failed, at `82ad53026`, which holds all twelve items of this batch. The files were split over eight `pytest` commands run at the same time.
- `tcw validate`: 0 errors, 0 warnings. The QA plan by hand: passed. No paid run was made.

## What the plan or the spec got wrong

- The first version listed the skill folders itself, which the test that forbids new folder listings refuses. The review found it, before the whole suite was run on this change. It now uses the listing that was there.

## Autonomous decisions

- **Moving the item out of `request`.** Brian, on 2026-12-18: "Work autonomously on the backlog". Nearly every open item was at `request`, so the sentence can only mean moving them on.
- **No paid eval run.** It would spend Brian's money. The next one should show no refused Skill call in case A8.
