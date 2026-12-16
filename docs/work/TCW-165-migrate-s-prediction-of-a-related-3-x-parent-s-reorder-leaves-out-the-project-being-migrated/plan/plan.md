# Plan — Migrate's prediction of a related 3.x parent's reorder leaves out the project being migrated

Spec: [`../spec/spec.md`](../spec/spec.md) (revision 3.1).

> **Revision 3 (2026-12-15), after the spec review of revision 2.** The
> spec's Design 3 is now a check made over a second family read from the
> related project's folder, Design 2 keeps the active project's links in
> place until `plan_links` returns, Design 3d is kept as Design 3.5 with a
> test, and Design 3.6 puts the related project's own parents in as their
> own runs write them. Steps 6-10 are
> rewritten for that; Steps 1-3 and 5 (implement round 1) stay. Every
> fixture is built from the text in `../resources/spec-revision-3/fixtures.json`.
> Work on the branch as it stands; do not rebuild what round 1 built.
>
> **Revision 3.1 (2026-12-16), after the second spec review.** Step 7 is
> split so that criterion 15 is seen to fail before Design 3.6 is added;
> Design 3.6 takes `R`'s parents from the pair's `original` list; Step 9
> says how to run the measurement scripts without the patch; the order
> with TCW-166 now asks for criterion 10 to be run again on the merged
> code.

Order with other items: neither needs the other to build. TCW-166 also
edits `tcw/migrate/config.py` and `tcw/migrate/family.py`, and its placement
reads `family.predicted`, which this item fills in more places (spec,
Dependencies). Whichever of the two lands second has its review cover the
combined change **and re-runs Step 9 (criterion 10, with the Goal 3 byte
comparison) on the merged code**, with the merged base without TCW-165 as
`main`.

## Steps 1-3 and 5 — done in implement round 1

Tests for criteria 1-6 (`tests/migrate/test_migrate_extends.py`, after
`test_a_reorder_that_would_change_a_grandchild_s_load_order_is_not_written`),
`_Converter(family, withheld)`, `self.reordered`, `recheck`,
`_convert_settled`, `_related_3x_count`, and the changelog and release-note
entry files. Keep them; Steps 6-8 change `recheck`, `_convert_settled`,
`plan_links`, the criterion-5 test and the two entry files.

## Step 6 — Failing tests for the named families

In `tests/migrate/test_migrate_extends.py`, after the round-1 tests:

- A helper that builds a family from a dictionary in the form of one entry
  of `../resources/spec-revision-3/fixtures.json` (`files`: `{folder:
  text}`, `repos`, `premigrate`) under `tmp_path`: writes each folder's
  `tcw-config.yaml`, makes each folder under `repos` a git repository with
  the existing helpers, and migrates each folder under `premigrate` in
  order with `tcw migrate --no-jira`. Copy the text of each entry into the
  test module as a literal (the item folder is not read by the suite);
  do not use `gen.py`.
- A helper `_agrees(tcw, base, first, rest, validate)`: migrate `first`,
  take the order after `using depth-first order` in its D8 load-order line
  (None when there is none); migrate each of `rest` in order; run
  `tcw(["validate"], base/validate)` and take the order its load-order
  warning names (None when none); return both.
- `test_a_project_between_is_predicted_as_the_parents_own_run_would`
  (criterion 8), parametrized over `seed-86`, `seed-150`, `seed-175`,
  `seed-292`, `seed-356`, each with the one run `fixtures.json` lists: the
  two orders are equal.
- `test_a_far_project_is_checked_only_against_what_its_own_run_finds`
  (criterion 9), parametrized over the runs of `seed-293` (`ws`) and
  `seed-135` (`ws/c0`, `ws/c1`): the two orders are equal; for `seed-293`
  also, after `_plan_links_of(ws)`, `[l.id for l in family.predicted["n0"]]
  == ["n2", "n1"]`.
- `test_a_project_only_the_parents_own_walk_finds_is_checked`
  (criterion 12): `uc4-other-repo`, run in `other/a`; both orders are
  `n1, n2, n0, p, a`.
- `test_two_walks_that_share_a_project_below_check_only_the_parents_own`
  (criterion 13): `shared-below`, run in `other/a`; both orders are
  `n2, n1, n0, p, g, a`, and after planning `a`,
  `family.predicted["p"]` lists `n2` before `n0`.
- Widen the criterion-5 test: also plan `p` in `seed-293` and assert
  `"p" not in family.predicted`.
