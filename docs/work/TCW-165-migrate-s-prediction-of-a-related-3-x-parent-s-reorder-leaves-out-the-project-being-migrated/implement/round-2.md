# Implement round 2

This item changes TCW's own code, so it was worked in the worktree on branch
`fix/TCW-165` without driving the lifecycle through the `tcw` CLI; the
coordinating session moves the ticket. This round implements spec revision
3.1 and plan revision 3.1, answering review round 1.

## What was done

0. **`main` merged in first** (`c39b7561`, main at `eaf067b3`, which holds
   TCW-166). One conflict, in `tests/test_ownership_sweep.py`'s
   `WRITER_CALLERS`, where both items had added "not a store" entries; both
   were kept. `tcw/migrate/config.py` merged without a conflict.
   `tests/migrate/` and the ownership test then passed on the merged code
   (472 passed), before any change of this round.
1. **Tests first** (plan Step 6), in `tests/migrate/test_migrate_extends.py`,
   commit `dd5de880`. The families are copied as text into the module
   (`FAMILIES`, from `resources/spec-revision-3/fixtures.json`, checked equal
   to it entry by entry when copied); `build` writes them, makes the folders
   under `repos` git repositories and migrates `premigrate` in order;
   `_agrees` migrates `first`, then `rest`, then runs `tcw validate`, and
   returns the two orders. New tests:
   - `test_a_project_between_is_predicted_as_the_parents_own_run_would`
     (criterion 8; `seed-86`, `-150`, `-175`, `-292`, `-356`, run in
     `ws/c0/gc`);
   - `test_a_far_project_is_checked_only_against_what_its_own_run_finds`
     (criterion 9; `seed-293` in `ws` with the `family.predicted["n0"]`
     check, `seed-135` in `ws/c0` and in `ws/c1`);
   - `test_a_project_only_the_parents_own_walk_finds_is_checked`
     (criterion 12, `uc4-other-repo`);
   - `test_two_walks_that_share_a_project_below_check_only_the_parents_own`
     (criterion 13, `shared-below`, with the `family.predicted["p"]` check);
   - `test_a_reorder_made_only_in_a_trial_is_not_checked` (criterion 14,
     `seed-s4-343`, wrapping `_Converter.recheck`);
   - `test_a_parent_is_read_as_its_own_run_writes_it` (criterion 15,
     `seed-s4-412`);
   - `test_an_active_project_with_descendants_is_not_left_among_the_predictions`
     (criterion 5, widened: `"p" not in family.predicted` after planning `p`
     in `seed-293`). The round-1 criterion-5 test is kept as it was.
2. **Step 7a, Design 3.1-3.5** (`d524d72d`). `_Converter.recheck` now puts
   each recorded pair to `_fails_in_own_run`, which reads the family from
   the related project's folder (`read_family`, walked in full), makes a new
   `_Converter` over it with the related project in `converting`, puts the
   active project's final links in when that walk places it here, and
   compares the load order of every project its `_below_graphs` returns
   with the list as converted and as reordered. `recheck` no longer writes
   to the active family's memo. `_below_graphs` saves and restores
   `self.reordered` with the memo (Design 3.5).
3. **Step 7b, Design 3.6** (`bbf95518`). Before the comparison, each project
   of the pair's `original` list other than the active project, found by
   the second family, is put into it as its own run writes it:
   `_Converter._written` reads a migrated one's file (`_written_links`, now
   shared with `links_of`), and converts a 3.x one over the family read
   from its own folder, after putting in the same way each project its own
   file names under `parent` or `upstream` or in an `extends` entry, less a
   `parent` entry Design 6.1 drops. Cached for the `recheck` call, an empty
   list stored before converting so that a loop reads as no parents.
4. **Step 8, Design 2** (`bbf95518`). `_convert_settled` puts the settled
   round's links of the active project into `family.predicted`;
   `plan_links` is now a `try`/`finally` around the former body (moved to
   `_plan_links`) that removes them when it returns.
   `tests/test_ownership_sweep.py` lists `_Converter._fails_in_own_run` as
   "not a store" (it adds to the new converter's `converting` set).
5. **Step 9, criterion 10 on the merged code** (below, and
   `resources/implement-round-2/`).
6. **Step 10, documentation** (`f6e5418b`): the changelog entry describes
   the new check, and the release note now claims only what spec Design 7
   allows (the order matches TCW 4 "in more families than before", never
   "always", and it says to run `tcw validate` once the family is
   migrated). No other entry fires: the migration guide's D8 section
   describes the active project's own reorder, which is unchanged (spec
   Design 7), and no README, guide, skill, configuration reference, example
   or use case names this behavior.
