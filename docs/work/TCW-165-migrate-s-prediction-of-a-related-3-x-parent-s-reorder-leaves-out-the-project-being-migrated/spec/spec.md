# Spec — Migrate's prediction of a related 3.x parent's reorder leaves out the project being migrated

> **Revision 3 (2026-12-15), after the spec review of revision 2.** An
> adversarial review of revision 2 ended NOT DONE with eight findings; this
> revision answers them. What changed:
>
> - **Design 3 is replaced.** Revision 2 filtered the active project's
>   family by the related project's walk (3a) and predicted every 3.x project
>   again inside the active family (3b). The check now asks the related
>   project's own run directly: it reads a second family from that project's
>   folder, as `tcw migrate` run there would, and makes a fresh converter over
>   it with the active project's final links put in. This was the review's
>   proposed alternative; measured, it agrees with `tcw validate` on every
>   pair revision 2's design did, plus a family revision 2's design gets
>   wrong (review finding 3). Revision 2's design is now under Alternatives.
> - The safety paragraph, Goal 1 and the Non-goals say what the check does
>   and does not model (findings 3 and 4); both Non-goals that were too
>   narrow are widened.
> - Design 2's claim about the active project's entry in the predictions was
>   false for an active project with children (finding 5); the entry now
>   stays for the rest of `plan_links` and is removed at its end, and
>   criterion 5 uses a project with children.
> - **The check reads `R`'s own parents as their own runs write them**
>   (Design 3.6, new): measuring the review's alternative over a wider set
>   of families found five runs where it, revision 1 and revision 2's design
>   all get wrong what `main` got right (cause D, below). Four are fixed by
>   this; the fifth is a known defect of `main` that `main`'s own two errors
>   happened to cancel (Non-goals, `seed-s4-571`).
> - Design 3d (forgetting reorders recorded during a trial) is kept, now as
>   Design 3.5, with a test (finding 7): a family found by a wider search
>   (`seed-s4-343`) records, during a trial, a reorder of `p` that the
>   round's final prediction of `p` does not hold; without 3d the check
>   fails it and the run takes a needless second round.
> - Every family is now rebuilt from text kept in the item folder
>   (`../resources/spec-revision-3/`); `gen.py` is named only for the wider
>   measurement, with the setting that rebuilds the review's families
>   (`OFF=1000`) (finding 1).
> - Criterion 10 now covers every pair where the new code withholds
>   anything, over stated family sets, and adds Goal 3 as a check; it is a
>   recorded measurement, not a suite test (finding 2). Criteria 12-13 add
>   families where the related project's walk and the active project's walk
>   differ (findings 3 and 6); criterion 14 tests Design 3.5 and criterion
>   15 cause D.
> - The measurement section says what the generated families cannot
>   exercise (finding 6) and what "agree" does and does not compare
>   (finding 8).
> - The QA plan is replaced (scenario 4 is new).

