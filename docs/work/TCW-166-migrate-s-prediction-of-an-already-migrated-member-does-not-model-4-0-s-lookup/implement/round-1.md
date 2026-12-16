# Implement round 1

This item changes TCW's own code, so it was worked in the worktree on branch
`fix/TCW-166` without driving the lifecycle through the `tcw` CLI; the lead
session moves the ticket. The code is commit `1bf8fea4`.

## What was done

1. **Tests first** (`tests/migrate/test_migrate_family_lookup.py`). Each
   fixture that names TCW 4's answer checks it against TCW 4 itself
   (`FsProjectRegistry.open(...).project_folder(...)`) before checking
   migrate. Run against the unchanged code: **8 failed, 5 passed**.
   - Failed for the reason the spec gives:
     `test_an_entry_only_in_a_migrated_members_ancestors_manifest`
     (criterion 1) and `test_a_relative_entry_read_from_a_linked_worktree`
     (criterion 2) both recorded B5 (`project 'x' is not on this machine, and
     this run must read it; ...`);
     `test_m6_writes_an_entry_a_migrated_ancestors_manifest_would_overrule`
     (criterion 4) printed `A12 .../ws/m/.tcw/tcw-manifest.yaml: 'x' is found
     at .../ws/x by the search from .../ws/a, but ...`; the four cases of
     `test_conflicting_copies_across_read_orders_block` (criterion 5a)
     recorded no blocker (`[] == ['B20']`); and
     `test_copies_the_two_manifests_agree_on_do_not_block` (criterion 5a,
     second half) recorded B5.
   - Passed, as expected: `test_a_relative_entry_naming_a_repository_is_read_as_written`
     (criterion 3: on main the plain join of `../../x` already lands on
     `elsewhere/x`, which is where TCW 4 reads it as written; the plan
     allowed either result), the two M6 tests that must not change
     (criterion 5, and an agreeing entry), the premise test of B20 (below),
     and `test_an_answer_is_kept_once_given` (criterion 5b).
   - Mutation checks after the fix: the 5b test goes red (`far/x` instead of
     `ws/x`) when `_edges` decides each answer afresh instead of using the
     kept one; the B20 tests go red when the check never blocks; the
     re-record test (step 5 below) goes red when the re-record line is
     removed.
2. **One rule for an entry's folder** (`tcw/store/project.py`). The bodies of
   `_locator_path` and `_worktree_copy` moved to module-level
   `entry_config_path(source_config, written, url, anchors)` and
   `worktree_copy(resolved, anchors)`; the methods are one-line wrappers. The
   order `_family` reads manifests in moved to module-level
   `family_order(project_id, links, read_order)` and
   `projects_below(...)` (the old `_below` method), so migrate shares the
   ordering code rather than copying it, as the plan suggested.
3. **`manifest_entries_4(folder, anchors)`** (`tcw/migrate/family.py`)
   resolves each entry with `entry_config_path` for the active project's
   worktree, and reads the personal manifest where TCW 4 does
   (`personal_file`, which falls back to the main checkout's in a linked
   worktree). `clone_entries` passes the active project's anchors.
4. **A migrated member's relatives placed as TCW 4 places them**
   (`Family._edges`, `_climb`, `_answer`, `_decide`, `_consulted`,
   `_in_passing`). For a 4.0 member `M`, a project `X` it names is answered
   once per `(X, M)` for the run (`Family.answers`) by: `M`'s own manifests;
   the manifests of the 4.0 projects `family_order` gives over the projects
   read so far (`Family.order`, the 4.0 projects in the order read, with the
   active project first for its links); the search; and, when the search
   finds nothing, the manifests reached in passing, breadth first (a 4.0
   holder first, then a 3.x copy, which migrate can read, then a folder not
   on this machine, as TCW 4 orders them since TCW-169). `M`'s parents are
   answered in the order listed, each 4.0 one read with its own parents
   before the next (`_climb`, modelling `_walk_up`); a 3.x parent is not
   read there, as TCW 4 reads nothing of or above it.
5. **B20** (`Family._settle`). After all of `M`'s named projects are
   answered, for each one `M`'s own manifests did not place: if the
   manifests of two 4.0 projects that are `M`'s ancestors or below `M`,
   among every project placed, read or answered so far, place `X` at two
   different folders (compared by device and inode) that each declare `X`,
   B20 is recorded with the spec's wording and the answer becomes
   `conflict` (`Placed.here` is false; `member` and `quiet` return None
   with no B5). The blocker's location is `M`'s `.tcw/tcw-manifest.yaml`,
   the file its fix names. A walk that finds the key settled re-records
   the blocker if `blockers` was set back to an earlier list in between
   (`test_b20_comes_back_after_the_blockers_are_set_back`; see TCW-165
   below). `Blocker`'s docstring range is now B1-B20.
