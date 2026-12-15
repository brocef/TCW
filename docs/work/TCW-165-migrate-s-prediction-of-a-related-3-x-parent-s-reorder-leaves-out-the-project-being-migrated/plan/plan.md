# Plan — Migrate's prediction of a related 3.x parent's reorder leaves out the project being migrated

Spec: [`../spec/spec.md`](../spec/spec.md).

Order with other items: none required. TCW-166 also edits
`tcw/migrate/config.py`; review the combined change of whichever lands
second.

## Step 1 — Failing tests

In `tests/migrate/test_migrate_extends.py`, after
`test_a_reorder_that_would_change_a_grandchild_s_load_order_is_not_written`
(`:306`):

- `_reorder_family(tmp_path, g_upstream: bool)`: builds the spec's
  Reproduction (`n1`, `n2`, `n0` migrated; `p` at `ws`, `g` at `ws/g`, both
  3.x, `git=True`), with `g`'s `upstream: n2` only when `g_upstream`.
  Returns `(p, g)`.
- `test_a_related_parents_reorder_that_would_change_the_migrated_projects_order_is_not_predicted`
  — criterion 1: `migrate(tcw, g)`; its single D8 line contains
  `using depth-first order n1, n2, n0, p, g`. Then criterion 2:
  `migrate(tcw, p)`; `tcw(["validate"], g)` has a line containing
  `using depth-first order n1, n2, n0, p, g`.
- `test_the_active_project_is_not_left_among_the_predictions` — criterion 5:
  after `_links(read_project(g), mapping)` on the reproduction's family,
  `"g" not in family.predicted` and `family.predicted.get("p")` is absent or
  keeps `n0` before `n2`.
- `test_the_reorder_loop_stops_at_its_limit` — criterion 6: patch
  `_Converter.recheck` to return `{"p"}` every time; planning `g` raises the
  `RuntimeError` naming the limit, after exactly (related 3.x + 1) rounds
  (count calls to the patched method).
- `test_a_related_parents_reorder_that_changes_nothing_below_is_still_predicted`
  — criterion 4, at the planning level, since the effect is not visible in
  `g`'s output when nothing changes: build the family with
  `g_upstream=False`, then call `tcw.migrate.plan._links(read_project(g),
  mapping)` (`tcw/migrate/plan.py:470-484`, which returns
  `(links, family)`; `mapping` is `yaml.safe_load` of `g`'s
  `tcw-config.yaml`), and assert
  `[l.id for l in family.predicted["p"]] == ["n2", "n0"]`.

Run on `main`: the first fails (its D8 says `n2, n1, n0, p, g`); the
criterion-5 test fails if `p`'s reorder is predicted; the limit test fails
(there is no loop); the last passes and guards criterion 4.

## Step 2 — Record each kept reorder, and allow a reorder to be withheld

`tcw/migrate/config.py`, `_Converter` (`:790-…`):

- `__init__(self, family, withheld: frozenset[str] = frozenset())`: keep
  `self.withheld = withheld`, and
  `self.reordered: dict[str, tuple[list[Link], list[Link]]] = {}`
  (project ID → its parents as converted, and as reordered).
- `_keep_every_order` (`:940-952`): return at once when
  `project_id in self.withheld`. When it does reorder and
  `project_id != self.family.active.id`, store
  `self.reordered[project_id] = (list(relations.parents), reordered)`, where
  `reordered` is the new list, before the assignment at `:952`.
- Extend `_below_graphs`'s docstring: the projects in `converting` are left
  out here and checked again by `recheck` (Step 3).

Done when: the suite passes unchanged (nothing is withheld yet).

## Step 3 — Check again after the active project is converted

`tcw/migrate/config.py`:

- `_Converter.recheck(self, active_links: list[Link]) -> set[str]` (spec
  Design 2-3): with `self.converting` empty, set
  `self.memo[active_id] = list(active_links)`; then, for each
  `pid, (original, reordered)` in `self.reordered`, get
  `below = self._below_graphs(pid, original)` and, for each `(qid, graph)`
  in it, compare `load_order_of(qid, graph, missing=absent).ids` with
  `load_order_of(qid, {**graph, pid: _parent_links(reordered)}, missing=absent).ids`
  (the same comparison `order_keeping_values` makes at its end, made
  directly, since calling that helper again returns None when C3 already
  succeeds, `:1028`). Collect `pid` when any differs. In a `finally`,
  delete `self.memo[active_id]`. Return the collected IDs. Check that the
  graph form passed to `load_order_of` matches what `order_keeping_values`
  builds (`_parent_links` of each list); reuse one small helper for both if
  that keeps them from drifting.
- `plan_links` (`:1050-…`): replace
  `converter = _Converter(family); out = converter.convert(family.active)`
  with a loop:

  ```python
  saved = dict(family.predicted)
  withheld: frozenset[str] = frozenset()
  limit = _related_3x_count(family) + 1
  for _round in range(limit):
      converter = _Converter(family, withheld)   # fresh blockers, caches, pairs
      out = converter.convert(family.active)
      if out.relations.blockers:
          break
      failed = converter.recheck(out.relations.parents)
      if not failed:
          break
      withheld |= failed
      family.predicted.clear()
      family.predicted.update(saved)
  else:
      raise RuntimeError(f"tcw migrate: the reorder check did not settle after "
                         f"{limit} rounds (withdrawn: {sorted(withheld)}); "
                         f"please report this")
  ```

  `_related_3x_count(family)`: the number of 3.x projects other than the
  active one that the family has placed on this machine (read `Family` for
  the right attribute; `family.placed` and `quiet(pid).three_x`). Leave
  everything after the loop unchanged, so D8, D1, `ancestors` and `below`
  come from the last round. Note in a comment why the loop ends (a withdrawn
  project is never recorded again, so each failing round adds a new one; at
  most related 3.x + 1 rounds) and that there is no smaller bound.
- Check that `Family` keeps nothing else derived from predictions between
  rounds (its own caches should hold only what was read and placed from
  disk); if it does, reset that too at the start of each round.

Done when: every Step 1 test passes, and the full suite passes with bare
`pytest`, including `test_a_reorder_is_written_only_when_it_keeps_the_load_order`
and the rest of `tests/migrate/`.

## Step 4 — A second withdrawal, if one can be built

Try to build a family with two related 3.x parents in which withdrawing the
first changes the active project's own reorder so that the second must be
withdrawn too (spec, Risks). If one is found, add it as a test asserting the
final D8 matches `tcw validate` after migrating every project. If none can
be built in an hour, record in the review that the loop's second pass is
covered only by reasoning, and why.

## Step 5 — Documentation Sync

Invoke the `documentation-sync` skill. Entries expected to fire:

- `docs/changelogs/upcoming/TCW-165-migrate-s-prediction-of-a-related-3-x-parent-s-reorder-leaves-out-the-project-being-migrated.md`
  (Any-Code-Change): `## Fixed`, naming `_Converter.recheck` and the loop
  in `plan_links`.
- `docs/release-notes/upcoming/TCW-165-migrate-s-prediction-of-a-related-3-x-parent-s-reorder-leaves-out-the-project-being-migrated.md`
  (Public-API): in a family partway through migration, the load order
  `tcw migrate` reports is now the one TCW 4 uses afterwards.
- Not expected to fire: README, CONTRIBUTING, guides (the migration guide
  describes D8 without this detail; confirm with
  `grep -n "D8" docs/upgrading/migration-guide-3.X-to-4.0.0.md`), skills,
  configure references, examples, use cases (no setup changes behavior).

## Verification

Run the QA plan's first scenario against the built `tcw`. Nothing else is
beyond the tests.