> **Revision 3.1 (2026-12-16), after the second spec review.** The second
> adversarial review of the spec ended DONE (ready for implement) with five
> text changes to make first, and one alternative it said was not weighed
> fairly. No design round was needed; what changed:
>
> - **TCW-166** (Dependencies): its placement reads `family.predicted`,
>   which this item fills in more places, so Goal 3 and "the same projects
>   by construction" hold only without it; whichever of the two lands
>   second re-runs criterion 10 on the merged code.
> - **Design 3.6 and Goal 1** take `R`'s parents from the pair's `original`
>   list, which includes the parents `extends` entries add (E3, E4) and
>   leaves out one Design 6.1 drops, rather than from `R`'s `parent` and
>   `upstream` entries. Same set on every measured family (checked).
> - **The safety paragraph** names one more exception: the pair being
>   checked comes from this run's prediction of `R`, which `R`'s own run
>   may not make at all.
> - **Migration order** (Design, after the safety paragraph): every claim
>   assumes the rest of the family is migrated parents first, as A8 lists
>   it; other orders can get the D8 report wrong, as on `main` (the guide's
>   contrary sentence is TCW-216). Risks gives the review's timing on wide
>   families in place of "a handful of related projects".
> - **The plan** builds Design 3.1-3.5 first and shows criterion 15 failing
>   before Design 3.6 (Step 7a, 7b); says how to run the measurement
>   scripts without the patch; the README says `run.py`'s output path must
>   be absolute.
> - **Goal 3's measurement** compared console text only; the files written
>   are now compared too (criterion 10.4), and were the same as `main`'s in
>   every pair that withdraws nothing.
> - **The review's alternative** (convert `R` itself in the second family)
>   was measured and is recorded under Alternatives with its numbers; it is
>   not adopted.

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
(`../review/round-1-evidence/gen.py`, one family per seed). **The review ran
it with the environment variable `OFF=1000`**, which `gen.py` adds to the
seed; without it, `gen.py <seed>` builds a different family. The file text
does not depend on the other variable it read (`THREE`, 0.8 or 0.9 in the
review), which only chose which far projects were migrated before the run;
the review's lists of those, and of each family's 3.x projects, are kept in
`../resources/spec-revision-3/families-400.json`, and
`../resources/spec-revision-3/build.py` rebuilds the 400 families from them
(checked: all 2,826 files equal the review's). The families: far projects
`n0`..`n4` in a folder `far/` (each 3.x, some already migrated, each naming
only later ones as `upstream`), a workspace `p` at `ws` with children `c0`,
`c1` and sometimes a grandchild `gc` under `c0`. The method: migrate the
named project, then every other 3.x project of the family, then run `tcw
validate` in the named project, and compare the order its D8 line named with
the order `tcw validate` names (none when it gives no load-order warning).
On the revision-1 branch (`fix/TCW-165` at `7d569e79`) these disagree where
`main` agreed:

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

**The text of every file of these families**, in 3.x form, with the
folders that are separate git repositories, the far projects migrated before
the run (in order), and the runs, is in
`../resources/spec-revision-3/fixtures.json` (entries `seed-86`,
`seed-150`, `seed-175`, `seed-292`, `seed-356`, `seed-293`, `seed-135`).
Seed 292, which the review's evidence folder lacks, is there too. Implement
builds the test fixtures from that text; `gen.py` is not needed for them.

### Reproduction, revision 3: families the spec review found

Built from the text in `../resources/spec-revision-3/fixtures.json`, with
`n1` and `n2` (only an `id`) and `n0` (`upstream: {n1: ../n1, n2: ../n2}`)
migrated first in each, as in the first reproduction:

- **`uc4-other-repo`: a project `R`'s walk finds below `R` that the active
  walk never placed.** `ws` (`p`): `children: {g: g}`,
  `upstream: {n0: ../far/n0, n2: ../far/n2}`; `ws/g`: `parent: {p: ..}`,
  `upstream: {n2: ../../far/n2}`; `other/a`, in its own repository:
  `upstream: {p: ../../ws, n1: ../../far/n1, n0: ../../far/n0, n2: ../../far/n2}`.
  `tcw migrate` in `other/a` (then `ws`, `ws/g`, and `tcw validate` in
  `other/a`): `main` and revision 2's design report `using depth-first
  order n2, n1, n0, p, a`; TCW 4 then uses `n1, n2, n0, p, a`. `p`'s own run
  checks `g` and withholds its reorder, but `a`'s walk crosses only
  `upstream` entries, never places `g`, and revision 2's design (which
  checks only projects of the active family) never looks at it.
- **`shared-below`: the two walks differ and share a project below `R`.**
  As above, but `ws/g` has only `parent: {p: ..}`, and `other/a` has
  `parent: {g: ../../ws/g}`, `upstream: {n2: ../../far/n2}`. `a`'s walk
  places `g`, `p`, and the far projects; `p`'s walk places `g` and the far
  projects but never `a`, which no entry of `p`'s family names. `p`'s
  reorder leaves `g`'s load order as it is and changes `a`'s, so `p`'s own
  run reorders. `main` gets it right (`n2, n1, n0, p, g, a`); revision 1,
  which checked `a`, withholds the reorder and reports `n1, n2, n0, p, g, a`.
- **`upstream-then-parent`: a walk widened by the active project's own
  migration** (Non-goals). `ws` (`r`): `children: {a: a}`,
  `upstream: {n0: ../far/n0, n2: ../far/n2}`; `ws/a`: `parent: {r: ..}`,
  `upstream: {u: ../../u}`; `u` (own repository): `parent: {x: ../x}`;
  `x` (own repository): `upstream: {r: ../ws, n2: ../far/n2}`. `tcw migrate`
  in `ws/a` reports no load-order line; after `ws`, `x` and `u` are migrated,
  `tcw validate` in `ws/a` warns `using depth-first order n1, n2, n0, r, x, u, a`.
  Once `a` is 4.0, `u` is one of its `parents:`, which `r`'s later walk
  follows to `u` and then, across `u`'s `parent` entry, to `x`, which has
  `r` above it; `r`'s run withholds its reorder because of `x`. Every
  variant measured, `main` included, gets this wrong.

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
`:972-998`). Review round 1 and the spec review of revision 2 showed three
ways a check made inside the active project's family disagrees with the
later run it is meant to predict:

- **It checks with links no run will have (cause A).** Projects whose
  conversion was in progress when the reorder was decided keep, in the
  memo, the links decided while the reorder was in force. The later run of
  the reordered project predicts them from their own files, with its list as
  converted.
- **It checks projects the later run never reads (cause B).** It checks
  every project below the reordered project `R` that *this* run placed.
  `R`'s own run checks only the projects its own walk places, which never
  crosses an `upstream` entry after the first step.
- **It misses projects the later run does read, and places projects as
  this run does (cause C, spec review finding 3).** A project below `R`
  that `R`'s walk places and the active walk never placed is not checked at
  all (`uc4-other-repo` above); and the links and the absent projects of
  every graph come from the active family's placement, so a project that
  `R`'s run treats as absent can have parents in the check, and the
  reverse. Revision 2's Design 3a (filter the active family's projects by
  `R`'s walk) fixed cause B and not this.
- **It predicts `R`'s parents itself, where `R`'s run will read them as
  written (cause D, found while measuring this revision).** The migration
  guide migrates parents first, so by the time `R`'s own run happens, each
  project `R` names as a parent or upstream has been migrated by its own
  run, which sees that project's own family. A check that predicts them
  from `R`'s family can get a different list: in `seed-s4-412` (run in
  `ws/c0`; nothing migrated; `far/n0` names `n1` and `n2` as upstream,
  `far/n1` names `n2`; `ws` (`p`) names `n0` and `n2`; `ws/c0` names `p`,
  `n0`, `n2`), `n1` is never placed from `p`'s folder (it is named only by
  `n0`, which `p` reaches across an `upstream` entry), so a prediction of
  `n0` made there sees no conflict and keeps `n0`'s list as `n1, n2`;
  `n0`'s own run places `n1`, finds it below `n2`, and writes `n2, n1`.
  With `n0` as `n1, n2`, `p`'s reorder changes `c0`'s load order and is
  withheld; with `n0` as written, it changes nothing, and `p`'s own run
  reorders. `main` got this family right only because its check left the
  active project out.

## Goals

1. When migrate predicts a related 3.x project `R`'s parents and records
   that `R`'s own run will reorder them, the check made once the active
   project's links are known (`recheck`) withholds the reorder exactly when
   a simulation of `R`'s own run finds that the reorder changes the load
   order of a project below `R`. The simulation: the family that `tcw
   migrate` run in `R` reads (`read_family` from `R`'s folder and its walk),
   with `R` being converted, nothing withheld, the active project's links
   as this run writes them, each of `R`'s parents as converted (the
   projects its `parent` and `upstream` entries name, and those its
   `extends` entries add, less any parent Design 6.1 of TCW-116 drops) as
   its own run will write it (it is migrated first), and every other 3.x
   project of that family predicted afresh by a new converter. What it does
   not model is listed under Non-goals and in the safety paragraph.
2. The active project's reports (D8, D1, the axes each ancestor passes) are
   computed against that prediction.
3. When no prediction is withdrawn, the run's output is byte-for-byte what it
   is on `main`.

## Non-goals

- The ordering rule itself (`order_keeping_values`) and the D8 wording.
- How migrate places family members on this machine (TCW-166).
- Writing any related project's files: they are still only predicted.
- **The check made while a related project is converted** (the first call
  of `_below_graphs`, from `_keep_every_order`; TCW-210). It still looks at
  every project below `R` that this run placed, with this run's links, so a
  far project can still be predicted to keep its list where its own run
  reorders it. Wrong on `main` too, and left as it is. Review round 1's seed
  395 (run in `ws/c0`): the list predicted for `n1` is not the one `n1`'s
  own run writes. Applying the Design 3 check there too would change runs
  that withdraw nothing, which Goal 3 keeps as they are.
- **Projects reached across an `upstream` entry have none of their entries
  placed, whatever their kind** (TCW-211). The active project's walk
  (`tcw/migrate/family.py:178`, `:196`) never goes on from a project reached
  across an `upstream` entry, so neither that project's `upstream` entries
  nor its `parent` or `children` entries place anything. `quiet` returns
  None for a project only those entries name, `links_of` records it as
  absent (`tcw/migrate/config.py:810-834`), and the load order is computed as
  if it had no parents. Review round 1's seed 31 (run in `ws/c0`): `far/n3`,
  reached only as `n1`'s upstream, `n1` being `p`'s upstream, is never
  placed, so it counts as having no parents and the reported order differs
  from TCW 4's. Wrong on `main` too. It is not TCW-166's: that item is about
  where a project named by an already-migrated member is placed. The Design
  3 check is not affected the same way, since it walks from `R`, as `R`'s
  own run does; but the active project's own conversion and reports are.
- **A walk widened by migrations made in between.** `R`'s own run happens
  after this one, when the active project is 4.0 and its former `upstream`
  entries have become `parents:`, which a walk follows on, across every
  entry kind, from the project they name. The check walks the files as they
  are now. One `upstream` entry of the active project followed by one
  `parent` entry is enough to reach a project the check misses
  (`upstream-then-parent` above, where `r`'s later run withholds its
  reorder because of `x` and this run predicts the reorder). The error is
  the one `main` makes for every project (a reorder predicted that the later
  run withholds). Modeling it would mean putting the active project into the
  second family in its 4.0 form, with the placements this run will write
  for its parents (its manifest), which the second walk would then have to
  follow as 4.0's placement does; left for its own item.
- **`R`'s own run is simulated for one round.** `R`'s own run can itself
  withhold, in a second round, the reorder of some project above or below
  it; the simulation never runs `R`'s `recheck`, so it predicts the
  projects of `R`'s family as `R`'s first round would. Where that matters
  it would show in the end-to-end measurement as a pair that disagrees;
  the measurement cannot say how often it happened without changing the
  reported order.
- **`seed-s4-571`: a family `main` gets right only because two of its
  errors cancel.** Built from `fixtures.json`, run in `ws/c0/gc`
  (`far/n3` and `far/n2` migrated, `n2`'s parent being `n3`; `far/n0` and
  `far/n1` each name `n2` as upstream; `ws` (`p`) names `n0` and `n3`;
  `ws/c0` names `p`, `n3`, `n1` and has the child `gc`, which also names
  `n1`). `n2` is reached only as the upstream of `n0` and `n1`, which are
  reached across `upstream` entries, so `gc`'s run never places it and
  computes `gc`'s load order as if `n2` had no parent (TCW-211). `main` also
  predicts that `c0`'s run will reorder `c0`'s parents, which it does not
  (its check of `gc` withholds it); with both errors, `main`'s reported
  order happens to be TCW 4's. This change corrects the second error (it
  withholds `c0`'s reorder, as `c0`'s run does) and so exposes the first:
  it reports `n2, n0, n3, p, n1, c0, gc` where TCW 4 uses
  `n3, n2, n0, p, n1, c0, gc`. Fixing it is TCW-211's work.
- **Reorders predicted after the final round are not checked.** Projects
  converted for the first time after `_convert_settled` returns (inside
  `_below`, `_d1`, and the ordering of A8's lines) may record reorders that
  no `recheck` sees. Every use of those links after the final round reads
  them as sets, never in order: `_below` asks which ancestors pass
  capabilities (`passing`, `tcw/migrate/config.py:1183-1185`), and A8's
  ordering asks which projects are parents (`_parents_first`, `:1331`); the
  load order, D8, D1 and the axes each ancestor passes are computed
  before (`:1103-1111`) from projects
  converted during the round. So such a reorder cannot change any output.

## Design

The active project's final links depend on its related projects' predicted
links (its own reorder check, `_keep_every_order`, reads their order), and a
related project's reorder now depends on the active project's final links.
So the check runs after the conversion, and a withdrawn prediction makes the
conversion run again:

1. **Record each kept reorder.** While converting, `_keep_every_order`
   records, for each project other than the active one whose parents it
   reorders, the pair: the list as converted (the original) and the
   reordered list. (As in revision 1.) Pairs recorded during a trial are
   forgotten with it (Design 3.5).
2. **The active project's final links stay in place for the rest of the
   plan.** After the final round, `_convert_settled` stores the active
   project's final parent links in the predicted-links store (`memo`, which
   is `family.predicted`) under its ID, and `plan_links` removes the entry
   when it returns (in a `finally`), so that `family.predicted` never holds
   the active project once planning is done. Today the entry is removed
   inside `recheck`, and `_below` then calls `links_of` on the active
   project for each of its descendants' graphs (`tcw/migrate/config.py:1183`),
   which converts it again and leaves it in `family.predicted` (spec review
   finding 5: after planning `p` in seed 293, `"p"` is in
   `family.predicted`, on `main` and with revision 2's design). The second
   conversion gives the same set of parents, so no output changes (measured:
   Goal 3 below, with this change in), but it repeats work and contradicts
   what this spec claims.
3. **Check each recorded pair as `R`'s own run would (spec review's
   alternative).** For each recorded pair, `R` being its project, in a
   method of `_Converter` that changes nothing of the active family:
   1. **`R`'s family.** `read_family(R's folder, R, R's own file)`, as
      `tcw migrate` run in `R` reads it (`tcw/migrate/plan.py:480-481`), and
      its walk made in full (`_walk_to("\0")`): `R`'s own entries of every
      kind, then, from each project reached across a `parent` or `children`
      entry, its entries; never further across an `upstream` entry
      (`tcw/migrate/family.py:169-198`, `:299-309`). The member for `R` is
      the one the active family read (`family.quiet(R)`), whose folder and
      file are `R`'s.
   2. **A fresh converter over it.** `_Converter(second family)`, nothing
      withheld, with `R` added to its `converting` set, as `R` is while its
      own run checks it. Its memo (the second family's `predicted`) starts
      empty, except that **the active project's final links** are put in
      under its ID **when `R`'s walk placed the active project on this
      machine**; otherwise `R`'s run would not read it, and neither does the
      check. Every other project's links come from that converter: a
      migrated project's from its file, a 3.x project's predicted afresh
      from its own file, by `R`'s run's placement, with `R`'s list as
      converted in force.
   3. **Compare.** The projects to compare, and their graphs, are that
      converter's `_below_graphs(R, original)`: every project `R`'s walk
      placed on this machine that has `R` among its ancestors, with `R`'s
      list as converted. For each, compare its load order with the
      original list against its load order with the reordered list, with
      that converter's absent projects as missing. The reorder fails if any
      differs. Calling `order_keeping_values` again is not enough: the
      helper returns None whenever C3 already succeeds on the list it is
      given (`:1069-1071`), which says nothing about whether the reorder
      kept every order below. (As in revision 1.)
   4. **Discarded.** The second family and its converter are dropped after
      each pair. The active family's `predicted`, `blockers`, `placed` and
      `read`, and the active converter's caches, are not touched, so a run
      that withdraws nothing is unchanged by the check (Goal 3).
   5. **Reorders recorded during a trial are forgotten with it (revision
      2's Design 3d, kept).** A conversion made inside the active
      converter's `_below_graphs` (the in-round check) is a trial: its
      predictions are forgotten when `_below_graphs` returns
      (`tcw/migrate/config.py:1021-1024`). A reorder it records is forgotten
      too: `_below_graphs` saves `self.reordered` with the memo and restores
      it in the same `finally`. Otherwise `recheck` checks a reorder the
      round's final predictions may not hold: in `seed-s4-343` (run in
      `ws/c0`), `p` is reordered inside a trial, then predicted outside it
      without a reorder; the stale pair fails the check, `p` is withdrawn,
      and the run takes a second round that changes nothing (measured; the
      output is the same either way). A project whose prediction the run
      keeps records its pair again when it is converted outside a trial.
      The re-check's own conversions (Design 3.2) are made by another
      converter and never reach `self.reordered`.
   6. **`R`'s parents as their own runs write them (cause D).** Before the
      comparison, each project in the pair's `original` list (`R`'s
      parents as converted: what its `parent` and `upstream` entries name,
      plus what its `extends` entries add by E3, which turns a listed child
      into a parent, and E4, which adds a project named elsewhere in the
      family; less a parent dropped by Design 6.1 of TCW-116; the parents A8
      lists for `R`), other than the active project, and that `R`'s family
      finds on this machine, is put into the second converter's memo with
      the links its own run gives it: for a migrated project, the links in
      its file; for a 3.x project, the parents a converter over that
      project's own family (`read_family` from its folder, walked in full,
      the active project's final links put in when that walk places it
      here) gives it, after its own parents were put in the same way,
      first. For such a 3.x parent `m`, its parents are not known until it
      is converted, so "its own parents" there means every project its own
      file names under a `parent` or `upstream` entry or in an `extends`
      entry (the projects E3 and E4 can make parents), less a `parent`
      entry that Design 6.1 drops (that project extends `m` as its listed
      child, so it sits below `m` and is migrated after it). One that ends
      up not a parent of `m` is an ancestor of `m` already, by E1 or E2,
      or one `m`'s conversion refuses, so putting it in reads it as its own
      run, made before `m`'s, writes it. The `extends` part is reasoned,
      not measured: the generator writes no `extends` entries, and the
      measured code put in `m`'s `parent` and `upstream` entries only.
      Each such result is cached
      for the rest of the re-check (it does not depend on the pair), and a
      loop reads as no parents. Revision 3 took `R`'s own `parent` and
      `upstream` entries instead of `original`; the two are the same set
      on every measured family, since the generator writes no `extends`
      entries (measured for revision 3.1: in every re-check of the 2,522
      end-to-end pairs and of the dry runs of all three family sets, the
      two sets were equal). Only `R`'s direct parents are put in (as measured). A
      project further up that `R`'s family cannot place stays absent, as
      it does in `R`'s own run, which reads only what its walk places; one
      that `R`'s family does place is predicted by the second converter,
      where `R`'s run would read it as its own run wrote it (safety
      paragraph). The 3.x parents' own conversions are one round each, as
      in Design 3.2, and change nothing of the active family.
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
withhold it. That run reorders only when no project below `R` that its own
walk places changes its load order, each with the links its own converter
gives it. Design 3 builds that walk and that converter from the same files
with the same code, so it compares the same projects. Their links are the
same with these exceptions, each listed under Non-goals or here:

- the active project: the check uses the links this run writes, which is
  what `R`'s run reads from the active project's file, but `R`'s run also
  walks on from the active project's 4.0 `parents:` and `children:`, which
  the check does not (Non-goals, a walk widened);
- any other project migrated, or any file edited, between the two runs;
- `R`'s run's own second rounds (Non-goals), and its parents' own second
  rounds (Design 3.6 runs one round of each);
- a 3.x project above `R`'s parents that `R`'s family places: `R`'s run
  reads it as its own run wrote it, the check predicts it (Design 3.6);
- a 3.x project that is neither above nor below `R` but above a project
  below `R`: the check predicts it as `R`'s run would if it were still
  3.x, but the person may have migrated it first;
- **the pair itself** (revision 3.1, from the second spec review). The
  original and reordered lists come from this run's prediction of `R`,
  made in the active family with `R`'s parents as predicted there; Design
  3 judges that pair against `R`'s parents as their own runs write them
  (Design 3.6). Where `R`'s own run would convert `R` differently, the
  check answers a question `R`'s run never asks. Two ways: whether E1
  finds an `extends` target already inherited through `R`'s parents, and
  where E4 places one it adds (`_add` puts it before the first parent that
  inherits it), both depend on the parents' links, so `R`'s run can build
  a different `original`; and with its parents as
  written, C3 may already find an order for `R`'s list, so `R`'s run
  reorders nothing at all, while the check, given this run's pair, may
  find the reorder harmless and keep it. The second is the C3 half of
  `R`'s decision, which the check does not model (Alternatives: convert
  `R` itself).

So, as far as `R`'s reorder decides it, the load order this run reports for
the active project is the one TCW 4 uses once `R` is migrated, except in
those cases. It is not a guarantee about the whole family: the in-round
check (TCW-210) can still predict that a project keeps its list where its own
run reorders it, and a project the active walk cannot reach is still
predicted with no parents (TCW-211). A withdrawn parent may still get a
different reorder in its own run than any this run tried; that changes the
parent's own order of parents, not the active project's load order, which
that run's check keeps unchanged when its walk reaches the active project.

**Migration order (revision 3.1).** All of the above assumes the rest of
the family is migrated parents first, in the order A8 lists the related 3.x
projects (`docs/upgrading/migration-guide-3.X-to-4.0.0.md:186-189`), which
is the order every measurement here used. Design 3.6 depends on it: it reads
`R`'s parents as their own runs write them, which is true only when they are
migrated before `R`. In any other order, a parent's written list, and so
`R`'s own decision, can differ from what the check assumed, and the D8 line
this run prints can name an order TCW 4 does not use, as it can on `main`.
The guide says that migrating a child first "gives the same files"
(`:598`); that is not true when a parent's written order depends on its
children's links, and is filed as TCW-216. This change makes no claim for
other orders.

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
  memo's predictions of the rest. Fixes cause A, not B or C. Measured
  (revision 2).
- *Revision 2's Design 3a and 3b*: inside the active family, check only the
  projects below `R` that `R`'s walk places (3a), and predict every 3.x
  project again from its file with `R`'s list in force, clearing and
  restoring the active family's memo around each pair (3b). Fixes causes A
  and B. Compared with the chosen design: it misses cause C (the
  `uc4-other-repo` family, measured); it reads and changes the active
  family's memo during the check, where the chosen design reads only a
  second family; and it needs about the same code (it too builds `R`'s
  family, for the walk). On the 2,522 measured pairs both give the same
  orders. Not chosen.
- *Apply the check in the in-round check too.* That is TCW-210; kept
  separate so that this change does not alter runs that withdraw nothing
  (Goal 3).
- *Simulate `R`'s whole conversion and use its result as `R`'s prediction*
  everywhere, not only to decide whether to withhold. That would also cover
  the C3 half of `R`'s decision, but it changes every prediction of every
  run, which Goal 3 forbids; not pursued here.
- *Convert `R` itself in the second family, and withhold whenever the
  result is not the recorded reordered list* (the second spec review's
  proposal; measured for revision 3.1 as `ALT=1` of
  `../resources/spec-revision-3.1/patchF.py`). In Design 3.3, instead of
  comparing load orders below `R`, call `own.convert(other.active)` with
  the Design 3.6 parents put in, and withhold the reorder if the parents it
  returns differ from `reordered`. That asks `R`'s own run its whole
  question, the C3 half included (safety paragraph, "the pair itself"),
  and it still runs only when a reorder is recorded, so Goal 3 is kept.
  Measured against the chosen design:

  | Measurement | Chosen design | This alternative |
  | ----------- | ------------- | ---------------- |
  | 2,522 pairs of `families-400.json`: agree with `tcw validate` | 2,481 | 2,481 (the same pairs, the same first-run order, the same files after every run) |
  | Pairs where `main` agrees and it does not | none | none |
  | Dry runs settled in one round, identical to `main` (400 / g3 / s4) | 2,458 / 896 / 3,672, none differ | 2,458 / 895 / 3,670, none differ |
  | Dry runs that withhold (400 / g3 / s4) | 64 / 30 / 85 | 64 / 31 / 87 (the chosen design's, plus one and two more) |
  | Those runs end to end (g3, 31 runs; s4, 87 runs): agree | 29; 82 | 29; 84 |
  | Of those, where `main` agrees and it does not | none; `seed-s4-571` | none; `seed-s4-571` |
  | Named families (`fixtures.json`, 14 runs): agree | 12 | 12 (the same runs) |

  Where they differ: in `families-s4.json` seed 165, run in `ws` and in
  `ws/c0`, this run predicts `n0`'s list `n1, n4` reordered to `n4, n1`;
  `n0`'s own walk never places `n2` (named only by `n1`, which `n0`
  reaches across an `upstream` entry), so with its parents as written C3
  finds an order and `n0`'s run writes `n1, n4`. The chosen design finds
  the reorder harmless below `n0` and keeps it, and the run reports no
  D8 line where `tcw validate` then warns; the alternative withholds it and
  agrees. In `families-g3.json` seed 76, run in `ws/c0`, the alternative
  again correctly withholds a reorder of `n0` (`n0`'s own run, checked by
  hand, writes `n1, n2` and reports D8), and then reports a D8 order
  (`n3, n2, n1, p, n0, n4, c0`) that is not `tcw validate`'s
  (`n3, n4, n2, n1, p, n0, c0`), where the chosen design reported no line;
  both disagree with `tcw validate` there, the remaining error being
  TCW-211's: `c0`'s walk never places `n2` (named only by `n0` and `n1`,
  each reached across an `upstream` entry), so `c0`'s run does not see
  that `n4` is `n2`'s parent and loads `n4` after it.

  Not adopted in revision 3.1: the rule set for this revision was to adopt
  it only if it is clearly better and changes nothing else measured. It
  agrees with `tcw validate` in two more runs and in none fewer, but it
  changes one other measured output (seed 76, from one wrong answer to
  another), and two runs in 3,757 is not clearly better. It would also
  make the safety paragraph's exception for the pair itself smaller, and
  the code a little shorter (one conversion in place of the comparison
  loop). Recorded for the coordinating session to decide; switching to it
  later changes only Design 3.3 and plan Step 7a.

**Measured before writing this revision** (in memory only, no source file
changed; scripts and output in `../resources/spec-revision-3/`; revision 2's
in `../resources/spec-revision-2/`; every count below is in
`../resources/spec-revision-3/results.log`). `patchE.py` replaces `recheck`
on the branch as it stands (revision 1's code, at `caae892e`) with Design
3.1-3.4; `E3D=1` adds Design 3.5, `ANC=own` Design 3.6, and `FIX5=1`
Design 2. "The chosen design" is `patchE.py` with all three.

*End to end.* Every (seed, project) pair of the review's 400 families
(rebuilt from `families-400.json` with `gen.py` and `OFF=1000`), 2,522 pairs:
each project migrated, then the rest of its family parents first (far
projects highest number first, then `ws`, `ws/c0`, `ws/c1`, `ws/c0/gc`), then
`tcw validate` in it:

| Code | Pairs that agree | Pairs where `main` agrees and it does not |
| ---- | ---------------- | ----------------------------------------- |
| `main` | 2,421 | — |
| revision 1 (`7d569e79`) | 2,473 | 8: seeds 86, 150, 175, 292, 356 (`gc`); 135 (`c0`, `c1`); 293 (`p`) |
| revision 2's design (`patchD.py`) | 2,481 | none |
| `patchE.py` alone (Design 3.1-3.4) | 2,481 | none |
| the chosen design | 2,481 | none |

All three of the last rows agree with `tcw validate` on exactly the same
pairs (`patchD.py`'s figures are revision 2's run over the same rebuilt
families). The pairs still wrong are wrong on `main` too (among them seeds 31
and 395, Non-goals). On the hand-made families (`fixtures.json`):
`uc4-other-repo` agrees only with `patchE.py` and the chosen design (and
revision 1, for the wrong reason); `shared-below` agrees with all but
revision 1; `seed-s4-412` with `main` and the chosen design only;
`seed-s4-343` with all; `upstream-then-parent` and `seed-s4-571` with
none but `main` for the latter (`fixcheck.log`).

*Two more sets.* The spec review's 150 families (`families-g3.json`,
`OFF=20000`) and 600 new ones (`families-s4.json`, `OFF=30000`), both with
80% of far projects left 3.x: every 3.x project dry-run (926 and 3,757
runs), and every run where the chosen design withheld anything (115 runs)
then migrated end to end with it and with `main`. The chosen design agrees
on 111 of the 115, `main` on 1; the one where `main` agrees and the chosen
design does not is `seed-s4-571` (Non-goals). Without Design 3.6 there were
five such runs (`seed-s4-412` and three like it, and `seed-s4-571`), and
revision 1 and revision 2's design get the same five wrong; that is how
cause D was found. These sets were not run end to end for the pairs that
withhold nothing; their first run is byte for byte `main`'s (below), but
the rest of the family is migrated by each code, so the final comparison
could still differ there.

*Goal 3.* Every run of the three sets that the chosen design settles in
one round (withdrawing nothing) prints byte for byte what `main` prints:
2,458 of 2,458, 896 of 896, and 3,672 of 3,672 (runs that record no
reorder, which never call the check, are among them). That comparison is
of the dry run's console text (standard output, standard error and exit
code), not of the files a real run writes. **Revision 3.1 added the files**
(`../resources/spec-revision-3.1/`): each of the 2,522 end-to-end pairs of
`families-400.json` was run again with `main` and with the chosen design,
taking a SHA-256 digest of every file of the family (outside `.git`) after
the first run and again after the last. For each of the 2,458 pairs whose
first run withdraws nothing, the files after the first run are the same as
`main`'s, and so are the files after the whole family is migrated (no
later run of those pairs withdrew anything either). For the 64 pairs whose
first run withdraws something, the files after it differ from `main`'s in
37, as expected: a withdrawn reorder can change the active project's own
reorder.

*Rounds.* No run of any set needed more than two rounds (the most a
first run took: 2, in 64, 30 and 85 runs of the three sets). Revision 2's
search of 1,500 more families (`../resources/spec-revision-2/search.py`)
found none either.

**What these measurements cannot show** (spec review findings 6 and 8).
The generator never makes: far projects with `parent` or `children`
entries; a second workspace; an active project outside `ws`; a project
reached through an `upstream` entry and then another entry (the
`upstream-then-parent` shape); `extends` entries; restricted inheritance
(a parent passing only some axes); a project not on this machine; or a
workspace project already migrated. The hand-made families cover the
third and fourth of these (`uc4-other-repo`, `shared-below`,
`upstream-then-parent`); the rest are covered only by the reasoning above
and the existing tests. "Agree" compares the order
named after `using depth-first order` in the D8 line with the one in `tcw
validate`'s warning; when neither gives one it counts as agreement without
comparing any order, since then C3 found an order and neither command
prints it, so a disagreement in a C3 order would not be seen. It does not
check D1 (Goal 2) at all.

### Dependencies on other items

TCW-166 changes which members migrate places and where; this item reads the
same family, and Design 3 builds a second family from a related project's
folder with the same code. Both touch `tcw/migrate/config.py`, so the review
of whichever lands second covers the combined change.

**They interact through `family.predicted` (revision 3.1, from the second
spec review).** On `fix/TCW-166`, `Family._links_of`
(`tcw/migrate/family.py:375-390` at that branch's `2bf84609`; its implement
round 2, uncommitted when this was written, moves it to `:398-413`) reads
`family.predicted` to decide where a member is placed: `_could_consult`
calls it, and `_settle` uses that to decide whether to place a member or
stop with B20; `_consulted` calls it too. This item puts more into that
dictionary at moments TCW-166's placement can read it:

- Design 2 leaves the active project's final links in `family.predicted`
  while `_below` runs `_walk_to("\0")`. For a 3.x active project those
  links can differ from its `parent` and `upstream` entries: a parent its
  `extends` entries add is in them, and a parent Design 6.1 drops is not.
  So with TCW-166, a placement made after the final round can come out
  differently than with the entries alone.
- In each second family (Design 3.2 and 3.6), the active project's links
  and the links of `R`'s parents are put into that family's `predicted`
  before its converter runs, so with TCW-166 they steer where that
  family's members are placed, which `R`'s own run, reading those projects
  as written files, may or may not match.

So the claims that a run withdrawing nothing is unchanged (Goal 3) and that
the check compares the same projects as `R`'s run "by construction" hold
only without TCW-166. Neither item needs the other to build, but
**whichever of TCW-165 and TCW-166 lands second re-runs criterion 10 (the
comparison with `main` and the Goal 3 byte comparison) on the merged
code**, with `main` meaning the merged base without TCW-165, and records the
result in its own implement round. TCW-210 and TCW-211 are the two
Non-goals above.

## Abstraction litmus test

No operation is added or changed. This is inside `tcw migrate`'s conversion
of configuration files, outside the model and the backend interface.

## Use cases

- **UC-3 (monorepo) and UC-4 (many repositories)**: families with several
  levels of 3.x projects, migrated one project at a time, which is the only
  way `tcw migrate` works (it converts the active project). Every
  reproduction here is such a family: far projects in their own
  repositories, a workspace with children, and (revision 3) a project in
  another repository naming the workspace.
- **S-9 (upgrades, mixed versions)**: a family partway through the 3.x to 4.0
  migration; the reports of each run must match what TCW 4 then does.
- **UC-6 (a project not on this machine)**: a project below `R` that is not
  on this machine is not checked, as before (Design 3.3: "on this
  machine").
- **UC-1**: a project with no related 3.x project records no reorder, runs
  one round, makes no second family, and costs nothing more.

Checklist: (1) Design 3 places projects by the same walk and placement code
migrate already uses, started from a related project's folder; (2) writes
only the active project, as now; (3) reads the same projects, plus the files
a related project's walk reaches, only for a related project with a recorded
reorder; (4) Jira is not involved; (5)-(6) not affected; (7) planning writes
nothing, so stopping changes nothing; (8) no cost for UC-1; (9) no format
change; (10) the tests use three- and four-level families with far projects
in separate repositories, and one project in a repository of its own naming
the workspace.

## Acceptance criteria

Criteria 1-7 are revision 1's and still hold (criterion 5 widened). "The
family is migrated" below means: after the named run, `tcw migrate
--no-jira` in every other 3.x project of the family in the order
`fixtures.json` lists under that run's `rest` (parents first), then `tcw
validate` in the named project. "Agrees" means: the order its D8 line names
after `using depth-first order` is the order `tcw validate`'s load-order
warning names, or the run reports no D8 load-order line and `tcw validate`
gives no load-order warning. "Built from `fixtures.json`" means: each folder
the entry lists written with that text, `git init` in each folder under
`repos`, each project under `premigrate` migrated in order with `tcw
migrate --no-jira`; no copy of any evidence folder, no generator.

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
   entry for `g`, and holds no reorder of `p`. **And** after planning `p` in
   the `seed-293` family (an active project with a child and a grandchild),
   `family.predicted` has no entry for `p` (on `main` it has one).
6. The round limit: with the re-check patched to always fail, the run stops
   with the internal error after (related 3.x projects + 1) rounds.
7. The full suite passes with bare `pytest`.
8. **Cause A.** Each of the families `seed-86`, `seed-150`, `seed-175`,
   `seed-292` and `seed-356`, built from `fixtures.json` in
   `tests/migrate/test_migrate_extends.py`, run in `ws/c0/gc`, then
   migrated: the run agrees with `tcw validate`. The test for `seed-150`
   also fails on the revision-1 code (`7d569e79`); the others may be listed
   with it in one parametrized test.
9. **Cause B.** The families `seed-293` (run in `ws`) and `seed-135` (run
   in `ws/c0`, and separately in `ws/c1`), built the same way: the run
   agrees. For `seed-293`, additionally: after planning `p`,
   `family.predicted["n0"]` lists `n2` before `n1` (the reorder is
   predicted), and the test fails on the revision-1 code.
10. **No regression against `main`, and Goal 3, over stated families.** A
    recorded measurement, not a suite test (it builds and migrates several
    thousand projects; a suite test must stay fast). The implement round
    runs `../resources/spec-revision-3/` scripts against the real code in
    place of `patchE.py` (`runall.sh`, `dry.py`; the README says how) and
    records:
    1. over the 2,522 pairs of `families-400.json` and every pair where the
       new code withholds anything in the families of `families-g3.json`
       and `families-s4.json` (each built with `build.py` and its `OFF`):
       every pair on which `main` agrees also agrees with the new code;
    2. over every 3.x project of the same three family sets, dry-run with
       `tcw migrate --no-jira --dry-run`: every run that the new code
       settles in one round prints byte for byte what `main`'s code prints
       (Goal 3);
    3. the most rounds any run took;
    4. over the 2,522 pairs of 10.1, for each pair whose first run
       withdraws nothing, that the files of the family (a digest of every
       file outside `.git`) after the first run, and after the last, are
       the files `main`'s code leaves (`e2e2.py` in
       `../resources/spec-revision-3.1/` records them).
    The one known exception to 1 is `seed-s4-571` run in `ws/c0/gc`
    (Non-goals). If any other pair or any run fails 1, 2 or 4, implement
    stops and reports it rather than adjusting the check. In the suite, Goal 3 is guarded only by the
    existing tests of `tests/migrate/` passing unchanged.
11. **A second withdrawal (plan Step 9).** Either a test of a family whose
    run needs three rounds (two withdrawals) and whose result agrees with
    `tcw validate` after migration, or, in the implement round, the search
    made for one (how many families, of what shape, at most how many
    rounds) and the reason none could be built. The searches made for this
    revision found none (Measured above); the limit test of criterion 6
    drives the loop past two rounds either way.
12. **Cause C (spec review finding 3).** The family `uc4-other-repo`, built
    from `fixtures.json`, run in `other/a`, then migrated (`ws`, `ws/g`):
    the run agrees with `tcw validate` (both name `n1, n2, n0, p, a`). The
    test fails on `main` (in the measurement it also fails with revision
    2's design, `patchD.py`; it passes on the revision-1 code, which
    withheld the reorder for the wrong reason, the active project).
13. **Two walks that differ and share a project below `R` (spec review
    finding 6).** The family `shared-below`, built from `fixtures.json`,
    run in `other/a`, then migrated (`ws`, `ws/g`): the run agrees with `tcw
    validate` (both name `n2, n1, n0, p, g, a`), and after planning `a`,
    `family.predicted["p"]` lists `n2` before `n0` (the reorder is
    predicted). The test fails on the revision-1 code.

14. **A reorder recorded during a trial is not checked (spec review
    finding 7, Design 3.5).** The family `seed-s4-343`, built from
    `fixtures.json`: planning `ws/c0` calls `recheck` once, and that call
    returns no project (seen by wrapping `_Converter.recheck`, as the
    criterion-6 test patches it). The test fails with `_below_graphs` not
    restoring the recorded pairs (two calls, the first returning `p`).
    Then migrated, the run agrees with `tcw validate`.

15. **Cause D.** The family `seed-s4-412`, built from `fixtures.json`, run
    in `ws/c0`, then migrated (`far/n2`, `far/n1`, `far/n0`, `ws`): the run
    agrees with `tcw validate` (both name `n2, n1, n0, p, c0`). The test
    fails without Design 3.6, on the revision-1 code, and (in the
    measurement) with revision 2's design; it passes on `main`.

## Risks

- **Running the conversion twice** repeats its reads of related projects;
  `Family` caches what it has read and placed, so a second round re-reads
  nothing from disk, and it happens only when a prediction is withdrawn.
- **The re-check reads a second family and predicts every 3.x project of it
  again for each recorded pair** (Design 3). Only runs that record a reorder
  pay it, and measured runs needed at most two rounds. The cost grows with
  the number of projects `R`'s walk places, since each is predicted again.
  Measured by the second spec review on a wide family (one workspace with
  80 3.x children, a reorder of the workspace recorded and then withheld),
  a dry run in `ws/c0` took 1.89 s on `main` and 2.37 s with the chosen
  design; with 40 children 0.63 s and 0.78 s; with 10 children 0.22 s and
  0.27 s: about a quarter more at each size.
  The second family reads files from disk again (it has no cache shared
  with the active family); that is the price of leaving the active family
  untouched.
- **Predictions shared with other plan parts.** `family.predicted` is read
  after `plan_links` only through the converter (`links_of`); they must see
  the final round's predictions only, which restoring and refilling the
  same dictionary gives. The re-check never writes to it.
- **The second family must not change the active family's state** (Design
  3.4): it is built by `read_family`, which makes a new `Family`, and only
  the member for `R` is taken from the active family, read and not changed.
- **A walk that reaches further later** (Non-goals): accepted; the error is
  the one `main` makes for every family.
- **A family where the loop runs more than two rounds** is possible in
  principle; criterion 11 asks for a test or the recorded reason, and the
  limit stops loudly past it (Design 5).
- **The active project converted again after the final round.** Guarded by
  Design 2; criterion 5 asserts the active project's ID is absent from
  `family.predicted` after planning, for an active project with
  descendants (`seed-293`), which is the case that converted it again.
- **Forgetting trial reorders (Design 3.5) hides one that would fail.** A
  reorder made only inside a trial, of a project the round never predicts
  outside one, is used by that trial and never checked. Measured: in five
  runs a pair recorded only during a trial fails the check (seed 150 run in
  `ws/c1`, two runs of the second set, two of the third); in four of them
  the same re-check fails another pair too, so the round is repeated
  anyway, and in the fifth (`seed-s4-343`) the pair is stale; every one
  prints the same output with and without Design 3.5.

## Autonomous decisions

- Is the withdraw-and-convert-again loop sound, and how many rounds can it take? / Opus advisor: keep it; it ends because withdrawals only grow, bounded by the related 3.x projects, but not "at most twice"; put the active project's final links in the memo before the re-check, use a new `_Converter` each round, add a hard round limit that fails loudly, and say a withdrawn parent may reorder differently in its own run / Codex: keep it, same bound; compare each recorded original and reordered pair against the completed graph, since the reorder helper returns None when C3 already succeeds / chosen: all of these (Design 2-5 and the safety paragraph) / why: both advisors agreed on the loop and its bound, and each found a separate way the first draft's re-check could give a wrong answer. (Revision 1.)
- Revision 2, cause B: which projects below `R` are re-checked? / all this run placed (revision 1); only those `R`'s own walk places (reviewer) / chosen: `R`'s own walk / why: the re-check exists to predict `R`'s own run, which checks exactly those projects. (Revision 3 keeps the rule and gets it from `R`'s own family.)
- Revision 2, cause A: which projects are predicted again? / only those in progress when the reorder was decided; every 3.x project other than the active one / chosen: every one / why: it is the question `R`'s own run asks. (Revision 3 keeps the rule, by a fresh converter.)
- Revision 3, spec review finding 3: revision 2's design (3a and 3b inside the active family) or the review's alternative (a converter over `R`'s own family with the active project's links put in)? / chosen: the alternative / why: it compares the same projects as `R`'s run by construction, fixes cause C, which revision 2's design does not (`uc4-other-repo`, measured), agrees with `tcw validate` on every pair revision 2's design did over 2,522 pairs, and leaves the active family's state untouched, which makes Goal 3 hold by construction rather than by restoring a memo (without TCW-166: Dependencies); the code is about the same size.
- Revision 3: in the second family, is the active project's final link list put in always, or only when `R`'s walk places it? / chosen: only when placed on this machine by `R`'s walk / why: otherwise the check would give the active project parents where `R`'s run treats it as absent; it is the same rule as for any other project.
- Revision 3, finding 5: fix the active project's second conversion here, or only correct the claim? / chosen: fix it here (Design 2) / why: two lines (store after the final round, remove in `plan_links`'s `finally`), measured byte-identical to `main` on every one-round run, and it makes the spec's claim and criterion 5 true for an active project with descendants. The pairs recorded after the final round are not re-checked: they can change no output (Non-goals).
- Revision 3, finding 7: keep Design 3d (forget reorders recorded during a trial) with a test, or drop it? / chosen: keep it (Design 3.5), with criterion 14 / why: the wider search found a run (`seed-s4-343`, run in `ws/c0`) where a pair recorded during a trial is stale (the round's final prediction of `p` is not reordered) and fails the check, so without 3d the run withdraws a reorder it never predicted and takes a second round; with 3d it settles in one. A pair that is not stale is recorded again outside the trial, so forgetting loses nothing the round keeps. In the other four runs where a trial-only pair failed, another pair failed in the same re-check and the output is the same either way. A rule that checks only pairs whose reordered list the memo holds at the end of the round would do the same; 3d is what was measured.
- Revision 3, cause D (found by this revision's own measurement): how does the check get `R`'s parents? / predict them in `R`'s family (the review's alternative as first measured: five runs `main` got right go wrong); copy this run's own predictions of them (`ANC=1`: fixed none of the five, since this run cannot place their parents either); predict each as its own run writes it, from its own family, its own parents first (`ANC=own`) / chosen: the last (Design 3.6) / why: the guide migrates parents first, so `R`'s run reads its parents as written; it fixed four of the five and changed nothing else measured (2,522 pairs: same agreement; Goal 3 held on every set). The fifth, `seed-s4-571`, is TCW-211's defect, which `main` hid by a second error this change corrects; it is named as the one exception to criterion 10 rather than worked around, since a workaround would mean predicting a reorder that `c0`'s own run does not make.
- Revision 3, finding 2: what is a suite test and what is a recorded measurement? / chosen: every named family (criteria 1-9, 12, 13) is a suite test built from text; the comparison with `main` and the Goal 3 byte comparison are a recorded measurement / why: the suite has no `main` code to compare against, and the measurement builds thousands of projects.
- Revision 3.1, second spec review: which projects does Design 3.6 put in as their own runs write them? / `R`'s `parent` and `upstream` entries (revision 3); the pair's `original` list / chosen: `original` / why: `R`'s parents in 4.0 are what `original` holds, `extends` parents included and a Design 6.1 drop left out, and A8 lists them as `R`'s parents, so they are migrated before `R`; the two sets were equal in every measured re-check, so no measured result moves. For a 3.x parent's own parents, which are not known before it is converted, the entries of every kind that can make a parent (`parent`, `upstream`, `extends`).
- Revision 3.1, second spec review: adopt the alternative of converting `R` itself in the second family? / chosen: no; recorded under Alternatives with its numbers / why: the rule given was to adopt it only if it is clearly better and changes nothing else measured; it agrees in two more runs of 3,757 and none fewer, but changes one other measured run (seed 76 of `families-g3.json`, from one wrong answer to another). It is the better-founded question, so the decision is put to the coordinating session.
- Revision 3.1, second spec review: how is the interaction with TCW-166 handled? / chosen: state it under Dependencies and require that whichever item lands second re-runs criterion 10 on the merged code / why: the interaction is real (TCW-166's placement reads `family.predicted`), but neither item can measure it before both exist.
- Revision 3: the findings that need a separate change: the walk widened by the active project's migration (Non-goals), and `R`'s run's own rounds (Non-goals) / chosen: listed for the coordinating session to file, with TCW-210 and TCW-211 already filed / why: each is wrong on `main` too and none is the reported defect.

## QA plan (to post)

QA plan

Replaces the QA plan posted with the spec's second revision.

Product change in the request: when migrate predicts whether a related 3.x
parent's list of parents will be reordered by that parent's own migration,
it now asks the question that migration will ask: about the project being
migrated, and about the projects that migration will find from its own
folder.

1. **The reported load order is the one TCW 4 uses (the original report).**
   Build the five-project family of the spec's Reproduction (3.x projects
   `n1`, `n2`, `n0` migrated; `p` and its child `g` still 3.x). Run `tcw
   migrate --no-jira` in `g`. Expected: its "reads differently in TCW 4"
   section has a D8 line saying `using depth-first order n1, n2, n0, p, g`.
   Then run `tcw migrate --no-jira` in `p` and `tcw validate` in `g`.
   Expected: the warning names the same order.
2. **A project between the two is predicted as the parent's migration will
   see it.** Build the `seed-150` family from the spec's `fixtures.json`
   (far project `n1` migrated, `n0` and `n2` 3.x; `ws` with children `c0`
   and `c1`; `ws/c0/gc`). Run `tcw migrate --no-jira` in `ws/c0/gc`, then
   in `far/n2`, `far/n0`, `ws`, `ws/c0`, `ws/c1`, then `tcw validate` in
   `ws/c0/gc`. Expected: the first run reports no D8 load-order line, and
   `tcw validate` gives no load-order warning. (The current release already
   gets this family right; the first build of this change did not.)
3. **A far parent the workspace's migration cannot see is not held back.**
   Build the `seed-293` family (nothing migrated). Run `tcw migrate
   --no-jira` in `ws`. Expected: no D8 load-order line. Then migrate
   `far/n3`, `far/n2`, `far/n1`, `far/n0`, `ws/c0` and `ws/c0/gc`, in that
   order, and run `tcw validate` in `ws`. Expected: no load-order warning.
4. **A project in another repository.** Build the `uc4-other-repo` family:
   the first family plus a project `a` in a repository of its own that
   names `p` and the three far projects as upstream. Run `tcw migrate
   --no-jira` in `a`. Expected: a D8 line saying `using depth-first order
   n1, n2, n0, p, a` (the current release says `n2, n1, n0, p, a`). Then
   migrate `ws` and `ws/g`, and run `tcw validate` in `a`. Expected: the
   warning names `n1, n2, n0, p, a`.
5. **Unchanged when nothing is held back.** The first family with `g`
   naming only `p`. Expected: migrating `g` reports what it reports with the
   current release.

Environment: any machine with this build of `tcw` and git; no Jira account
(`--no-jira`). Not tested by hand: a family needing more than two rounds
(spec, criterion 11), and the known families the change leaves wrong (spec,
Non-goals: seed 395, TCW-210; seed 31, TCW-211; and `upstream-then-parent`,
a walk widened by the project's own migration).