7. **By hand**, with the worktree's `.venv/bin/tcw` in a scratch folder: QA
   scenarios 1-4 of the spec give the expected orders (1: `g`'s D8 and,
   after migrating `p`, `tcw validate` in `g` both name `n1, n2, n0, p, g`;
   2, `seed-150`, and 3, `seed-293`: no D8 line and no warning; 4,
   `uc4-other-repo`: both name `n1, n2, n0, p, a`). Scenario 5 reports no
   D8 line; that it is unchanged from `main` is what criterion 4's test and
   the Goal 3 measurement show.

## Each test seen to fail first

Run against the branch after the merge and before any change of this round
(revision 1's code with TCW-166), and with `main`'s `tcw/migrate/config.py`
swapped in (`git show eaf067b3:tcw/migrate/config.py`), then restored:

| Criterion, test | Revision 1 (merged) | `main` | After Step 7a | After 7b and 8 |
| --- | --- | --- | --- | --- |
| 5 widened | fails: `'p'` in `family.predicted` | fails, the same | fails | passes |
| 8, `seed-86` | fails: D8 `n4, n3, n2, n0, p, c0, gc`, validate none | passes | passes | passes |
| 8, `seed-150` | fails: D8 `n1, n0, n2, p, c0, gc`, validate none | passes | passes | passes |
| 8, `seed-175`, `-292`, `-356` | fail the same way (a D8 order where validate gives none) | pass | pass | pass |
| 9, `seed-293` | fails: `n0` predicted `n1, n2`, not `n2, n1` | passes | passes | passes |
| 9, `seed-135` (`c0`, `c1`) | fail: a D8 order where validate gives none | pass | pass | pass |
| 12, `uc4-other-repo` | passes (withheld for the wrong reason, as the spec says) | fails: D8 `n2, n1, n0, p, a` | passes | passes |
| 13, `shared-below` | fails: `p` predicted `n0, n2` | passes | passes | passes |
| 14, `seed-s4-343` | fails: two re-checks, `[{'p'}, set()]` | fails (no `recheck`) | passes | passes |
| 15, `seed-s4-412` | fails: D8 `n1, n2, n0, p, c0`, validate `n2, n1, n0, p, c0` | passes | **fails: the same orders** | passes |

So criterion 15 failed at Step 7a for the spec's reason (cause D), as the
plan required before Design 3.6. Criterion 14 was also checked against the
finished code by removing the two lines that restore `self.reordered` in
`_below_graphs`: it fails with `[{'p'}, set()]`, the spec's "two calls, the
first returning `p`".

## Criterion 10, on the merged code

(`resources/implement-round-2/README.md` has the method and the full
comparison; `results.log` every line.) The new code is the source as
committed at `bbf95518`; `main` is `eaf067b3`. No patch.

| Measurement | Spec revision 3.1 | This round |
| --- | --- | --- |
| 10.1: 2,522 pairs, agree: `main` / new code | 2,421 / 2,481 | 2,423 / 2,482 |
| 10.1: pairs where `main` agrees and the new code does not | none | none |
| 10.1: the 115 withholding runs of `g3` and `s4`, agree: `main` / new | 1 / 111 | 2 / 111 |
| 10.1: of those, `main` agrees and the new code does not | `seed-s4-571` | `seed-s4-571` only (the named exception) |
| 10.2: one-round dry runs identical to `main` (400 / g3 / s4) | 2,458 / 896 / 3,672 | the same, none differ |
| 10.2: dry runs that withhold (400 / g3 / s4) | 64 / 30 / 85 | the same |
| 10.3: most rounds | 2 | 2 |
| 10.4: files after the first and after the last run equal `main`'s, pairs whose first run withdraws nothing | 2,458 of 2,458 | 2,458 of 2,458 (both) |

**Where the merged code changes the results.** Compared pair by pair with
spec revision 3.1's own outputs, no first run changed (its order, rounds
and files are the same, for both codes, in every pair). The later runs of
31 pairs per code now write different files (30 of them the same pairs for
both codes), and that moves four comparisons: `334-c0` (both codes now
agree), `86-c0` and `ds4/235-c0` (`main` now agrees; the new code already
did), and `273-gc` (both still disagree; `tcw validate` now names an
order). Running those four cases with `main` just before and just after
the TCW-166 merge (`180fee71^1`, `180fee71`) gives the old and the new
result respectively, so the change is TCW-166's own: its placement changes
what the later runs of these families write. The interaction the spec
warned of (this item's entries in `family.predicted` steering TCW-166's
placement) changed nothing measured. No pair fails 10.1, 10.2 or 10.4
other than the named exception, so nothing was adjusted.

