# Spec — Migrate's prediction of a related 3.x parent's reorder leaves out the project being migrated

> **Revision 2 (2026-12-15), after review round 1.** Round 1 rejected the
> implementation of revision 1 although it met every criterion, because
> revision 1's own Design made the reported load order wrong in two kinds of
> family where the code before the change was right
> ([`../review/round-1.md`](../review/round-1.md), causes A and B). What
> changed: Goal 1 and Design 3 now say **which** projects below a related
> project are checked again (only those that project's own `tcw migrate`
> would find: cause B) and **with which links** (every project other than
> the one being migrated predicted again, as that project's own run would
> predict it: cause A); Design 3 also says that reorders recorded during a
> trial conversion are forgotten with it (review item 5); the safety
> paragraph is rewritten to claim only what holds; a second reproduction
> section and criteria 8-11 cover the failing families; the release note's
> claim is narrowed (Design 7); the two findings the review sent to a
> separate change are listed under Non-goals; the QA plan is replaced. The
> rest of revision 1 (recording each reorder, the rounds, the limit) stands.

## Capability changes

None. `tcw.capabilities/cli/migrate-a-tcw-3-x-project-to-tcw-4` already
promises "every report of what ... reads differently in TCW 4"; this makes
one such report true in more families. No taxonomy change.

## Reproduction

Run on `main` at `90ce0fb3` with `tcw migrate --no-jira`, in a throwaway
test (the fixture of
`test_a_reorder_that_would_change_a_grandchild_s_load_order_is_not_written`,
`tests/migrate/test_migrate_extends.py:306`, with the grandchild made the
project being migrated):

1. `n1` and `n2`: 3.x projects with nothing but an `id`, migrated.
2. `n0`: 3.x, `projects: upstream: {n1: ../n1, n2: ../n2}`, migrated
   (parents `n1`, `n2`).
3. `p` (folder `ws`): 3.x, `projects: children: {g: g}, upstream: {n0: ../far/n0, n2: ../far/n2}`.
   Not migrated.
4. `g` (folder `ws/g`): 3.x, `projects: parent: {p: ..}, upstream: {n2: ../../far/n2}`.
5. `tcw migrate` in `g`. It reports:
   `D8 tcw-config.yaml: load order: no order keeps every project's own order of parents (at 'g': 'n2', 'p' cannot be placed); using depth-first order n2, n1, n0, p, g; ...`
6. `tcw migrate` in `p`. It keeps `p`'s parents as `n0, n2` (not reordered)
   and reports its own D8.
7. `tcw validate` in `g` now warns:
   `load order: no order keeps every project's own order of parents (at 'p': 'n2', 'n0' cannot be placed); using depth-first order n1, n2, n0, p, g`.

So step 5 told the person that `g` would load `n2` before `n1`; TCW 4 loads
`n1` before `n2`. A configuration value set in both `n1` and `n2` reaches `g`
from the other project than the migration said.

Why: while converting `g`, migrate predicted `p`'s 4.0 parents, and
predicted that `p`'s migration would reorder them to `n2, n0` (to let C3 —
the rule that merges every project's parent order into one load order — find
an order). That reorder is kept only when no project below `p` changes its
load order, and the check left `g` out. When `p` is actually migrated (step
6), `g` is migrated and is checked, the reorder would change `g`'s order, and
it is not made.

### Reproduction, revision 2: the families revision 1 got wrong

Found by review round 1 with a generator of random families
(`../review/round-1-evidence/gen.py`, one family per seed): far projects
`n0`..`n4` in a folder `far/` (each 3.x, some already migrated, each naming
only later ones as `upstream`), a workspace `p` at `ws` with children `c0`,
`c1` and sometimes a grandchild `gc` under `c0`. The method
(`../review/round-1-evidence/e2e.py`): migrate the named project, then every
other 3.x project of the family, then run `tcw validate` in the named
project, and compare the order its D8 line named with the order `tcw
validate` names (none when it gives no load-order warning). On the
revision-1 branch (`fix/TCW-165` at `7d569e79`) these disagree where `main`
agreed:

