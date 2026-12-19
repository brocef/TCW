# Implement round 1 — Add a skill that brings capabilities and taxonomy records in step with a branch's code and tickets, without a work item

## What was done

On the branch `fix/TCW-205`.

- The skill `extras-sync-records`: it compares a change, its tickets and the records, shows one table of what it would change, asks about what is unclear or contradictory, and writes what the person approves. With `check` it only reports.
- Only a person can start it: `disable-model-invocation` for Claude Code and Pi, and `agents/openai.yaml` for Codex.
- The `capabilities` and `taxonomy` skills point to it. The guide has a section on records without a work item, and `docs/development/use-cases.md` has the situation S-13.
- Three trials in scratch projects showed where an agent had to guess, and the text was corrected after them: the group for a record that says the old thing, reading the project's wording instructions before proposing, the one other line, and a point that only a question settles.

## Test result

11,445 tests pass and 201 are skipped on Python 3.14 and on 3.12, on the four items merged together (TCW-193, TCW-205, TCW-137, TCW-264).

## What the plan or the spec got wrong

The plan's four groups did not fit a record that says the old thing. The trials showed it.

## Records

New: the capability `skills/extras-sync-records` and the Feature `extras-sync-records-skill`. `capabilities.yaml` declares both.

## Rejections answered

None.

## Autonomous decisions

- The item was moved out of request on Brian's word of 2026-12-18, "Work autonomously on the backlog".
- One skill with a `check` form, not two skills.
- Only a person starts it, since it may write many records.
- No new configuration key, and its text cannot be replaced by a project. The wording rules come from the project's own `capabilities-create` and `taxonomy-create` procedures.
- It leaves the code alone, also when the answer is that the code is wrong.
