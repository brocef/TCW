# Plan — Fix three weak or load-sensitive tests the TCW-76 review found

All work in the worktree `/Users/brian/Projects/TCW-wt-tests`, branch
`fix/TCW-215` (shared with TCW-215 and TCW-214), using its own virtual
environment.

## Steps

1. **The binding test.**
   - Change `tests/test_repo_lifecycle.py`: replace
     `test_plan_binds_no_spec_template` with
     `test_each_spec_outline_is_bound_once_to_the_spec_prompt`. It collects
     every binding of each outline in `TEMPLATES` — from every stage's
     `prompt`, `pre` and `post` and every procedure — as
     `(stage or procedure, role, when)`, and asserts the list equals exactly:
     - `spec-bug.md`: `[("spec", "prompt", When(tags=("bug",), not_tags=()))]`
     - `spec.md`: `[("spec", "prompt", When(tags=(), not_tags=("bug",)))]`
     `_bindings` gains the binding's `when` (its three existing callers
     unpack three values, so a new helper is added instead of changing it).
   - Done when: the test passes, and each of spec criterion 2's three edits
     to `.tcw/tcw-config.yaml` makes it fail (each made by hand, run,
     reverted, and the failing line recorded in the implement round).

2. **Record findings 2 and 3.**
   - Rerun the two commands in the spec's Problem 2 and record the counts.
   - Run `pytest -q tests/test_check_versions.py` while four busy processes
     (`yes > /dev/null`) run, then stop them; record the result.
   - No file changes. Done when the implement round holds the commands and
     results.

3. **Documentation Sync** (one block, with the `documentation-sync` skill):
   - `docs/changelogs/upcoming/TCW-96-fix-three-weak-or-load-sensitive-tests-the-tcw-76-review-found.md`
     (**Any-Code-Change**, for the test): `## Internal`.
   - All other entries do not fire: no behavior, command, key or layout
     changes.

## Verification

- The full suite as CI runs it, once for the branch, at review.