6. **M6** (`tcw/migrate/config.py`). `plan_links` fills the new
   `Links.consulted`: the 4.0 projects among the active project's converted
   ancestors (its load order) and the projects of the family whose
   converted links lead up to it by any parent link (`_consulted`).
   `plan_manifests` takes the family and that list; at both places M6
   leaves an entry out, it now also requires that none of their manifests
   places the project at another folder (`_overruled`).
7. **Documentation** (entries from `.tcw/tcw-config.yaml`): changelog and
   release-notes entry files under `upcoming/`; the migration guide's
   blocker list (B20) and its "Migrating related projects" introduction
   (when an entry is kept); S-9 in `docs/development/use-cases.md`. Not
   fired: README, CONTRIBUTING, the Jira guide, skills, configure
   references (no key changed), examples, documentation layout. No
   capability record changes, as `capabilities.yaml` declares.
8. **By hand**, with the worktree's `.venv/bin/tcw` in throwaway folders:
   QA scenario 1 wrote `.tcw/tcw-manifest.yaml` with `x: path: ../x`, no
   A12, and `tcw project path x` printed `.../ws/x`, exit 0. QA scenario 3
   (with `kid` for `c`, see below) refused with exit 3 and
   `B20 .../ws/m/.tcw/tcw-manifest.yaml: project 'x' is placed at .../far/x
   by .../ws/g/.tcw/tcw-manifest.yaml and at .../other/x by
   .../ws/kid/.tcw/tcw-manifest.yaml; which TCW 4 uses depends on the order
   it reads them; add an entry for 'x' to .tcw/tcw-manifest.yaml in
   .../ws/m (or remove one of the two), then run 'tcw migrate' again`;
   after adding `x: ../../far/x` to `ws/m`'s manifest, the dry run had no
   blocker and exit 0. Scenario 2 is covered by the automated tests, as the
   QA plan says.

## Test result

`tests/migrate/test_migrate_family_lookup.py`: 14 passed.
`tests/test_ownership_sweep.py`: 19 passed.

Whole suite, run from the worktree root as CI runs it
(`PATH="$PWD/.venv/bin:$PATH" pytest -p no:cacheprovider -rf -q`), last run
after the final change:
`9713 passed, 118 skipped in 1160.22s (0:19:20)`, no FAILED or ERROR lines.

The run before it ended `1 failed, 9712 passed, 118 skipped`:
`tests/test_ownership_sweep.py::test_every_writer_caller_is_listed_with_its_check_or_reason`,
"a new caller: list it", for `migrate/family.py:Family._climb` and
`migrate/family.py:Family._settle`. That test matches calls by method name
(here `.add`), not by what they are called on. Both calls are on the
family's own sets (`_climbed.add`, `_settled.add`), not on a store, so both
were added to `WRITER_CALLERS` with the reason "not a store", next to the
other migrate entries, as TCW-165 does for `_convert_settled`. A first full
run was also stopped part way through, to add the B20 re-record (step 5)
before it finished.

## What the plan or spec got wrong

- **The spec's ID `c` is reserved.** TCW 4 refuses a project with ID `c`
  (`RESERVED_PROJECT_IDS = {"t", "c", "w", "local"}`), so criterion 5a's
  child is `kid`. **QA scenario 3 names `ws/c` too; whoever runs qa must
  use another ID.**
- **Criterion 5a's fixture, taken literally, is not order-dependent in TCW
  4.** With `m`'s parents `[g, x]` (reproduction 1's order), commands run
  in `m`, `g` and `kid` all gave `far/x`: TCW 4's walk up always reads `g`
  before it asks for `x`, and ancestors come before lower projects. With
  `[x, g]` the answer does differ: run in `g`, `far/x`; run in `kid`,
  `other/x`; run in `m`, not found. `test_tcw_4s_answer_depends_on_the_read_order_in_this_fixture`
  records that premise, and the B20 test runs both parent orders; the spec's
  rule blocks both (a command run in another parent of `m` that reads `kid`
  but not `g` would reach `other/x`).
- **The plan left out when migrate reads a member's parents.** Step 4 said
  to consult "the ancestors read so far", but migrate's walk read `g` only
  after placing all of `m`'s named projects, so reproduction 1 would still
  have failed. `_climb` was added to read them as TCW 4's walk up does.
