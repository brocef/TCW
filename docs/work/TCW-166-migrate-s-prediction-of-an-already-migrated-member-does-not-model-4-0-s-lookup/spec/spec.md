# Spec — Migrate's prediction of an already-migrated member does not model 4.0's lookup

## Capability changes

None. `tcw.capabilities/cli/migrate-a-tcw-3-x-project-to-tcw-4` promises the
run says what it will change and what reads differently in TCW 4; this makes
its placements agree with TCW 4's. No taxonomy change.

## Reproduction

Run on `main` at `90ce0fb3`, in throwaway folders. In each case the active
project `a` is 3.x, and the related project `m` is already migrated (4.0).

1. **An entry only in an ancestor's manifest.** `ws/m` declares parents
   `g` and `x`; `ws/g` (found by the search, beside `m`) has a manifest
   placing `x` at `../../far/x`, where a 4.0 `x` is; `m`'s own manifest has
   no entry for `x`. `a` (`ws/a`) names `m` as its parent.
   `read_family(a, ...).member("x", ...)` returns None and records B5:
   `project 'x' is not on this machine, and this run must read it; put the project at .../ws/x`.
   TCW 4, asked from `m` (`FsProjectRegistry.open(ws/m).project_folder("x", ws/m)`),
   finds `.../far/x`.
2. **A relative entry read from a linked worktree.** A repository `code/r`
   holds `a` (3.x) and `m` (4.0, parent `x`, manifest `x: ../../x`); a 4.0
   `x` is at `code/x`, beside the repository. A linked worktree of `r` is at
   `elsewhere/w`. From `elsewhere/w/a`, migrate's `member("x", ...)` returns
   None with B5; TCW 4 from `elsewhere/w/m` finds `code/x`, because a
   relative path leaving a linked worktree is read beside the main checkout
   (TCW-107 Design 4.3).