- **Cause A, seed 150, run in `ws/c0/gc`.** Files:
  `far/n1` migrated, no parents; `far/n0`: `upstream: {n1: ../n1}`;
  `far/n2`: only an `id`; `ws` (`p`): `children: {c0: c0, c1: c1}`,
  `upstream: {n0: ../far/n0, n2: ../far/n2, n1: ../far/n1}`;
  `ws/c0`: `parent: {p: ..}`, `upstream: {n2: ../../far/n2}`,
  `children: {gc: gc}`; `ws/c1`: `parent: {p: ..}`,
  `upstream: {n2: ../../far/n2}`; `ws/c0/gc`: `parent: {c0: ..}`.
  `gc`'s D8 says `using depth-first order n1, n0, n2, p, c0, gc`; after the
  rest is migrated, `tcw validate` in `gc` gives no load-order warning.
  Why: on its way to `p`, `gc`'s run converts `c0`, and `c0`'s own reorder
  is decided with `p`'s predicted reorder in force. `recheck`
  (`tcw/migrate/config.py:972-998`) then compares `gc`'s load order under
  `p`'s original list and under `p`'s reordered list while keeping `c0`'s
  list as decided under the reordered one, a combination no later run ever
  sees, so `p`'s reorder is withheld. When `p` is migrated later, its run
  predicts `c0` from `c0`'s own file with `p`'s list as converted, finds the
  reorder changes nothing below, and makes it. Seeds 86, 175, 292 and 356
  are the same (run in `ws/c0/gc` each).