- **The B20 check cannot run when the answer is given.** `M`'s children
  (such as `kid`) are answered after its parents, so the check runs once
  every project `M` names is answered (`_settle`), and `member` and `quiet`
  look at the placement before `read`, since `_climb` may already have read
  the project B20 then names.
- **"The projects below" for M6.** The plan said to use `Links.below`,
  which holds only projects that inherit capabilities. TCW 4's `_family`
  takes every project below by any parent link, so `_consulted` computes
  that list.
- **Line numbers.** Main had moved since the spec: `_locator_path` was at
  `:1466` (spec `:1451`), `_family` at `:2059`, `_below` at `:2128`,
  `_answer` at `:2152`, `plan_links` at `:1051`, the M6 lines at
  `:578-589` as stated. TCW-171's `_declares_a_project` is called by the
  moved rule unchanged. TCW-169's in-passing copy fallback is modelled in
  `_in_passing` (see step 4).
- **Where B20 is listed.** The plan's `grep '"B19"'` finds only
  `tcw/migrate/plan.py`; codes are not listed in one table, so B20 went into
  `Blocker`'s docstring range and the migration guide.

## Notes for review and qa

- **Combined with TCW-165.** TCW-165's reorder prediction (branch
  `fix/TCW-165`, `_convert_settled` in `tcw/migrate/config.py`) calls
  `family._walk_to("\0")`, `family.quiet` and `family.placed` inside
  `_below_graphs`, and between rounds sets `family.predicted` and
  `family.blockers` back to what they were. With this change the walk also
  reads 4.0 ancestors early (`family.read`, `family.order`), keeps answers in
  `family.answers` that are **not** set back between rounds, and may add
  B20 to `family.blockers`. A B20 dropped by the reset is recorded again on
  the next walk (tested above). `Family._links_of` reads
  `family.predicted` for a 3.x project's links, so a round's predictions
  can change which projects count as above or below a member; answers given
  in an earlier round are kept. `plan_links` also gains a `_consulted` call
  after `_below`. The review of whichever lands second should check these.
- **B20 is recorded when the walk places the project, not only when a
  conversion reads it** (unlike B5). QA scenario 3 needs that: nothing in
  that migration reads `x`. So a family with two conflicting copies of a
  project the migration never needs still stops; the spec accepts this
  cost (Risks).
- **The active project's links** in `family_order` are its predicted links
  when `config.predict_links` has made them, else its 3.x `parent` and
  `upstream` entries. Its own future manifest is not consulted (it is not
  written yet), so a lookup TCW 4 would decide from it is predicted from the
  search instead.
- **Placed folders are now resolved paths** for manifest entries
  (`entry_config_path` resolves symbolic links, as TCW 4 does); before, they
  were the joined path, normalised.
- **A pre-existing ordering problem in the suite, not from this change.**
  Running `tests/migrate/test_migrate_execute.py` or
  `tests/migrate/test_stale_progress_advice.py` before
  `tests/test_project_lookup.py` in one pytest process fails 5 lookup tests
  (`test_the_personal_manifest_decides_before_the_shared_one` and four
  others). The same happens with main's source restored, so it is not from
  this change; CI's full order does not show it. No item filed yet.

## Records changed

None (`capabilities.yaml`: `changed: []`, as the spec says).

## Rejections answered

None; this is the first round.

## Autonomous decisions

From the spec:

- How should migrate model TCW 4's lookup for an already-migrated member,
  and what about read order? / Opus advisor: model TCW 4's order exactly,
  answers kept once given, block where the answer depends on read order /
  Codex: the same, and test conflicting copies across read orders / chosen:
  exact order, kept answers, B20 (Design 2) / why: both advisors agreed.

Made in this round:

- **M6 is narrowed to a disagreeing entry.** Spec Design 3 writes the
  entry when any consulted manifest has an entry for the project; this
  writes it only when that entry names another folder than the one the
  search finds. An agreeing entry gives TCW 4 the same folder, so the
  outcome is identical, and M6 exists to avoid entries that change nothing.
  Tested by `test_m6_leaves_an_entry_out_that_an_ancestors_manifest_agrees_with`.
- **Below by any parent link** for both the lookup and M6, rather than
  `Links.below`, to match `_family`.
- **The personal manifest of a migrated member is read where TCW 4 reads
  it** (`personal_file`), as part of "the same manifests".
- **B20 at placement, and kept across a reset of `blockers`**, as above.
- **`kid` for `c`**, and **parents `[x, g]` added** to the B20 fixture, as
  above.
