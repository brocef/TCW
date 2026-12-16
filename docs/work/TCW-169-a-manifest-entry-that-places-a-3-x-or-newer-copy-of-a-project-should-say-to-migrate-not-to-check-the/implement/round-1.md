# Implement round 1

This item changes TCW's own code, so it was worked in the worktree on branch
`fix/TCW-169` without driving the lifecycle through the `tcw` CLI; the lead
session moves the ticket. The code is commit `c9ddc579`; it was paused once
in the middle of this round (see `handoff-20261215T220103Z.md`) and finished
afterwards.

## What was done

1. **Tests first** (`tests/test_manifest_cousins.py`, section "TCW-169").
   A helper, `passing_layout(tmp_path)`, builds the spec's Reproduction:
   `app` and `sib` placed side by side by `app`'s manifest with no link
   between them, and `sib`'s manifest placing `lib` at `../x/lib`. Twelve
   tests use it:
   - `test_a_3x_copy_reached_in_passing_says_to_migrate` (criterion 1),
     `test_a_newer_copy_reached_in_passing_says_to_upgrade` (criterion 2),
     `test_a_copy_reached_in_passing_comes_before_a_folder_not_here`
     (criterion 4, first half),
     `test_project_path_reports_a_copy_reached_in_passing` (criterion 6),
     `test_a_parent_link_reports_a_copy_reached_in_passing` and
     `test_validate_reports_a_parent_that_is_a_copy_reached_in_passing`
     (criterion 9). Run against the unchanged code, these six failed for the
     reason the spec gives: "check the spelling", nothing recorded for the
     parent link, or, for criterion 4, the "not on this machine" answer
     winning over the copy.
   - `test_a_3x_copy_of_another_project_reached_in_passing_is_passed_over`
     (criterion 3), `test_another_tools_root_file_reached_in_passing_is_passed_over`
     (a root `tcw-config.yaml` that is not a 3.x configuration, after
     TCW-171), `test_a_folder_found_in_passing_comes_before_a_copy`
     (criterion 4, second half), `test_the_search_decides_over_a_copy_reached_in_passing`
     (criterion 5), `test_a_copy_reached_in_passing_is_not_recorded_for_a_plain_lookup`
     and `test_validate_runs_to_the_end_with_an_unused_copy_reached_in_passing`
     (criterion 8). These six passed before, as expected, and guard what
     must not change.
2. **`_entry_answer` says when it found a copy of the entry's own project**
   (`tcw/store/project.py`). `_Answer` gained two fields: `copy` (`"legacy"`
   or `"version"`, the kind of unreadable copy of the entry's own project
   that the entry's folder holds) and `link_problem` (the unrecorded
   `(file, message)` pair a graph link records). `_entry_answer` sets `copy`
   when the probe is `legacy` or `version` and the ID it read equals the
   entry's, and passes it into each answer it returns after that point. The
   3.x test is TCW-171's (`_probe_text` calls `is_legacy_mapping`); nothing
   new was added for it.
3. **The in-passing loop keeps a copy as a fallback** (`_answer`). The loop
   remembers the first answer with `copy` set. The first entry that finds the
   folder still decides; failing that, the remembered copy is returned with
   the message prefixed by its manifest file, `deferred=None`, and
   `link_problem` set, and nothing is recorded; failing that, the first
   folder not on this machine, as before. `_follow` records `link_problem`
   with `_problem` after settling the answer, so a parent or child link
   reports it. `_problem` already drops a message it has recorded, so
   following the same link twice records it once. The block's comment and
   `_located_by`'s docstring say so.
4. **Documentation** (entries from `tcw work docs`): changelog and release
   notes entry files under `upcoming/`; the capability record
   `cli/find-a-projects-folder-from-its-id` ("A project not found at all"
   paragraph), as `capabilities.yaml` declares; S-9 in
   `docs/development/use-cases.md`. Not fired: README, CONTRIBUTING, guides
   and skills (where they say "check the spelling" they describe an ID that
   is truly unknown, which is unchanged), configure references (no key
   changed), examples.
5. **By hand**, with the worktree's `tcw` in throwaway folders, all five
   QA-plan scenarios gave the expected output: the migrate message, the
   upgrade message, "check the spelling" for a copy declaring `zzz`,
   `tcw validate` exiting 0 with an unused entry, and `tcw validate` exiting
   1 with the migrate message for a parent link.

