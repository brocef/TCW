# Spec — Fix three weak or load-sensitive tests the TCW-76 review found

## Capability changes

None. Only a test changes; the other two findings need no change (below).

## Problem

The request names three findings from TCW-76's review round 1
(`docs/work/TCW-76-migration-guide-from-2-x-to-3-0-0-and-migrate-the-tcw-repository-first/review/round-1.md:156-158`).
Each was checked against the tree at `4d0d4ca54`.

### 1. The template-binding check is too loose — still true

`test_plan_binds_no_spec_template` (`tests/test_repo_lifecycle.py:118-123`)
asserts that *some* stage, procedure or hook binds one of the two spec
outlines (`TEMPLATES`, `tests/test_repo_lifecycle.py:27-28`), and that the
`plan` stage does not. The outlines are bound in `.tcw/tcw-config.yaml:143-150`
to the `spec` stage's prompt: `spec-bug.md` when the item is tagged `bug`,
`spec.md` when it is not. Moving either binding to `implement`, or dropping
its `when` condition so both outlines print for every item, would still pass.

### 2. The `jira_project` fixture errors in a mixed order — no longer reproduces

The original record is in
`docs/development/history/tcw-3.0-migration-log.md:1403-1412`: with the files
named in a mixed order, 52 errors `fixture 'jira_project' not found`; the
smallest case given is
`tests/work/jira/test_jira_guards.py tests/work/test_no_2x_names.py tests/work/jira/test_jira_drift.py`.

Today, with pytest 9.2.0 (the version `pip install -e '.[dev]'` installs):

```sh
pytest -q -p no:cacheprovider tests/work/jira/test_jira_guards.py tests/work/test_no_2x_names.py tests/work/jira/test_jira_drift.py
# 112 passed
```

and all 26 files that use `jira_project`
(`grep -rln jira_project tests/ --include='test_*.py'`), run in three
shuffled file orders (seeds 1, 2, 3): 622 passed, 1 skipped each time.
`pytest` 8 changed how it collects directories (each directory is collected
by one `Dir` node, whose `conftest.py` applies to every file under it however
the files are named), which is the likely reason; this is an assumption, not
checked against pytest's history.

### 3. `scripts/check_versions.sh`'s counted deadline — already fixed

TCW-234 (commits `d22458cd6` and `bc55a4c5f`, both on `main`) replaced the
30 rounds of `sleep 0.1` with a deadline measured by bash's `SECONDS`:
`deadline=$((SECONDS + 4))   # whole seconds: at least 3, at most 4`
(`scripts/check_versions.sh:48`). A busy machine now makes each round slower
but no longer stretches the deadline: it ends within one round of 4 seconds.
The hanging-CLI test allows 5 seconds (`tests/test_check_versions.py:189`)
for at most 4 s, the 0.2 s between TERM and KILL, and one `sleep 0.1`.

## Goals

1. The template-binding test fails when either spec outline is bound
   anywhere but the `spec` stage's prompt, or with any condition but the one
   it has today.
2. Findings 2 and 3 are recorded as checked, with the commands, so nobody
   looks for them again.

## Non-goals

- Running the suite in a random order in CI. TCW-215 adds a guard for the
  one order problem found today.
- `test_a_slow_cli_still_answers_in_time`
  (`tests/test_check_versions.py:192-199`): its stub answers after 2.6 s
  against a deadline of at least 3 s, a 0.4 s margin chosen on purpose so
  that a deadline that could end after 2 s is caught. Widening it would
  weaken the test; it has not failed.
- Any change to `scripts/check_versions.sh`.

## Design

Replace `test_plan_binds_no_spec_template` with a test that collects every
binding of each outline (stage or procedure, role, and condition) and asserts
the list is exactly one entry: for `spec.md`, the `spec` stage's prompt with
`when` excluding the tag `bug`; for `spec-bug.md`, the `spec` stage's prompt
with `when` requiring it. The plan stage's assertion is then implied, and
kept only as the test's name changes to say what it now checks.

## Abstraction litmus test

No new operation; a test of this repository's own configuration.

## Use cases

None: no command, file format or output changes. Checklist questions 1-9 do
not apply for that reason; 10: the test reads this repository's real
configuration, which is the setup it claims.

## Acceptance criteria

1. The new test passes on the configuration as it is.
2. Each of these edits to `.tcw/tcw-config.yaml` makes it fail (checked by
   hand once, each reverted, and recorded in the implement round): moving
   the `spec.md` binding to `implement`; removing the `when` from
   `spec-bug.md`; adding a third binding of `spec.md` to `plan`.
3. The two commands in Problem 2 are run again at implement and their counts
   recorded.
4. `pytest -q tests/test_check_versions.py` passes while the machine is
   loaded (one busy process per core, 18 on the machine used; amended at
   implement from "four", which left 14 of 18 cores idle),
   recorded in the implement round.
5. The full suite, run as CI runs it, passes.

## Risks

- The new test is tied to today's two outlines and their conditions. A
  change to how outlines are chosen has to change it too — which is the
  point of a test of the binding.
