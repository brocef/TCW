# Implement round 1

This item changes TCW's own code, so it was worked in the worktree on branch
`fix/TCW-165` without driving the lifecycle through the `tcw` CLI; the lead
session moves the ticket.

## What was done

1. **Tests first** (plan Step 1), in `tests/migrate/test_migrate_extends.py`
   after `test_a_reorder_that_would_change_a_grandchild_s_load_order_is_not_written`,
   with two helpers: `_reorder_family_with` builds the spec's Reproduction
   (`n1`, `n2`, `n0` migrated; `p` at `ws` and `g` at `ws/g`, both 3.x),
   giving `g` its `upstream: n2` only when asked; `_plan_links_of` runs
   `tcw.migrate.plan._links` on a project and returns its links and family.
   - `test_a_related_parents_reorder_that_would_change_the_migrated_projects_order_is_not_predicted`
     (criteria 1-3): migrating `g` reports a D8 line naming
     `n1, n2, n0, p, g`; after migrating `p`, `p` keeps `n0` before `n2` and
     `tcw validate` in `g` names the same order. Failed before the fix: `g`'s
     D8 said `using depth-first order n2, n1, n0, p, g`.
   - `test_the_active_project_is_not_left_among_the_predictions`
     (criterion 5): after planning `g`, `family.predicted` has no entry for
     `g`, and its entry for `p` is absent or keeps `n0` before `n2`. Failed
     before: `family.predicted["p"]` was `['n2', 'n0']`.
   - `test_a_related_parents_reorder_that_changes_nothing_below_is_still_predicted`
     (criterion 4): with `g` naming only `p`, `p`'s reorder to `n2, n0` is
     still predicted. Passed before and after, as the plan expected; it was
     checked by breaking the code on purpose (making `recheck` withhold every
     recorded reorder turns it red).
   - `test_the_reorder_loop_stops_at_its_limit` (criterion 6): with
     `_Converter.recheck` patched to always report `p`, planning `g` raises
     the `RuntimeError` naming "did not settle after 2 rounds", after exactly
     two calls. Failed before: there was no loop, so nothing was raised.
2. **Record each kept reorder, and allow one to be withheld** (plan Step 2,
   `tcw/migrate/config.py`). `_Converter.__init__` takes `withheld` and keeps
   `self.reordered`. `_keep_every_order` returns at once for a withheld
   project, and records each related project's parents as converted and as
   reordered before applying the reorder (never the active project's).
   `_below_graphs`'s docstring now says the projects it leaves out are
   checked again by `recheck`.
3. **Check again after the active project is converted** (plan Step 3).
   `_Converter.recheck(active_links)` puts the active project's final links
   in the memo, then compares, for every recorded reorder and every project
   below it, the load order with the list as converted against the list as
   reordered, collecting each project whose reorder changes one; the memo
   entry is removed again in a `finally`. `plan_links` now calls the new
   `_convert_settled(family)`, which converts in rounds with a new
   `_Converter` each round, withholding what `recheck` reports and restoring
   the predictions before trying again; `_related_3x_count(family)` gives the
   round limit. Everything in `plan_links` after the conversion is unchanged,
   so D8, D1, ancestors and the projects below come from the last round.
4. **A second withdrawal** (plan Step 4) was **not attempted**. The loop's
   second and later rounds are covered only by the reasoning in the spec's
   Design 5 (each failing round withholds a project not withheld before, and
   a withheld project is never recorded again, so the loop ends within the
   related 3.x projects plus one) and by the patched limit test above, which
   drives the loop to its limit without a real family that needs it. A
   reviewer should treat a family with two related 3.x parents, where
   withdrawing one changes the active project's own reorder, as untested.
5. **Documentation** (plan Step 5): changelog and release-notes entry files
   under `docs/changelogs/upcoming/` and `docs/release-notes/upcoming/`. The
   migration guide's D8 section already states the rule this change makes
   true (every project below that is on this machine keeps its load order),
   so it was not edited. No capability record changes (`capabilities.yaml`
   says `changed: []`).
6. **By hand**: QA scenario 1 with the worktree's `.venv/bin/tcw`: `g`'s D8
   and, after migrating `p`, `tcw validate` in `g` both name
   `n1, n2, n0, p, g`.

## Test result

Whole suite, run once from the worktree root as CI runs it (bare `pytest`,
`PATH="$PWD/.venv/bin:$PATH" pytest -p no:cacheprovider -rf -q`):


- First run: `1 failed, 9464 passed, 118 skipped in 1165.46s (0:19:25)`.
  The one failure, `tests/test_ownership_sweep.py::test_every_writer_caller_is_listed_with_its_check_or_reason`,
  was caused by this change: that test lists every function under `tcw/`
  that calls a method named like a store writer (it matches names such as
  `update`, not types), and the new `_convert_settled` calls
  `family.predicted.update(saved)`. `family.predicted` is the dictionary of
  predicted links, not a store, so it was added to `WRITER_CALLERS` as "not
  a store", beside `_Converter._below_graphs`, which restores the same
  dictionary in the same way. That test and
  `tests/migrate/test_migrate_extends.py` then passed (53 passed).
- Second run, after that fix: `9465 passed, 118 skipped in 1090.56s
  (0:18:10)`, no FAILED lines.

## What the plan or spec got wrong

- **The round limit is counted only once a round fails.** The plan computed
  `_related_3x_count(family) + 1` before the first round. Counting walks the
  whole family, which places related projects earlier than a normal run
  does, and could change the output of a run that withholds nothing, which
  Goal 3 says must stay as it is. So the count is taken the first time a
  round fails, and a run that withholds nothing never takes it.
- **`family.blockers` is restored between rounds, not only
  `family.predicted`.** The plan's Step 3 asked to check whether `Family`
  keeps anything else filled in by a round; its list of blockers is, so a
  failed round's blockers would otherwise leak into the next.
- **`recheck` walks a copy of `self.reordered`.** A conversion made inside
  `_below_graphs` during the re-check may record another reorder, which
  would change the dictionary while it is being walked.
- **The D8 wording in the reproduction is new.** With the fix, `g`'s D8 now
  says `at 'p': 'n2', 'n0' cannot be placed`, which matches what
  `tcw validate` says in `g` once `p` is migrated; the spec quoted only the
  order, which the tests check.

## Records changed

None (`capabilities.yaml`: `changed: []`).

## Rejections answered

None; this is the first round.

## Autonomous decisions

From the spec:

- Is the withdraw-and-convert-again loop sound, and how many rounds can it
  take? / Opus advisor: keep it; it ends because withdrawals only grow,
  bounded by the related 3.x projects, but not "at most twice"; put the
  active project's final links in the memo before the re-check, use a new
  `_Converter` each round, add a hard round limit that fails loudly, and say
  a withdrawn parent may reorder differently in its own run / Codex: keep
  it, same bound; compare each recorded original and reordered pair against
  the completed graph, since the reorder helper returns None when C3 already
  succeeds / chosen: all of these (Design 2-5 and the safety paragraph) /
  why: both advisors agreed on the loop and its bound, and each found a
  separate way the first draft's re-check could give a wrong answer.

Made in this round:

- When is the round limit counted? / before the first round, as the plan
  wrote; only once a round fails / chosen: once a round fails / why:
  counting walks the whole family, and doing it up front could change the
  output of runs that withhold nothing.
- Is plan Step 4 (a family needing a second withdrawal) built now? / build
  it; leave it to the reasoning and the patched limit test / chosen: leave
  it, and say so here / why: the session was paused before it, and the
  limit test covers the loop's ending; a reviewer can ask for it.