- `test_a_parent_is_read_as_its_own_run_writes_it` (criterion 15):
  `seed-s4-412`, run in `ws/c0`; both orders are `n2, n1, n0, p, c0`.
- `test_a_reorder_made_only_in_a_trial_is_not_checked` (criterion 14):
  `seed-s4-343`; wrap `_Converter.recheck` to collect what each call
  returns; planning `ws/c0` calls it once and it returns an empty set; then
  the run (with `rest`) agrees with `tcw validate`.

Run them against the branch as it is (revision 1): `seed-150`, `seed-293`
and `shared-below` must fail; `uc4-other-repo` passes on revision 1 (it
withheld for the wrong reason, the active project) and fails on `main`
(check by swapping in `main`'s `tcw/migrate/config.py`, as review round 1
did); the widened criterion-5 assertion fails; the criterion-14 test
fails (two calls); the criterion-15 test fails (it passes on `main`). Record which others fail. If
one passes where the spec says it fails, say so in the implement round
rather than dropping it.

## Step 7 — The re-check asks `R`'s own run

`tcw/migrate/config.py`, `_Converter` (spec Design 3). The measured
experiment is `../resources/spec-revision-3/patchE.py`; build the same
thing in the source, as measured with `FIX5=1`, `E3D=1` and `ANC=own`,
without its measurement hooks (`TRIALSTAT`, `_origin`, `_depth`) and
without the `ANC=1` branch, which was a measured dead end. Build it in two
parts, so that criterion 15's test is seen to fail for the reason the spec
gives before the part that fixes it exists:

**Step 7a — Design 3.1-3.5.**

- `_fails_in_own_run(self, project_id, original, reordered, active_links)
  -> bool`: `member = self.family.quiet(project_id)`;
  `other = read_family(member.folder, project_id, member.raw)`;
  `other._walk_to("\0")`; `own = _Converter(other)`;
  `own.converting.add(project_id)`; when `other.placed.get(active)` is
  placed `here`, `other.predicted[active] = list(active_links)`; for each
  `(qid, graph)` in `own._below_graphs(project_id, original)`, compare the
  load order with `graph` against the load order with `project_id`'s links
  replaced by `reordered`, with `frozenset(own.absent)` as missing; True on
  the first difference. Import `read_family` inside the method, as
  `plan.py` does.
- `recheck(self, active_links)`: the set of `pid` in a copy of
  `self.reordered` for which `_fails_in_own_run` is true. It no longer puts
  anything into `self.memo` and no longer pops anything. Rewrite its
  docstring: which projects (those `R`'s own walk places), with which links
  (a fresh converter over `R`'s family, the active project's as written),
  and why (it is `R`'s own run's question), naming what it does not model
  (spec, safety paragraph).
- `_below_graphs` (spec Design 3.5): save `self.reordered` with the memo
  and restore it in the same `finally`, and say so in its docstring;
  rewrite its sentence about `recheck`, which no longer checks "once they
  are" in this family. `recheck` walks a copy of `self.reordered`.

Done when: Step 6's tests pass except criterion 15's (and criterion 5's
widened assertion, which waits for Step 8), the round-1 tests in the file
still pass, and `tests/migrate/` passes. **Criterion 15's test must fail
here**, with the run reporting `n1, n2, n0, p, c0` where `tcw validate`
names `n2, n1, n0, p, c0` (spec, cause D); record that in the implement
round. If it passes, stop and report it: the spec's account of cause D
would then be wrong.

**Step 7b — Design 3.6.**

- Before the comparison in `_fails_in_own_run`: for each link of the
  pair's `original` list (`R`'s parents as converted, `extends` parents
  included), other than the active project, with `m = other.quiet(id)`
  not None, set `other.predicted[id] = self._written(m, active,
  active_links, cache)`. Not `member.relations()`: that misses a parent
  added by E3 or E4, and keeps one dropped by Design 6.1 (spec Design 3.6).
  `_written` returns, for a migrated `m`, its file's parent links (as
  `links_of` reads them); for a 3.x `m`, the parents of
  `_Converter(f).convert(f.active)` where `f = read_family(m.folder, m.id,
  m.raw)` walked in full, with the active project's links put in when `f`
  places it here, and with `_written` of each project `m`'s own file names
  under a `parent` or `upstream` entry or in an `extends` entry, less a
  `parent` entry Design 6.1 drops (`_extends_listed_child`), put into
  `f.predicted` first; cached by ID in `cache` (a dict made once per
  `recheck` call), with an empty list stored before the conversion so
  that a loop reads as no parents.

