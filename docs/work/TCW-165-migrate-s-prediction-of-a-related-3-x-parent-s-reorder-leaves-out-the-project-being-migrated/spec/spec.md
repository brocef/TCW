# Spec — Migrate's prediction of a related 3.x parent's reorder leaves out the project being migrated

## Capability changes

None. `tcw.capabilities/cli/migrate-a-tcw-3-x-project-to-tcw-4` already
promises "every report of what ... reads differently in TCW 4"; this makes
one such report true. No taxonomy change.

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

## Problem

`_Converter._below_graphs` (`tcw/migrate/config.py:960-982`) lists each
family project that has the predicted project among its ancestors, with its
4.0 parent links, for `order_keeping_values` to check
(`tcw/migrate/config.py:1050-1053`). Its loop skips every project in
`self.converting` (`:972-974`): the projects whose conversion has started and
not returned. `convert` adds the project it converts to that set
(`:849`), and `plan_links` converts the active project first
(`:1057-1058`), so the active project is always in it while any related
project is predicted. Its links are not known yet at that moment, which is
why the docstring (`:962-964`) gives for leaving it out.

The prediction is meant to say what the related project's own `tcw migrate`
will later do (`_Converter` docstring, `:791-793`; Design 6.1 of TCW-116).
That later run reads the active project as already migrated, with its links
written, and checks it (`:812-815`, `:972-978`). So the two runs can decide
differently, and the active project's reports (its D8 at `:1063-1066`, and
everything computed from its load order: the axes its ancestors pass at
`:1068-1070`, D1 at `:1067`) are computed against an order of the parent's
list that TCW 4 never uses.

The same holds for every other project in `converting`: a 3.x project
between the active one and the predicted one, whose conversion is in
progress further up the call stack.

## Goals

1. Migrate predicts a reorder of a related 3.x project's parents only when
   that reorder keeps the load order of every family project below it on
   this machine, **including the project being migrated and any project
   whose conversion was in progress**, each with its links as this run
   converts them.
2. The active project's reports (D8, D1, the axes each ancestor passes) are
   computed against that prediction.
3. When no prediction is withdrawn, the run's output is byte-for-byte what it
   is today.

## Non-goals

- The ordering rule itself (`order_keeping_values`) and the D8 wording.
- How migrate places family members on this machine (TCW-166).
- Writing any related project's files: they are still only predicted.

## Design

The active project's final links depend on its related projects' predicted
links (its own reorder check, `_keep_every_order`, reads their order), and a
related project's reorder now depends on the active project's final links.
So the check runs after the conversion, and a withdrawn prediction makes the
conversion run again:

1. **Record each kept reorder.** While converting, `_keep_every_order`
   records, for each project other than the active one whose parents it
   reorders, the pair: the list as converted (the original) and the
   reordered list.
2. **Put the active project's final links in place.** After
   `convert(family.active)` returns, its final parent links are stored in the
   predicted-links store (`memo`, which is `family.predicted`) under the
   active project's ID before anything is checked. Without that,
   `links_of(active)` (`tcw/migrate/config.py:803-825`) finds no entry and
   converts the active project again inside the check, with different
   predictions in force. The entry is removed again once the check is done,
   so that the active project never appears among the predictions other plan
   parts read.
3. **Check each recorded pair against the completed graph.** Now every
   project's links are known: the active one's from this conversion, the
   others' from the predictions, and nothing is in `converting`. For each
   recorded pair, take every project below the reordered one that
   `_below_graphs` lists (the active project and every project that was in
   progress included), and compare that project's load order with the
   original list against its load order with the reordered list. The
   reorder fails the check if any of them differs. Calling
   `order_keeping_values` again on the links as they now stand is not
   enough: the memo already holds the reordered list, and the helper
   returns None whenever C3 already succeeds on the list it is given
   (`tcw/migrate/config.py:1028`), which says nothing about whether the
   reorder kept every order below.
4. **Withdraw and convert again, in a new round.** If any recorded pair
   fails, add its project to a set of projects whose reorder is not
   predicted (they keep their parents as converted, which is what their own
   migration will write while any project below them would change). Then
   start a new round: restore `family.predicted` to what it held before the
   first round, and convert the active project again with a **new
   `_Converter`** over it, so that the blockers, the converter's own caches
   (`absent`, `busy`, `converting`), the recorded pairs and every prediction
   start empty. Repeat until a round withdraws nothing.
5. **The loop ends, and is held to a hard limit.** A withdrawn project is
   never reordered again, so it is never recorded again, and every round
   that does not end the loop withdraws at least one project not withdrawn
   before. The set only grows and holds only related 3.x projects, so there
   are at most (the number of related 3.x projects + 1) rounds. There is no
   smaller bound: one withdrawal can change the active project's own
   reorder, which can make another related project's reorder fail. The
   loop counts its rounds, and a round past that limit stops the run with an
   internal error naming the projects withdrawn so far, rather than running
   on; reaching it would mean the reasoning above is wrong.
6. `plan_links` computes D8, D1 and the rest from the final round only.

Why withdrawing is safe even if the later run would reorder after all: the
later run reorders only when no project below changes its load order, so
whichever it decides, the load order migrate reported for the active project
is the one TCW 4 uses. A withdrawn parent may still get a different reorder
in its own run (that run sees the whole family migrated, and may find an
order this run could not predict), but that changes the parent's own order
of parents, not the active project's load order, which that run's check
keeps unchanged. Predicting a reorder that the later run will not make,
which is today's behavior, has no such guarantee.