## Criterion 11: a second withdrawal

None found. Searched: the 2,522 first runs of `families-400.json`, every
3.x project of `families-g3.json` (150 families, 926 runs) and of
`families-s4.json` (600 families, 3,757 runs), dry-run with the source;
every later run of the 2,522 end-to-end sequences; and revision 2's search
of 1,500 more families. Shape: far projects `n0`..`n4`, each naming only
later ones as `upstream`, some migrated; a workspace `p` with children `c0`,
`c1` and sometimes a grandchild `gc`. At most two rounds in every run (a
later run never withdrew anything). Why a third round is hard to reach in
this shape: the re-check of a related project `R` depends on this run only
through the pair recorded for `R` and the active project's links, so a
second withdrawal needs the first one to change one of those (the active
project's own reorder, as a rule) in a way that makes another pair fail.
And only a project with something below it in its own family can fail at
all: a far project's own walk places only the far projects it names, all
above it, so its reorder never fails the check. That leaves `p` and `c0`
(which has `gc` below it), so a third round would need both to be
withdrawn in turn, the second because of the first's effect on the
active project or on the second's recorded pair. The limit test of criterion 6 drives the
loop past two rounds either way.

## Acceptance criteria

1. Met: `test_a_related_parents_reorder_that_would_change_the_migrated_projects_order_is_not_predicted`
   passes (D8 `n1, n2, n0, p, g`); by hand the same (scenario 1).
2. Met: the same test, `tcw validate` in `g` after migrating `p`.
3. Met in round 1 (the test failed on `main`); the test is unchanged.
4. Met: `test_a_related_parents_reorder_that_changes_nothing_below_is_still_predicted`
   passes unchanged, and the existing tests of the file pass.
5. Met: `test_the_active_project_is_not_left_among_the_predictions` and the
   widened test pass; the widened one failed before Step 8.
6. Met: `test_the_reorder_loop_stops_at_its_limit` passes unchanged.
7. See "Test result".
8. Met: five families pass; each failed on revision 1's code.
9. Met: three runs pass; each failed on revision 1's code.
10. Met on the merged code, the one exception being `seed-s4-571`, as named.
11. No such family found; the search is recorded above.
12. Met: passes; fails on `main`.
13. Met: passes; failed on revision 1's code.
14. Met: passes; fails without Design 3.5 and on revision 1's code.
15. Met: passes; failed at Step 7a and on revision 1's code, passes on
    `main`.

## Test result

- Whole suite, once, from the worktree root as CI runs it (bare `pytest`,
  `PATH="$PWD/.venv/bin:$PATH" pytest -p no:cacheprovider -rf -q`), on
  `f6e5418b`: `9738 passed, 118 skipped in 1166.99s (0:19:26)`, no FAILED
  lines.
- After that run, two comments in `recheck` and `_fails_in_own_run` were
  tidied (`46986aef`, no code changed); `tests/migrate/` and
  `tests/test_ownership_sweep.py` were run again on it: `485 passed in
  200.81s`.

## What the plan or spec got wrong

- **The spec's measured numbers move with TCW-166**, as its Dependencies
  section expected they might: `main` 2,423 and the new code 2,482 of
  2,522 (spec: 2,421 and 2,481), and `main` 2 of the 115 withholding runs
  (spec: 1). The cause is TCW-166's own change to later runs, shown above,
  not this item's, and no criterion is affected.
- **"Fails on the revision-1 code (`7d569e79`)"** (criteria 8, 9, 13, 15):
  checked on revision 1's code merged with `main` (`c39b7561`), since the
  item lands on that; `7d569e79` itself was not rebuilt.
- **Plan Step 9's scripts**: besides the `PATCH` settings, `dry.py`'s
  trial counts (`TRIALSTAT`) need the patch's hooks and cannot be had from
  the source, so they are not reported; the other two sets' withholding
  runs were run with `e2e2.py` (which also records the files) rather than
  `e2e.py`.
- **Plan Step 8** said to wrap "everything after `_convert_settled`" in a
  `try`; the whole former body was moved into `_plan_links` and wrapped,
  which also covers a failure inside `_convert_settled` after it stored
  the links.

## Records changed

None (`capabilities.yaml`: `changed: []`). No taxonomy change.

## Rejections answered

`../review/round-1.md` (verdict rejected, judges 1), item by item:

1. *Rewrite Design 3, Goal 1 and the safety paragraph (causes A and B).*
   Done at spec (revisions 2, 3 and 3.1, two adversarial spec reviews, the
   second ending DONE); this round builds that design, where the re-check
   asks the related project's own run over its own family. Causes A and B
   are criteria 8 and 9, which pass and failed on revision 1's code.
2. *Correct the release note's claim.* Done (`f6e5418b`): it says "in more
   families than before" and tells the reader to run `tcw validate`.
3. *Rebuild the failing families as test fixtures.* Done, from the text
   kept in the item folder, not from the evidence folders or `gen.py`.
   Seed 57, the seventh the review named, is not among them: with the
   family migrated parents first, as the guide says, `main` and the new
   code give the same answer in each of its seven pairs (three pairs wrong
   under both), so it is no regression.
4. *A family needing a second withdrawal.* Searched, none found; recorded
   under criterion 11 above.
5. *Reorders recorded during a trial.* Now forgotten with the trial (Design
   3.5), with a test (criterion 14) of a family where it matters.

The two "separate change" findings are TCW-210 and TCW-211 (spec,
Non-goals).

## Notes for review

- **TCW-166's per-run caches are not reset between rounds.** `Family.answers`,
  `_settled`, `_conflicts`, `_peeked` and `_climbed` keep what round 1
  learnt while `_links_of` reads `family.predicted`, which a later round
  fills differently; `_convert_settled` resets only `predicted` and
  `blockers`. Left as it is: TCW-4 itself answers each lookup once per
  command, `_recall_conflict` restores B20 after `blockers` is reset, and
  the measurement shows no withdrawing run changed by the merge. The
  generated families cannot raise B20, so a round that changes a B20
  decision is untested.
- **The second families read files again** from disk for each recorded
  pair (and for each 3.x parent in Design 3.6, once per `recheck` call).
  Only runs that record a reorder pay it.
- **`_fails_in_own_run` takes the related project's member from
  `self.family.quiet`**, which, with TCW-166, returns None for a project
  B20 names. A project that was converted was read, so it cannot be one;
  there is no guard.

## Autonomous decisions

- How to keep the active project's links until `plan_links` returns /
  wrap the part after `_convert_settled`; move the whole body into
  `_plan_links` and wrap it / chosen: the second / why: one `try` covering
  every path, including an exception raised after the links were stored,
  with the body unchanged.
- Where the links of a migrated project are read / repeat `links_of`'s
  three lines in `_written`; share them / chosen: a small module function
  `_written_links`, used by both / why: one reading of a migrated file's
  parents, so the two cannot drift.
- In Design 3.6, a 3.x parent's `parent` entry that Design 6.1 drops but
  that an `extends` entry also names / put it in; leave it out / chosen:
  leave it out / why: the spec says "less a `parent` entry that Design 6.1
  drops"; the two together are an `extends` loop, which B4 refuses anyway.
- TCW-166's caches between rounds / reset them; leave them / chosen: leave
  them / why: under "Notes for review" above; resetting them would change
  where a second round places projects, which no measurement covered.
- The second spec review's alternative (convert `R` itself) / adopt;
  follow the spec / chosen: follow the spec / why: spec revision 3.1 left
  it to the coordinating session and chose the comparison; nothing in this
  round's measurement bears on it.
