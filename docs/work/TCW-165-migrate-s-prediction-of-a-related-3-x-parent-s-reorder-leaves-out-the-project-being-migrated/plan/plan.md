# Plan — Migrate's prediction of a related 3.x parent's reorder leaves out the project being migrated

Spec: [`../spec/spec.md`](../spec/spec.md) (revision 2).

> **Revision 2 (2026-12-15), after review round 1.** Implement round 1 built
> revision 1's Steps 1-3 and 5 (commit `ddc4d360`); they stay. This
> revision adds Steps 6-9 for spec revision 2 (Design 3a, 3b, 3d, 7 and
> criteria 8-11) and turns the old Step 4 into Step 9. Work on the branch
> as it stands; do not rebuild what round 1 built.

Order with other items: none required. TCW-166 also edits
`tcw/migrate/config.py` and `tcw/migrate/family.py`; review the combined
change of whichever lands second.

## Steps 1-3 and 5 — done in implement round 1

Tests for criteria 1-6 (`tests/migrate/test_migrate_extends.py`, after
`test_a_reorder_that_would_change_a_grandchild_s_load_order_is_not_written`),
`_Converter(family, withheld)`, `self.reordered`, `recheck`,
`_convert_settled`, `_related_3x_count`, and the changelog and release-note
entry files. Keep them; Steps 6-8 change `recheck`, `_below_graphs` and the
two entry files.

## Step 6 — Failing tests for the families of review round 1

In `tests/migrate/test_migrate_extends.py`, after the round-1 tests:

- A helper that builds a family from a dictionary `{relative folder: file
  text}` under `tmp_path`, using the existing `project(..., git=True)` for
  each far project and for `ws` (the generator makes those repositories),
  and plain `project(...)` for `ws/c0`, `ws/c1`, `ws/c0/gc`; then migrates
  the already-migrated far projects, highest number first, from their 3.x
  text (rather than writing their 4.0 files by hand, so that the fixture is
  what TCW makes). Take each family's 3.x text from
  `../review/round-1-evidence/families/<seed>/` (for a far project shown
  there in 4.0 form, write its 3.x form: `id` and `projects: upstream:` with
  the same parents in the same order) or rebuild it with
  `../review/round-1-evidence/gen.py <seed> <dir>`; seed 292 only with
  `gen.py` (its premigrated far project: `far/n2`).
- A helper `_agrees(tcw, base, first, rest)`: `migrate(tcw, base/first)`,
  take the order after `using depth-first order` in its D8 load-order line
  (None when there is none); migrate each of `rest` in order; run
  `tcw(["validate"], base/first)` and take the order its load-order warning
  names (None when none); return both.
- `test_a_project_between_is_predicted_as_the_parents_own_run_would`
  (criterion 8), parametrized over seeds 86, 150, 175, 292 and 356, run in
  `ws/c0/gc`, rest parents first (far 3.x projects highest number first,
  then `ws`, `ws/c0`, `ws/c1`): the two orders are equal.
- `test_a_far_project_is_checked_only_against_what_its_own_run_finds`
  (criterion 9), parametrized over (293, `ws`), (135, `ws/c0`),
  (135, `ws/c1`): the two orders are equal; for 293 also
  `_plan_links_of(ws)` leaves `[l.id for l in family.predicted["n0"]] ==
  ["n2", "n1"]`.

Run them against the branch as it is (revision 1): seeds 150 and 293 must
fail (the spec says so); record which others fail. If one of them passes on
revision 1, say so in the implement round rather than dropping it.

## Step 7 — Re-check with `R`'s own walk and `R`'s own predictions

`tcw/migrate/config.py`, `_Converter`:

- `_own_walk(self, project_id) -> frozenset[str]` (spec Design 3a): the IDs
  a family walk started from `project_id` places and finds on this machine.
  `member = self.family.quiet(project_id)`;
  `other = read_family(member.folder, project_id, member.raw)`;
  `other._walk_to("\0")`; return the IDs in `other.placed` whose placement
  is `here`, together with `project_id`. Cache it per converter in a dict
  (it depends only on files). It never touches `self.family`.
- `recheck` (spec Design 3b-3c): for each `pid, (original, reordered)` in a
  copy of `self.reordered`:
  - `saved = dict(self.memo)`; clear the memo, then set
    `self.memo[active] = list(active_links)` (every other project, 3.x or
    migrated, is found again by `links_of`: a migrated one from its file, a
    3.x one converted again, with `pid`'s original list in force because
    `_below_graphs` sets it);
  - `reach = self._own_walk(pid)`;
  - for each `(qid, graph)` in `self._below_graphs(pid, original)` with
    `qid in reach`: compare as now; collect `pid` on the first difference;
  - in a `finally`, restore the memo to `saved` (which does not hold the
    active project's entry, so the existing `pop` of it is kept).
  Update the docstring: which projects, with which links, and why
  (`R`'s own run asks this question).
- `_below_graphs`: also save `self.reordered` with the memo and restore it
  in the same `finally` (spec Design 3d), and say so in its docstring.
  Check that `recheck` still walks its copy, since `_below_graphs` now
  restores the dictionary it walks.
- `_keep_every_order`'s first call of `_below_graphs` is **not** filtered
  by `_own_walk` (spec Non-goals, seed 395).

Done when: Step 6's tests pass, the round-1 tests in the file still pass,
and `tests/migrate/` passes.

## Step 8 — No regression on the reviewer's families (criterion 10)

Adapt `../review/round-1-evidence/e2e.py` and `run.py` so that they take
their paths as arguments (they now name the reviewer's scratch folders),
build the families with `gen.py`, and compare the new code with `main`'s
(a copy of the tree with `main`'s `tcw/migrate/config.py`, as the reviewer
did) over the 79 (seed, project) pairs of review round 1, migrating the
rest parents first. Keep the adapted scripts in
`review/round-1-evidence/` beside the originals, or in a `resources/`
folder of the item. Record in the implement round: how many pairs agree
with each, and that no pair agreeing with `main` disagrees with the new
code; if one does, stop and report it rather than adjusting the test.

## Step 9 — A second withdrawal (criterion 11; was Step 4)

Run a search like the one the spec records (random families from `gen.py`
with a seed offset and a larger share of 3.x projects, every 3.x project
dry-run, counting rounds through a wrapper around `recheck`). If a run
needs three rounds, build its family as a test asserting the run agrees with
`tcw validate` after migration. If none is found in an hour, record in the
implement round how many families and runs were tried, their shape, and the
most rounds seen, and why a family needing two withdrawals is hard to reach
with this shape (a withdrawal must change the active project's own reorder,
which must in turn change another related project's check).

## Step 10 — Documentation Sync (was Step 5, revised)

Invoke the `documentation-sync` skill. Entries expected to fire:

- `docs/changelogs/upcoming/TCW-165-....md` (Any-Code-Change): revise the
  `## Fixed` entry to name `_own_walk`, the re-prediction in `recheck`, and
  the forgetting of trial reorders.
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

Run the QA plan's scenarios 1-3 against the built `tcw` (`.venv/bin/tcw`),
and the full suite with bare `pytest` as CI runs it.