3. **M6 drops an entry a 4.0 ancestor's manifest overrules.** `ws/a` (3.x)
   names parent `m` (`../m`) and upstream `x` (`../x`); `ws/m` (4.0) has a
   manifest placing `x` at `../../far/x`; both `ws/x` and `far/x` hold a 4.0
   `x`. `tcw migrate --no-jira` in `a` writes no `.tcw/tcw-manifest.yaml`
   (M6: the search from `a` finds `ws/x`, the folder `a`'s 3.x entry names),
   then reports under "needs attention":
   `A12 .../ws/m/.tcw/tcw-manifest.yaml: 'x' is found at .../ws/x by the search from .../ws/a, but .../ws/m/.tcw/tcw-manifest.yaml places it at .../far/x; add an entry for 'x' to .tcw/tcw-manifest.local.yaml in .../ws/a ...`
   and afterwards `tcw project path x` in `a` exits 1 with the same message.
   Writing the entry the 3.x file gave (`x: ../x`) would have avoided it.

## Problem

A migration must know where each related project is, and reads it there. For
a project already migrated, `_edges` (`tcw/migrate/family.py:268-296`) places
each project it names by:

1. its own two manifests, `manifest_entries_4(member.folder)` (`:283`);
2. else the search from it, through the active project's worktree (`:289-292`).

TCW 4's lookup (`FsProjectRegistry._answer`, `tcw/store/project.py:2108-2197`)
reads, before its search, the manifests of the asking project, **then of its
ancestors, then of the projects below it** (`_family`, `:2034-2060`), and
after a search that finds nothing, the manifests reached in passing
(`_located_by`, `:2062-2087`). Reproduction 1 is the second of those.

`manifest_entries_4` (`tcw/migrate/family.py:226-243`) joins a relative entry
to the member's folder (`:240-241`). TCW 4 resolves it with
`_locator_path` (`tcw/store/project.py:1451-1481`): inside a linked worktree,
a relative path that leads out of the repository is read beside the main
checkout, unless, read as written, it lands on a project in another
repository's checkout whose remotes name the entry's repository
(`read_as_written`, `:280-297`); and a path into the main checkout whose
copy in the worktree holds the project is read in the worktree
(`_worktree_copy`, `:1483-1513`). Reproduction 2 is the first of those.

M6 (`tcw/migrate/config.py:578-589`) leaves out the active project's
manifest entry when the search from it finds the declared folder; the branch
for a project placed by a migrated member (`:578-585`) does the same. TCW 4
reads the active project's ancestors' and lower projects' manifests before
its search (above), so another entry there decides, and with the search
disagreeing it refuses (`_search_conflict`, called at `:2133-2137`).
Reproduction 3. The run's own post-run check sees the refusal and reports it
as A12 (`tcw/migrate/execute.py:340-372`), asking the person to add the entry
by hand.

**The ticket's second point (F:87)** — whether `_edges` still searches
through each member's own worktree rather than the active project's — is
resolved: `_walk_to` computes the active project's anchors once
(`tcw/migrate/family.py:177`) and `_edges` passes them to `search_4`
(`:290`), since commit `a7cf8dd9` (TCW-118, evaluation review 3). Every other
`search_4` call (`tcw/migrate/config.py:583`, `:588`, `:1338`) searches from
the active project, whose own worktree is the right one. No change is needed
for it; this spec closes it.

## Goals

1. For a migrated member, migrate places each project it names where TCW 4,
   run in the active project after the migration, would look for it: the same
   manifests in the same order, the same rule for a relative entry in a
   linked worktree, then the search, then the manifests reached in passing.
2. The active project's manifest entry for a related project is left out
   (M6) only when no manifest TCW 4 reads before its search would decide for
   that project.
3. Migrate's reports and blockers keep their wording; only which folder is
   used, whether B5 fires, and whether an entry is written change.

## Non-goals

- TCW 4's own lookup (not changed, only shared).
- The reorder prediction (TCW-165).
- 3.x members, which `legacy.locate_3x` places by 3.x's rules.
- Reporting a conflict between an ancestor's manifest and the search from a
  migrated member: TCW 4 refuses it, and the post-run check reports it as
  A12 already.

## Design

### 1. One rule for a manifest entry's folder

Move the body of `FsProjectRegistry._locator_path` and `_worktree_copy`
(`tcw/store/project.py:1451-1513`) into a module-level function in the same
file, taking the worktree anchors as an argument:
`entry_config_path(source_config, written, url, anchors) -> Path`. The two
methods call it with `self._anchors`, so TCW 4's behavior is unchanged.
`manifest_entries_4` takes the active project's anchors and calls it for each
entry, so migrate resolves a relative entry exactly as TCW 4 does, by the same
code (reproduction 2).

### 2. The order TCW 4 reads, for a migrated member

`_edges` for a 4.0 member `M` places each project `X` it names by the first
of these that has an entry for `X`, using Design 1 for every entry. The order
is TCW 4's exactly (`_family`, `tcw/store/project.py:2039-2071`):

1. `M`'s own manifests (personal first), as today;
2. the manifests of `M`'s ancestors, in the **reverse of `M`'s load order**
   (C3's order, or the depth-first order when C3 finds none), over the
   projects read so far; only 4.0 projects (a 3.x ancestor has no manifest
   TCW 4 reads, as TCW 4 itself skips it);
3. the manifests of the 4.0 projects below `M` (those from which a chain of
   parent links leads up to `M`), **fewest links first and, at one distance,
   in the order they were read** (`_below`, `:2105-2120`);
4. else the search from `M` through the active project's worktree, as today;
5. if the search finds nothing, the manifests of the projects the entries of
   1-3 place, breadth first (TCW 4's "in passing" step, which never
   overrules the steps before it).

As in TCW 4, the first entry decides even when its folder does not hold the
project ("absent" at the entry's folder). A folder that holds `X` in either
form is accepted, as today, since a related project may still be 3.x.

**Answers are kept once given.** TCW 4 answers each question (a project ID,
asked from one project) once per command and keeps that answer
(`_locate`, `:2122-2127`): a manifest read later in the same command does not
change an answer already given. Migrate does the same: it keeps one answer
per (`X`, `M`) for the run, and does not revisit it when a later placement
adds a project whose manifest would have decided.

**When the answer depends on read order, migrate blocks.** Steps 2 and 3
consult the projects read *so far*, so TCW 4's answer can depend on the
order its command happens to read the family in, which migrate cannot
predict for a later run of an arbitrary command. That matters only when two
manifests that steps 2-3 could consult place `X` at different folders that
each hold a copy of `X` (conflicting same-ID copies): then which one decides
depends on which was read first. Migrate checks for this: after placing
`X` by the order above, it reads the entries for `X` in every other manifest
of steps 2-3 among the projects it has placed; if any places `X` at another
folder (a different folder, not the same one spelled differently) that
holds `X` in either form, it does not guess. It records a new blocker, B20:
`project 'X' is placed at <folder 1> by <manifest 1> and at <folder 2> by
<manifest 2>; which TCW 4 uses depends on the order it reads them`, with
the remedy `add an entry for 'X' to .tcw/tcw-manifest.yaml in <M's folder>
(or remove one of the two), then run 'tcw migrate' again`. An entry in `M`'s
own manifest (step 1) decides before any read order matters, so it never
blocks. When the entries agree, or only one of the folders holds `X`, there
is nothing to block: TCW 4 gives the same folder whichever it reads first,
or the one entry whose folder lacks `X` is reported where TCW 4 reports it.

### 3. M6 asks what TCW 4 would read first

In `_plan_entry` (`tcw/migrate/config.py:563-589`), both places that leave an
entry out because the search finds the folder also require that no manifest
of the active project's 4.0 ancestors, or of the 4.0 projects below it, has an
entry for the project. If one does, the entry is written (reproduction 3: `a`
gets `x: ../x`, and `tcw project path x` then answers `ws/x`, as TCW 3 did).
The ancestors are the active project's converted load order (`plan_links`
already computes it, `:1063-1064`); the projects below are those `_below`
already lists (`:1071`).

### Alternatives considered

- **Call TCW 4's registry directly** (`FsProjectRegistry.open(M).project_folder(X, M)`).
  Rejected: it refuses a folder holding a 3.x copy, which migrate must read;
  it reads through the worktree of the project it is opened in, not the
  active project's (the question F:87 was about); and it reads the family a
  command run in `M` would read, not one run in the active project.
- **Always write the active project's entry** (drop M6). Simpler and never
  wrong, but writes an entry for every related project the search finds,
  which M6 was made to avoid.

### Dependencies on other items

- TCW-171 changes `_declares_a_project`, which the moved rule (Design 1)
  calls. No order is required; the second to land rebases.
- TCW-165 reads the same family; both touch `tcw/migrate/config.py`, so the
  review of the second covers the combined change.

## Abstraction litmus test

No operation is added or changed. Design 1 moves a private rule of the code
that resolves projects on disk into a module-level function of the same
module; it stays outside the model and the backend interface.

## Use cases

- **UC-3 (monorepo) and UC-4 (many repositories, a planning workspace)**:
  families where a migrated project's parent's manifest places a project
  (reproduction 1), and workspaces whose manifests place every project.
- **S-4 (worktrees)**: migrating from a linked worktree (reproduction 2).
- **S-9 (upgrades, mixed versions)**: every case here is a family partway
  through migration.
- **UC-6 (a project not on this machine)**: B5 fires only when TCW 4 would
  not find the project either.
- **UC-1**: a project with no migrated relatives reads nothing more.

Checklist: (1) changes where migrate looks, to match TCW 4; (2) writes only
the active project's manifest, as now; (3) reads manifests of more related
projects (reading, never writing); (4) Jira not involved; (5)-(6) not
affected; (7) planning writes nothing; (8) no cost for UC-1; (9) no format
change; (10) tests use a three-project family, a linked worktree, and a
4.0 ancestor's manifest.

## Acceptance criteria

1. Reproduction 1: `member("x", ...)` returns the member at `far/x`, and no
   B5 is recorded.
2. Reproduction 2: from `elsewhere/w/a`, `member("x", ...)` returns the
   member at `code/x`, with no B5.
3. Reproduction 2 with `m`'s entry naming a repository (`url`) that a
   checkout at `elsewhere/x` has as its remote, and a 4.0 `x` there: placed
   at `elsewhere/x` (read as written), as TCW 4 does
   (`test_nested_worktrees_read_the_workspace_in_the_copy` is TCW 4's
   counterpart).
4. Reproduction 3: `tcw migrate --no-jira` in `a` writes
   `.tcw/tcw-manifest.yaml` with `x` at `../x`, reports no A12, and
   `tcw project path x` in `a` then prints `ws/x` and exits 0.
5. Without `m`'s manifest entry in reproduction 3, M6 still leaves the entry
   out (no manifest is written), as today.
5a. Conflicting same-ID copies: as reproduction 1, with `m` also having a
   4.0 child `kid` (read by the family) whose manifest places `x` at
   `../other/x`, where a second 4.0 `x` is. Migrate records B20 naming both
   folders and both manifests, and does not place `x`. The test runs the
   family with its members read in each of the orders it can build (at
   least `g` before `kid` and `kid` before `g`), and the blocker is the same in
   each. With `kid`'s entry placing `x` at `far/x` too, there is no blocker and
   `x` is placed at `far/x`.
5b. Answers kept once given: a test in which a project's manifest that
   would decide for `x` is placed only after `x` was answered from `m`; the
   answer from `m` is unchanged, as TCW 4's would be.
6. The tests for criteria 1, 2, 4 and 5a fail on `main`.
7. Every existing test in `tests/migrate/` and `tests/test_manifest_worktree.py`
   passes unchanged, and the full suite passes with bare `pytest`.

## Risks

- **Read order.** TCW 4's steps 2-3 depend on what a command has read so
  far. Where that could change *which folder* is used (two copies of `X`),
  migrate blocks (B20) rather than guessing. Where it could only change
  *whether* an entry is consulted before the search, TCW 4 may fall to the
  search, or report the project missing, where migrate placed it from a
  manifest TCW 4 had not read yet. Migrate reads the family as a command run
  in the active project does (its own walk), so this arises only for a
  question TCW 4 asks before that walk has reached the deciding project. A
  new blocker is a cost: a family with two copies of a project that a
  person never noticed now stops the migration until one entry is added.
- **More reading.** Placing a migrated member's projects may read a few more
  manifest files; they are small, and only for families with migrated
  members.
- **The moved rule** (Design 1) is shared with TCW 4's lookup; the existing
  worktree tests (`tests/test_manifest_worktree.py`) guard that the move
  changes nothing there.

## Autonomous decisions

- How should migrate model TCW 4's lookup for an already-migrated member, and what about read order? / Opus advisor: model TCW 4's discovery order exactly (ancestors in reverse load order, descendants by distance then read order) with answers kept once given; do not treat "use the full family" as equivalent; where the answer depends on an unpredictable read order, block with a clear message / Codex: the same, and test conflicting same-ID copies across read orders / chosen: exact order, kept answers, and blocker B20 for conflicting copies (Design 2) / why: both advisors agreed that the earlier "fullest read" rule could name a folder TCW 4 does not use, and a blocker is honest where a guess is not.

## QA plan (to post)

QA plan

Product change in the request: migrate's view of where each related project
is matches what TCW 4 finds after the migration.

1. **An entry kept because a parent's manifest would overrule the search.**
   Build the spec's reproduction 3 (TCW 4 projects `ws/m`, `ws/x` and
   `far/x`, `ws/m`'s `.tcw/tcw-manifest.yaml` listing `x: ../../far/x`, and a
   TCW 3.x project `ws/a` whose `tcw-config.yaml` names `m: ../m` as a parent
   and `x: ../x` as an upstream). Run `tcw migrate --no-jira` in `ws/a`.
   Expected: `ws/a/.tcw/tcw-manifest.yaml` lists `x: ../x`; the output has no
   A12 line; then `tcw project path x` in `ws/a` prints the `ws/x` folder.
2. **Where an already-migrated project's relatives are.** The other two
   changes (an entry only in a migrated project's ancestor's manifest, and a
   relative entry read from a linked worktree) change which folder migrate
   reads a related project from. That is visible only when a conversion must
   read that project, and is checked by the automated tests (spec
   criteria 1-3), not by hand.

3. **Two copies of a related project block the run.** Build TCW 4 projects
   `ws/m`, `ws/g` (a parent of `m`) and `ws/kid` (a child of `m`), with
   `m` naming parents `g` and `x`. `g`'s `.tcw/tcw-manifest.yaml` lists
   `x: ../../far/x`, and `kid`'s lists `x: ../../other/x`; put a TCW 4 project
   `x` at both `far/x` and `other/x`. Add a TCW 3.x project `ws/a` whose
   `tcw-config.yaml` names `m: ../m` as a parent. Run
   `tcw migrate --no-jira --dry-run` in `ws/a`. Expected: a blocker B20 naming
   both folders and both manifests, saying which one TCW 4 uses depends on
   read order, and asking for an entry for `x` in `ws/m`'s manifest. Then
   add `x: ../../far/x` to `ws/m/.tcw/tcw-manifest.yaml` and run it again.
   Expected: no B20.

Environment: any machine with this build of `tcw` and git; no Jira
(`--no-jira`). Not tested by hand: a read order that changes whether an
entry is consulted before the search (spec, Risks), which only the
automated tests reach.