Alternatives considered:

- *Use the active project's parents as converted so far* inside
  `_below_graphs`. One pass, but the list is incomplete at that moment
  (`extends` entries add parents later, `tcw/migrate/config.py:873-875`, and
  the active project's own reorder comes last), so it can still disagree.
- *Never predict a reorder of a project that has a project in progress
  below it.* Simple and safe, but it withdraws reorders the later run would
  make, so the active project's D8 could report an order problem TCW 4 will
  not have.

### Dependencies on other items

TCW-166 changes which members migrate places and where; this item reads the
same family. Neither needs the other. Both touch `tcw/migrate/config.py`, so
the review of whichever lands second covers the combined change.

## Abstraction litmus test

No operation is added or changed. This is inside `tcw migrate`'s conversion
of configuration files, outside the model and the backend interface.

## Use cases

- **UC-3 (monorepo) and UC-4 (many repositories)**: families with several
  levels of 3.x projects, migrated one project at a time, which is the only
  way `tcw migrate` works (it converts the active project). The reproduction
  is such a family.
- **S-9 (upgrades, mixed versions)**: a family partway through the 3.x to 4.0
  migration; the reports of each run must match what TCW 4 then does.
- **UC-1**: a project with no related 3.x project records no reorder, runs
  one round, and costs nothing more.

Checklist: (1) places nothing; (2) writes only the active project, as now;
(3) reads the same projects; (4) Jira is not involved; (5)-(6) not
affected; (7) planning writes nothing, so stopping changes nothing; (8) no
cost for UC-1; (9) no format change; (10) the tests use a three-level
family.

## Acceptance criteria

1. With the reproduction's family, `tcw migrate --no-jira` in `g` reports a
   D8 line containing `using depth-first order n1, n2, n0, p, g` (today:
   `n2, n1, n0, p, g`).
2. After that, `tcw migrate --no-jira` in `p` and then `tcw validate` in `g`:
   the load-order warning names the same order, `n1, n2, n0, p, g`.
3. The test of criterion 1 fails on `main` before the change.
4. A family where the related project's reorder does not change the active
   project's load order (the reproduction without `g`'s `upstream: n2`, so
   that `g` has `p` as its only parent) gives the same output as today:
   check by running the existing tests in
   `tests/migrate/test_migrate_extends.py`, all of which must pass
   unchanged, and one new test asserting that in that family the reorder of
   `p` is still predicted (`family.predicted["p"]` lists `n2` before `n0`
   after planning `g`).
5. After planning `g` in the reproduction's family, `family.predicted` has no
   entry for `g`, and `family.predicted` holds no reorder of `p`.
6. The round limit: a unit test that makes the re-check always fail (by
   patching it) sees the run stop with the internal error after (related 3.x
   projects + 1) rounds, not loop forever.
7. The full suite passes with bare `pytest`.

## Risks

- **Running the conversion twice** repeats its reads of related projects;
  `Family` caches what it has read and placed, so a second round re-reads
  nothing from disk, and it happens only when a prediction is withdrawn.
- **Predictions shared with other plan parts.** `family.predicted` is read
  after `plan_links` by other parts of the plan (overrides, locations); they
  must see the final round's predictions only, which restoring and refilling
  the same dictionary gives.
- **A family where the loop runs more than two rounds** is possible (a
  withdrawal changes the active project's own reorder, which withdraws
  another). The loop is bounded by the number of related 3.x projects + 1
  and stops loudly past it (Design 5); a test with two related 3.x parents
  covers a second withdrawal if one can be built, and the plan says so if
  not.
- **The re-check converts the active project again by accident.** Guarded by
  Design 2; a test asserts the active project's ID is absent from
  `family.predicted` after planning.

## Autonomous decisions

- Is the withdraw-and-convert-again loop sound, and how many rounds can it take? / Opus advisor: keep it; it ends because withdrawals only grow, bounded by the related 3.x projects, but not "at most twice"; put the active project's final links in the memo before the re-check, use a new `_Converter` each round, add a hard round limit that fails loudly, and say a withdrawn parent may reorder differently in its own run / Codex: keep it, same bound; compare each recorded original and reordered pair against the completed graph, since the reorder helper returns None when C3 already succeeds / chosen: all of these (Design 2-5 and the safety paragraph) / why: both advisors agreed on the loop and its bound, and each found a separate way the first draft's re-check could give a wrong answer.

## QA plan (to post)

QA plan

Product change in the request: when migrate predicts whether a related 3.x
parent's list of parents will be reordered, it includes the project being
migrated.

1. **The reported load order is the one TCW 4 uses.** Build the five-project
   family of the spec's Reproduction (3.x projects `n1`, `n2`, `n0`
   migrated; `p` and its child `g` still 3.x). Run `tcw migrate --no-jira`
   in `g`. Expected: its "reads differently in TCW 4" section has a D8 line
   saying `using depth-first order n1, n2, n0, p, g`. Then run
   `tcw migrate --no-jira` in `p` and `tcw validate` in `g`. Expected: the
   warning names the same order.
2. **Unchanged when the reorder affects nothing below.** The same family with
   `g` naming only `p`. Expected: migrating `g` reports what it reports with
   the current release.

Environment: any machine with this build of `tcw`; no Jira account
(`--no-jira`). Not tested by hand: a family with two related 3.x parents,
which the automated tests cover if one can be built.
