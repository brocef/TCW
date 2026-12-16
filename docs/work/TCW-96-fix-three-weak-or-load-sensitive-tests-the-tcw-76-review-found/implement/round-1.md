# Implement round 1

Done on branch `fix/TCW-215` in the worktree `TCW-wt-tests`, with TCW-215 and
TCW-214, in commit `31e56c93c`.

## What was done

1. **Finding 1, plan step 1.** `test_plan_binds_no_spec_template` was
   replaced by `test_each_spec_outline_is_bound_once_to_the_spec_prompt`
   in `tests/test_repo_lifecycle.py`, with a helper `_bound_where`
   returning every `(stage or procedure, role, when)` an outline is bound
   at. It passes on the configuration as it is. Each of spec criterion 2's
   edits to `.tcw/tcw-config.yaml` was made, run, and reverted
   (`git status .tcw/` clean afterwards):
   - `spec.md` moved to `implement`'s prompt: fails,
     `assert [('implement'…)] == [('spec', 'pr…)]`;
   - the `when` removed from `spec-bug.md`: fails,
     `assert [('spec', 'prompt', None)] == [('spec', 'pr…not_tags=()))]`;
   - a second binding of `spec.md` added to `plan`: fails,
     `assert [('spec', 'pr…rompt', None)] == …`.
2. **Finding 2, plan step 2.** Still does not reproduce:
   - `pytest -q -p no:cacheprovider tests/work/jira/test_jira_guards.py tests/work/test_no_2x_names.py tests/work/jira/test_jira_drift.py`:
     112 passed;
   - the 26 files that use `jira_project`, in seed 1's shuffled order:
     622 passed, 1 skipped.
3. **Finding 3, plan step 2.** `scripts/check_versions.sh` unchanged.
   `pytest -q tests/test_check_versions.py` with every core busy (18
   `yes > /dev/null` processes on this 18-core machine): 41 passed in
   13.49 s; with 4 busy: 41 passed.
4. **Documentation Sync.** `docs/changelogs/upcoming/TCW-96-….md`
   (`## Internal`). No other entry fires.

## Test results (run just now)

- `tests/test_repo_lifecycle.py`: 25 passed.
- Full suite as CI runs it, at `31e56c93c`: **9995 passed, 139 skipped**.

## What the plan or spec got wrong

- Spec criterion 4 asked for four busy processes. On an 18-core machine
  that leaves most cores idle and proves little; the run used one per core,
  and the criterion was amended to say so.

## Records changed

None.

## Rejections answered

None; this is the first round.