## Test result

`tests/test_manifest_cousins.py` alone: 25 passed.

Whole suite, run once from the worktree root as CI runs it
(`PATH="$PWD/.venv/bin:$PATH" pytest -p no:cacheprovider -rf -q`, without
`-x`):
`9509 passed, 118 skipped in 1190.12s (0:19:50)`, no FAILED or ERROR lines.

## What the plan or spec got wrong

- **Criterion 8's form.** The spec asks for "a store setting in `app` that
  makes the store-overlap check look up `lib`", or a direct call failing a
  natural way to reach that lookup. There is no natural way: a store path
  naming `lib` is itself an error at its own key, so `tcw validate` would
  exit 1 whatever this change did. The spec's fallback was used: a direct
  `project_folder("lib", app)` call followed by `check() == []`, plus a
  `tcw validate` run in `app` compared with and without the copy (identical
  output, exit 0). This is the one departure from the plan.
- **The QA plan's manifest.** It says `app`'s `.tcw/tcw-manifest.yaml` lists
  `sib: ../sib`. A manifest needs `tcw-version: 4.3.0` and a `projects:`
  mapping; a bare `sib: ../sib` is refused. Whoever runs qa should write it
  in that form.

## Notes for review and qa

- **A reference to another project's item is another late lookup.** A
  reference such as `lib.work/...` from an item in `app` goes through
  `reference_resolver`, which catches `ProjectGraphError` as a `GraphError`.
  With this change it gives the migrate message as that reference's finding
  and records nothing. This path has no test of its own.
- **`placements()` now includes the in-passing copy answer** (folder `None`,
  entry set) after a lookup that reached it. Provisioning reads placements.
  No test showed a change, but `tcw/provision.py`'s `_keep` and
  `_changed_answer` are worth a look; as read, they act only on placements
  that have a folder.
- **A newer-version copy as a parent link takes a different path.** For a
  `version` copy, `_entry_answer` also sets `unreadable` to the folder, and
  `_follow` checks `unreadable` before `problem` for an ancestor or outside
  role, so it visits that folder (which reports the version problem from the
  config itself) instead of recording `link_problem`. The 3.x case sets no
  `unreadable` and goes through the new recording. The criterion 9 tests use
  a 3.x copy only. Checked with a throwaway test (not committed): with `app`
  naming `lib` as a parent and `x/lib` holding a `tcw-version: 99.0.0` copy,
  `registry.check()` is empty both before and after this change, and it is
  also empty for a newer-version parent the search finds directly next to
  `app`. So this change leaves that case as it was, and it matches how a
  directly found newer parent is treated today; whether `check()` should
  report a newer-version parent at all is outside this item.

  **Correction, 2026-12-15 (review round 1, finding C).** The sentence "this
  change leaves that case as it was" holds for `registry.check()` only, which
  is empty before and after. What `tcw validate` prints did change. On main
  it reported the parent as missing: an "unresolved" line saying
  `project 'lib' is not on this machine: no manifest lists it`. With this
  change it still exits 0 with one "unresolved" line, but that line now names
  the copy's `x/lib/.tcw/tcw-config.yaml`, says it `was written by TCW 99.0`,
  and says to upgrade TCW. That is the more useful message. The test
  `test_a_newer_parent_reached_in_passing_is_unresolved_and_says_to_upgrade`,
  added after review, covers it.

## Records changed

- `tcw.capabilities/cli/find-a-projects-folder-from-its-id` — a project
  placed only by an entry read in passing, whose folder holds a 3.x or newer
  copy of it, is reported with the migrate or upgrade message rather than as
  unknown.

## Rejections answered

None; this is the first round.

## Autonomous decisions

From the spec:

- Should the in-passing copy answer be recorded as a registry problem? /
  Opus advisor: no, for lookups that are not graph links; recording makes
  `tcw validate` stop early (late lookups such as the store-overlap
  `locate()`, `tcw/cli.py:329`, later `require_valid()`), so return it
  unrecorded and raise `ProjectGraphError` with the migrate or upgrade
  message / Codex: an entry that is not used must not fail validate /
  chosen: unrecorded, with `_follow` recording it for graph links
  (Design 3-4) / why: both advisors agreed; the code showed `_follow` does
  not record a problem answer itself, so it gets the one explicit recording.

Made in this round: none.