- **Cause B, seed 293, run in `ws`.** Files: `far/n0`:
  `upstream: {n1: ../n1, n2: ../n2}`; `far/n1`:
  `upstream: {n2: ../n2, n3: ../n3}`; `far/n2`, `far/n3`: only an `id`;
  `ws` (`p`): `children: {c0: c0}`,
  `upstream: {n3: ../far/n3, n1: ../far/n1, n0: ../far/n0}`; `ws/c0`:
  `parent: {p: ..}`, `upstream: {n2: ../../far/n2, n3: ../../far/n3}`,
  `children: {gc: gc}`; `ws/c0/gc`: `parent: {c0: ..}`. None migrated.
  `p`'s D8 says `(at 'n0': 'n2', 'n1' cannot be placed); using depth-first
  order n3, n2, n1, n0, p`; after the rest is migrated, `tcw validate` in
  `ws` gives no load-order warning. Why: `recheck` withholds `n0`'s
  predicted reorder to `n2, n1` because it would change `p`'s load order.
  But `n0`'s own `tcw migrate` never reads `p`: its family walk
  (`Family._walk_to`, `tcw/migrate/family.py:169-198`) starts from `n0`'s
  own entries (`read_family`, `:299-309`, every kind) and goes on only from
  projects reached across a `parent` or `children` entry (`:178`, `:196`),
  so from `n0` it places `n1` and `n2` and stops. Its check of the projects
  below (`_below_graphs`, `tcw/migrate/config.py:1000-1024`, which looks only
  at the projects that walk placed, `:1011-1016`) finds none, and it
  reorders. Seed 135 is the same, run in `ws/c0` and in `ws/c1`.

The families' files, without `.git` and with the already-migrated far
projects in their 4.0 form, are in `../review/round-1-evidence/families/<seed>/`
(seed 292 is not there; `gen.py 292 <dir>` builds it, after which the far
projects that the reviewer's `state.json` does not list as targets are
migrated, highest number first: for 292, `far/n2`).

## Problem

`_Converter._below_graphs` (`tcw/migrate/config.py:1000-1024` on this
branch; `:960-982` on `main`) lists each family project that has the
predicted project among its ancestors, with its 4.0 parent links, for
`order_keeping_values` to check (`_keep_every_order`, `:953-970`). Its loop
skips every project in `self.converting` (`:1014`): the projects whose
conversion has started and not returned. `convert` adds the project it
converts to that set (`:852-860`), and `plan_links` converts the active
project first, so the active project is always in it while any related
project is predicted. Its links are not known yet at that moment.

The prediction is meant to say what the related project's own `tcw migrate`
will later do (`_Converter` docstring, `:791-793`; Design 6.1 of TCW-116).
That later run reads the active project as already migrated, with its links
written, and checks it. So the two runs can decide differently, and the
active project's reports (its D8, and everything computed from its load
order: the axes its ancestors pass, D1) are computed against an order of the
parent's list that TCW 4 never uses. The same holds for every other project
in `converting`: a 3.x project between the active one and the predicted one,
whose conversion is in progress further up the call stack.

Revision 1 added a second check after the conversion (`recheck`,
`:972-998`), and review round 1 showed two ways it disagrees with the later
run it is meant to predict (Reproduction, revision 2):

- **It checks with links no run will have (cause A).** Projects whose
  conversion was in progress when the reorder was decided keep, in the
  memo, the links decided while the reorder was in force. The later run of
  the reordered project predicts them from their own files, with its list as
  converted.
- **It checks projects the later run never reads (cause B).** It checks
  every project below the reordered one that *this* run placed. The
  reordered project's own run checks only the projects its own walk places,
  which never crosses an `upstream` entry after the first step.

## Goals

1. When migrate predicts a related 3.x project `R`'s parents, the check made
   once the active project's links are known (`recheck`) withholds `R`'s
   reorder only when `R`'s own `tcw migrate`, run after this one, would not
   make it, as far as this run can tell: when the reorder changes the load
   order of a project below `R` that `R`'s own run would find (its family
   walk), each project's links being what `R`'s run would see: the active
   project's as this run writes them, every migrated project's from its
   files, and every other 3.x project's predicted from its own files with
   `R`'s list as converted.
2. The active project's reports (D8, D1, the axes each ancestor passes) are
   computed against that prediction.
3. When no prediction is withdrawn, the run's output is byte-for-byte what it
   is on `main`.

## Non-goals

- The ordering rule itself (`order_keeping_values`) and the D8 wording.
- How migrate places family members on this machine (TCW-166).
- Writing any related project's files: they are still only predicted.
- **The check made while a related project is converted** (the first call
  of `_below_graphs`, from `_keep_every_order`). It still looks at every
  project below `R` that this run placed, not only those `R`'s own run would
  find, so a far project can still be predicted to keep its list where its
  own run reorders it. That is wrong on `main` too, and this change leaves it
  as it is. Review round 1's seed 395 (run in `ws/c0`): the list predicted
  for `n1` is not the one `n1`'s own run writes. In the measurement below,
  applying Design 3a there as well corrected one more reported order (seed
  135 run in `ws`) and made none worse, but it changes runs that withdraw
  nothing, which Goal 3 keeps as they are. It needs its own item: the same
  rule as Design 3a, applied in `_keep_every_order`, with its own check that
  it changes nothing else.
- **Projects reached only through an `upstream` entry of a project that was
  itself reached through an `upstream` entry** are not placed by the active
  project's walk (`tcw/migrate/family.py:196`), so `quiet` returns None for
  them, `links_of` records them as absent (`tcw/migrate/config.py:810-834`),
  and the load order is computed as if they had no parents. Review round 1's
  seed 31 (run in `ws/c0`): `far/n3`, reached only as `n1`'s upstream, `n1`
  being `p`'s upstream, is never placed or read, so it counts as having no
  parents (its own upstream `n4` is left out), and the reported order
  differs from TCW 4's. Wrong on `main` too. It does **not** belong to
  TCW-166: that item is about where a project named by an already-migrated
  (4.0) member is placed, and lists 3.x members as its own non-goal, while
  here `n3` is named only by a 3.x project (`n1`) and the question is not
  where it is but that the walk never goes that far. It needs its own item,
  about how far migrate's walk must go to predict a load order.
- **A walk changed by migrations made in between.** `R`'s own run happens
  after this one, when the active project is 4.0 and its former `upstream`
  entries have become `parents:`, which a walk follows. Design 3a walks the
  files as they are now, so a project that `R`'s later walk would reach only
  through such a former entry is not checked. It takes two `upstream` steps
  between the active project and a project below `R`; the error it can
  cause is the one `main` makes for every project (a reorder predicted that
  the later run withholds). Not modeled; Risks.

## Design

The active project's final links depend on its related projects' predicted
links (its own reorder check, `_keep_every_order`, reads their order), and a
related project's reorder now depends on the active project's final links.
So the check runs after the conversion, and a withdrawn prediction makes the
conversion run again:

1. **Record each kept reorder.** While converting, `_keep_every_order`
   records, for each project other than the active one whose parents it
   reorders, the pair: the list as converted (the original) and the
   reordered list. (As in revision 1.)
2. **Put the active project's final links in place.** After
   `convert(family.active)` returns, its final parent links are stored in the
   predicted-links store (`memo`, which is `family.predicted`) under the
   active project's ID before anything is checked. Without that,
   `links_of(active)` finds no entry and converts the active project again
   inside the check, with different predictions in force. The entry is
   removed again once the check is done, so that the active project never
   appears among the predictions other plan parts read. (As in revision 1.)
3. **Check each recorded pair as `R`'s own run would.** For each recorded
   pair, `R` being its project:
   1. **Which projects (cause B).** Only the projects below `R` that `R`'s
      own `tcw migrate` would find: the projects a family walk started from
      `R` places — `read_family(R's folder, R, R's own file)` then
      `_walk_to` over everything (`tcw/migrate/family.py:299-309`,
      `:169-198`): `R`'s own entries of every kind, then, from each project
      reached across a `parent` or `children` entry, its entries; never
      further across an `upstream` entry — and that are on this machine and
      have `R` among their ancestors. The active project is checked only
      when that walk reaches it. The walk reads the files as they are now
      (Non-goals, last entry). It is made once per `R` per run and kept,
      since it depends only on files.
   2. **With which links (cause A).** Each of those projects with the links
      `R`'s run would see: `R`'s own list as converted (the original of the
      pair); the active project's final links (Design 2); every migrated
      project's from its files; and every other 3.x project's predicted
      again from its own file, with `R`'s list as converted in force — not
      the predictions this run's conversion left in the memo, which were
      made with `R`'s reorder in force (cause A) or, for a project whose
      conversion was in progress, not made at all. The memo is set aside
      for the check of each pair and restored after it, as `_below_graphs`
      already does for what it learns (`:1008-1024`).
   3. **Compare.** For each such project, compare its load order with the
      original list against its load order with the reordered list. The
      reorder fails if any differs. Calling `order_keeping_values` again
      is not enough: the helper returns None whenever C3 already succeeds on
      the list it is given (`:1069-1071`), which says nothing about whether
      the reorder kept every order below. (As in revision 1.)
   4. **Reorders recorded during a trial are forgotten with it (review
      item 5).** A conversion made inside `_below_graphs` (during a check of
      the round, or during this re-check) is a trial: its predictions are
      forgotten when `_below_graphs` returns (`:1021-1024`). A reorder it
      records is decided under that trial's assumption, so it is forgotten
      too: `_below_graphs` restores the recorded pairs with the memo. A
      project whose prediction the run keeps records its pair again when it
      is converted outside a trial, and only those pairs are re-checked.
4. **Withdraw and convert again, in a new round.** If any recorded pair
   fails, add its project to a set of projects whose reorder is not
   predicted (they keep their parents as converted). Then start a new
   round: restore `family.predicted` and `family.blockers` to what they held
   before the first round, and convert the active project again with a
   **new `_Converter`** over it, so that the blockers, the converter's own
   caches (`absent`, `busy`, `converting`), the recorded pairs and every
   prediction start empty. Repeat until a round withdraws nothing. (As in
   revision 1.)
5. **The loop ends, and is held to a hard limit.** A withdrawn project is
   never reordered again, so it is never recorded again, and every round
   that does not end the loop withdraws at least one project not withdrawn
   before. The set only grows and holds only related 3.x projects, so there
   are at most (the number of related 3.x projects + 1) rounds. There is no
   smaller bound: one withdrawal can change the active project's own
   reorder, which can make another related project's reorder fail. The
   loop counts its rounds, and a round past that limit stops the run with an
   internal error naming the projects withdrawn so far. The limit is counted
   only once a round fails, so a run that withdraws nothing walks no further
   than `main` does (Goal 3). (As built in implement round 1.)
6. `plan_links` computes D8, D1 and the rest from the final round only.
7. **What may be claimed.** The changelog and release-note entries say that
   the reported load order now accounts for the project being migrated and
   for each related project's own migration as that migration will see the
   family, in more families than before; they do not say that it is always
   the order TCW 4 uses, because the Non-goals above leave known families
   where it is not. The migration guide's D8 section
   (`docs/upgrading/migration-guide-3.X-to-4.0.0.md:302-329`) describes the
   active project's own reorder, which this change does not alter; it needs
   no edit.

**What the re-check makes true, and what it does not.** Withholding `R`'s
reorder is right exactly when `R`'s own run, made after this one, will
withhold it. That run reorders only when no project below `R` that its walk
places changes its load order, each predicted from its files as Design 3b
predicts it. Design 3 asks the same question about the same projects with
the same links, so when the family's files do not change in between except
by this run's own writes, the two agree, and the load order this run
reports for the active project is the one TCW 4 uses once `R` is migrated,
as far as `R`'s reorder decides it. It is not a guarantee about the whole
family: the in-round check (Non-goals) can still predict that a project
keeps its list where its own run reorders it; a project the active walk
cannot reach is still predicted with no parents (Non-goals); a later run's
walk can reach further once projects in between are migrated (Non-goals);
and a person can edit any file in between. A withdrawn parent may still get
a different reorder in its own run than any this run tried; that changes
the parent's own order of parents, not the active project's load order,
which that run's check keeps unchanged when its walk reaches the active
project.

Alternatives considered:

- *Use the active project's parents as converted so far* inside
  `_below_graphs`. One pass, but the list is incomplete at that moment
  (`extends` entries add parents later, and the active project's own
  reorder comes last), so it can still disagree. (Revision 1.)
- *Never predict a reorder of a project that has a project in progress
  below it.* Simple, but it withdraws reorders the later run would make.
  (Revision 1.)
- *Predict again only the projects whose conversion was in progress when
  the reorder was decided* (review round 1's `patchA.py`), keeping the
  memo's predictions of the rest. Fixes the five cause-A families too, but
  keeps any prediction made after the reorder was decided with the reorder
  in force, which `R`'s own run does not have; Design 3b predicts all of
  them again, which is the same question `R`'s run asks. Measured below.
- *Apply Design 3a in the in-round check too.* That is the seed-395 item
  (Non-goals); kept separate so that this change does not alter runs that
  withdraw nothing (Goal 3).

**Measured before writing this revision** (in memory only, no source file
changed; scripts and output in `../resources/spec-revision-2/`). Every
(seed, project) pair of the reviewer's 400 families, 2,522 pairs, each
migrated end to end and compared with `tcw validate` as above, with the
rest of the family migrated in the generator's order and again parents
first (both orders gave the same counts):

| Code | Pairs that agree | Pairs where `main` agrees and it does not |
| ---- | ---------------- | ----------------------------------------- |
| `main` | 2,421 | — |
| revision 1 (`7d569e79`) | 2,473 | 8: seeds 86, 150, 175, 292, 356 (`gc`); 135 (`c0`, `c1`); 293 (`p`) |
| revision 1 + only in-progress projects predicted again (reviewer's `patchA.py`) | 2,478 | 3: the cause-B ones |
| that + Design 3a (`patchB.py`) | 2,481 | none |
| that + Design 3d (`patchC.py`) | 2,481 | none |
| that, every project predicted again (Design 3b, `patchD.py`) | 2,481 | none |
| `patchB.py` with Design 3a also in the in-round check (`MODE=all`) | 2,482 | none; the one more is seed 135 run in `ws` |

`patchC.py` and `patchD.py` reported the same order on every pair, so the
choice of Design 3b over the narrower rule is made on what `R`'s own run
does, not on these families, which do not separate them. No run of any
variant needed more than two rounds; a search over 1,500 more families
(`search.py`, seeds offset by 10,000, 80% of far projects left 3.x, 9,285
runs, with `patchC.py`) found none either. The 41 pairs still wrong are
wrong on `main` too (among them seed 31, Non-goals).

### Dependencies on other items

TCW-166 changes which members migrate places and where; this item reads the
same family, and Design 3a builds a second family from a related project's
folder with the same code. Neither needs the other. Both touch
`tcw/migrate/config.py`, so the review of whichever lands second covers the
combined change.

## Abstraction litmus test

No operation is added or changed. This is inside `tcw migrate`'s conversion
of configuration files, outside the model and the backend interface.

## Use cases

- **UC-3 (monorepo) and UC-4 (many repositories)**: families with several
  levels of 3.x projects, migrated one project at a time, which is the only
  way `tcw migrate` works (it converts the active project). Every
  reproduction here is such a family: far projects in their own
  repositories and a workspace with children.
- **S-9 (upgrades, mixed versions)**: a family partway through the 3.x to 4.0
  migration; the reports of each run must match what TCW 4 then does.
- **UC-6 (a project not on this machine)**: a project below `R` that is not
  on this machine is not checked, as before (Design 3a: "on this machine").
- **UC-1**: a project with no related 3.x project records no reorder, runs
  one round, makes no second walk, and costs nothing more.

Checklist: (1) Design 3a places projects by the same walk and placement
code migrate already uses, started from a related project's folder; (2)
writes only the active project, as now; (3) reads the same projects, plus
the files a related project's walk reaches, only for a related project with
a recorded reorder; (4) Jira is not involved; (5)-(6) not affected; (7)
planning writes nothing, so stopping changes nothing; (8) no cost for UC-1;
(9) no format change; (10) the tests use three- and four-level families with
far projects in separate repositories.

## Acceptance criteria

Criteria 1-7 are revision 1's and still hold. "The family is migrated" below
means: after the named run, `tcw migrate --no-jira` in every other 3.x
project of the family, parents first (far projects highest number first,
then `ws`, `ws/c0`, `ws/c1`, `ws/c0/gc`), then `tcw validate` in the named
project. "Agrees" means: the order its D8 line names after `using
depth-first order` is the order `tcw validate`'s load-order warning names,
or the run reports no D8 load-order line and `tcw validate` gives no
load-order warning.

1. With the reproduction's family, `tcw migrate --no-jira` in `g` reports a
   D8 line containing `using depth-first order n1, n2, n0, p, g` (today:
   `n2, n1, n0, p, g`).
2. After that, `tcw migrate --no-jira` in `p` and then `tcw validate` in `g`:
   the load-order warning names the same order, `n1, n2, n0, p, g`.
3. The test of criterion 1 fails on `main` before the change.
4. A family where the related project's reorder does not change the active
   project's load order (the reproduction without `g`'s `upstream: n2`)
   gives the same output as on `main`: the existing tests in
   `tests/migrate/test_migrate_extends.py` pass unchanged, and
   `family.predicted["p"]` lists `n2` before `n0` after planning `g`.
5. After planning `g` in the reproduction's family, `family.predicted` has no
   entry for `g`, and holds no reorder of `p`.
6. The round limit: with the re-check patched to always fail, the run stops
   with the internal error after (related 3.x projects + 1) rounds.
7. The full suite passes with bare `pytest`.
8. **Cause A.** Each of the families of seeds 86, 150, 175, 292 and 356
   (Reproduction, revision 2), built as test fixtures in
   `tests/migrate/test_migrate_extends.py` from the text of their files (no
   copy of the evidence folders, no `.git` beyond what the existing helpers
   make), run in `ws/c0/gc`, then migrated: the run agrees with `tcw
   validate`. The test for seed 150 also fails on the revision-1 code
   (`7d569e79`); the others may be listed with it in one parametrized test.
9. **Cause B.** The families of seed 293 (run in `ws`) and seed 135 (run in
   `ws/c0`, and separately in `ws/c1`), built the same way: the run agrees.
   For seed 293, additionally: after planning `p`, `family.predicted["n0"]`
   lists `n2` before `n1` (the reorder is predicted), and the test fails on
   the revision-1 code.
10. **No regression against `main` on the reviewer's families.** A script
    kept in the item folder (`review/round-1-evidence/` holds the
    reviewer's; implement may adapt it) runs the 79 (seed, project) pairs of
    review round 1 end to end with the new code and with `main`'s: every
    pair on which `main` agrees also agrees with the new code. Its result is
    recorded in the implement round. Not part of the suite (it builds about
    600 projects).
11. **A second withdrawal (plan Step 4).** Either a test of a family whose
    run needs three rounds (two withdrawals) and whose result agrees with
    `tcw validate` after migration, or, in the implement round, the search
    made for one (how many families, of what shape, at most how many
    rounds) and the reason none could be built. Review round 1 found none
    in 800 random families, and the searches made for this revision found
    none (see the measurement above); the limit test of criterion 6 drives
    the loop past two rounds either way.

## Risks

- **Running the conversion twice** repeats its reads of related projects;
  `Family` caches what it has read and placed, so a second round re-reads
  nothing from disk, and it happens only when a prediction is withdrawn.
- **The re-check now predicts every 3.x project again for each recorded
  pair** (Design 3b) and walks from each recorded project (Design 3a). Only
  runs that record a reorder pay it; review round 1's 4,336 runs needed at
  most two rounds, and a family has a handful of related projects.
- **Predictions shared with other plan parts.** `family.predicted` is read
  after `plan_links` by other parts of the plan (overrides, locations); they
  must see the final round's predictions only, which restoring and refilling
  the same dictionary gives; the re-check restores the memo after each pair.
- **A second family object** (Design 3a) must not change the active
  family's state: it is built separately and read only for the set of IDs it
  places. It reads more files, from a related project's folder; a project it
  places that the active walk did not is only a name in that set, never
  read into the active family.
- **A walk that reaches further later** (Non-goals): accepted; the error is
  the one `main` makes for every family.
- **A family where the loop runs more than two rounds** is possible in
  principle; criterion 11 asks for a test or the recorded reason, and the
  limit stops loudly past it (Design 5).
- **The re-check converts the active project again by accident.** Guarded by
  Design 2; criterion 5 asserts the active project's ID is absent from
  `family.predicted` after planning.

## Autonomous decisions

- Is the withdraw-and-convert-again loop sound, and how many rounds can it take? / Opus advisor: keep it; it ends because withdrawals only grow, bounded by the related 3.x projects, but not "at most twice"; put the active project's final links in the memo before the re-check, use a new `_Converter` each round, add a hard round limit that fails loudly, and say a withdrawn parent may reorder differently in its own run / Codex: keep it, same bound; compare each recorded original and reordered pair against the completed graph, since the reorder helper returns None when C3 already succeeds / chosen: all of these (Design 2-5 and the safety paragraph) / why: both advisors agreed on the loop and its bound, and each found a separate way the first draft's re-check could give a wrong answer. (Revision 1.)
- Revision 2, cause B: which projects below `R` are re-checked? / all this run placed (revision 1); only those `R`'s own walk places (reviewer) / chosen: `R`'s own walk, after reading `_walk_to` and `read_family` to confirm the walk never goes on past an `upstream` entry, and measuring it (Design 3a) / why: the re-check exists to predict `R`'s own run, which checks exactly those projects.
- Revision 2, cause A: which projects are predicted again? / only those in progress when the reorder was decided (reviewer's `patchA.py`); every 3.x project other than the active one / chosen: every one, predicted again from its own file with `R`'s list as converted (Design 3b) / why: it is the question `R`'s own run asks, while the narrower rule keeps predictions made with the reorder in force; over 2,522 measured pairs the two gave the same output, so the choice costs nothing measurable, and the extra conversions are paid only by runs that record a reorder.
- Revision 2, review item 5: are reorders recorded during a trial conversion re-checked? / keep them (revision 1's code); forget them with the trial / chosen: forget them (Design 3d) / why: they were decided under the trial's assumption, which the memo itself forgets; a project the run really predicts records its pair again outside the trial.
- Revision 2: does the active project's 4.0 form widen `R`'s walk, and is that modeled? / model it by reading the active project as this run writes it; walk the files as they are / chosen: walk the files as they are, and say so (Non-goals, Risks) / why: modeling it would need this run's planned manifest and placements in the second walk; a miss takes two upstream steps between the active project and a project below `R`, and its error is `main`'s.
- Revision 2: the two findings review round 1 sent to a separate change / chosen: Non-goals, each with its seed and why it is separate; the seed-31 one does not belong to TCW-166, whose spec excludes 3.x members / why: the coordinating session files them.

## QA plan (to post)

QA plan

Replaces the QA plan posted with the spec's first revision.

Product change in the request: when migrate predicts whether a related 3.x
parent's list of parents will be reordered by that parent's own migration,
it now asks the question that migration will ask: about the project being
migrated, and about the other projects that migration will find.

1. **The reported load order is the one TCW 4 uses (the original report).**
   Build the five-project family of the spec's Reproduction (3.x projects
   `n1`, `n2`, `n0` migrated; `p` and its child `g` still 3.x). Run `tcw
   migrate --no-jira` in `g`. Expected: its "reads differently in TCW 4"
   section has a D8 line saying `using depth-first order n1, n2, n0, p, g`.
   Then run `tcw migrate --no-jira` in `p` and `tcw validate` in `g`.
   Expected: the warning names the same order.
2. **A project between the two is predicted as the parent's migration will
   see it.** Build seed 150's family (spec, Reproduction, revision 2: far
   projects `n1` migrated, `n0` and `n2` 3.x; `ws` with children `c0` and
   `c1`; `ws/c0/gc`). Run `tcw migrate --no-jira` in `ws/c0/gc`, then in
   `far/n2`, `far/n0`, `ws`, `ws/c0`, `ws/c1`, then `tcw validate` in
   `ws/c0/gc`. Expected: the first run reports no D8 load-order line, and
   `tcw validate` gives no load-order warning. (The current release already
   gets this family right; the first build of this change did not, so this
   scenario checks that the change keeps it right.)
3. **A far parent the workspace's migration cannot see is not held back.**
   Build seed 293's family (spec, Reproduction, revision 2, nothing
   migrated). Run `tcw migrate --no-jira` in `ws`. Expected: no D8
   load-order line (as with the current release; the first build of this
   change reported one naming `n0`). Then migrate `far/n3`, `far/n2`, `far/n1`, `far/n0`, `ws/c0` and
   `ws/c0/gc`, in that order, and run `tcw validate` in `ws`. Expected: no
   load-order warning.
4. **Unchanged when nothing is held back.** The first family with `g`
   naming only `p`. Expected: migrating `g` reports what it reports with the
   current release.

Environment: any machine with this build of `tcw` and git; no Jira account
(`--no-jira`). Not tested by hand: a family needing more than two rounds
(spec, criterion 11), and the two known families the change leaves wrong
(spec, Non-goals: seeds 395 and 31), which are to be fixed by their own
items.
