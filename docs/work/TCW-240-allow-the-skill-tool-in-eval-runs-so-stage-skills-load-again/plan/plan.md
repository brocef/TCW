# Plan — Allow the Skill tool in eval runs, so stage skills load again

Implements `../spec/spec.md`.

## Step 1 — The rules

Change `test_the_run_settings_turn_the_sandbox_on_and_allow_nothing_by_rule` in `tests/test_eval_runner.py` first, and add one for the skills the cases name. Then `skill_rules` and `run_settings` in `evals/run_evals.py`.

## Documentation Sync

- `AGENTS.md`: the paragraph on the sandbox says that no allow rules are added.
- `docs/changelogs/upcoming/`: one entry. No release note: no user of TCW sees this.

## Verification

The tests, a dry run, and a comment that says what the next paid run should show.