Done when: criterion 15's test passes, every other Step 6 test still
passes (criterion 5 waits for Step 8), and `tests/migrate/` passes.

## Step 8 — The active project's links stay in place (spec Design 2)

- `_convert_settled`: when the returned round has no blockers, store
  `family.predicted[family.active.id] = list(out.relations.parents)`
  before returning.
- `plan_links`: wrap everything after `_convert_settled` in `try:` /
  `finally: family.predicted.pop(family.active.id, None)`.
- Update both docstrings. Done when the widened criterion-5 test passes
  and `tests/migrate/` passes.

## Step 9 — Recorded measurement (criteria 10 and 11)

Use the scripts in `../resources/spec-revision-3/` (README there), with the
real code in place of the patch, and `maintree` rebuilt as the README says
from the worktree with `main`'s `tcw/migrate/config.py`. **Copy the
scripts to a scratch folder first and edit the copies**: `dry.py` and
`withheld.py` always set `PATCH=patchE.py` (and `FIX5`, `E3D`, `ANC`) for
the new code's run, so running them unchanged measures the patch, not the
source. In the copies, remove that `PATCH` setting and those variables, and
replace the paths written at the top of each script (`W`, `R`, `PY`, the
`r3/` folder) with the scratch folder, the worktree and its
`.venv/bin/python`. `run.py` writes its output file after changing into
each job's folder, so every output path given to it must be absolute. For
the same reason `runall.sh`'s and `both.sh`'s variants must run with no
`PATCH` set.

1. `build.py` the three family sets (`families-400.json` with `OFF=1000`,
   `families-g3.json` with `OFF=20000`, `families-s4.json` with
   `OFF=30000`).
2. `dry.py` on each: the Goal-3 count (one-round runs identical to
   `main`'s), the rounds, and the list of runs that withheld anything.
3. `runall.sh` (the 2,522 pairs of the first set) for the new code and for
   `main`, and `e2e.py` on the pairs of the other two sets where the new
   code withheld anything, for both. For the 2,522 pairs use `e2e2.py`
   and `run2.py` from `../resources/spec-revision-3.1/` in place of
   `e2e.py` and `run.py` (same arguments; they also record a digest of
   every file of the family after the first run and after the last), and
   compare with its `trees.py` (criterion 10.4).
4. Record in the implement round: the counts of criterion 10.1-10.4, set by
   set, beside the spec's measured numbers. If a pair other than
   `seed-s4-571` run in `ws/c0/gc` agrees with `main` and not with the new
   code, a one-round run differs from `main`, or a pair that withdraws
   nothing leaves different files from `main`'s, stop and report it rather
   than adjusting the check.

For criterion 11: if any run takes three rounds, build its family as a test
asserting the run agrees with `tcw validate` after migration. If none does,
record the three sets' sizes and shapes and the most rounds seen, and why a
family needing two withdrawals is hard to reach with this shape (a
withdrawal must change the active project's own reorder, which must in turn
change another related project's check).

## Step 10 — Documentation Sync (was Step 5, revised)

Invoke the `documentation-sync` skill. Entries expected to fire:

- `docs/changelogs/upcoming/TCW-165-....md` (Any-Code-Change): revise the
  `## Fixed` entry: `recheck` now asks each related project's own run, by a
  converter over a family read from that project's folder
  (`_fails_in_own_run`), with the active project's links put in and that
  project's own parents as their own runs write them (`_written`); the
  active project's links stay in the predictions until `plan_links`
  returns, so it is not converted again.
- `docs/release-notes/upcoming/TCW-165-....md` (Public-API): replace the
  claim that the reported order "is now the one TCW 4 uses once the rest of
  the family is migrated" with what spec Design 7 allows: the reported order
  now accounts for the project being migrated, and for each related 3.x
  project's own migration as that migration will see the family, so it
  matches TCW 4 in more families; it does not say "always".
- Not expected to fire: the migration guide (spec Design 7: its D8 section
  describes the active project's own reorder, which is unchanged; confirm
  with `grep -n "D8" docs/upgrading/migration-guide-3.X-to-4.0.0.md`),
  README, CONTRIBUTING, skills, configure references, examples, use cases.

## Verification

Run the QA plan's scenarios 1-4 against the built `tcw` (`.venv/bin/tcw`),
and the full suite with bare `pytest` as CI runs it.
