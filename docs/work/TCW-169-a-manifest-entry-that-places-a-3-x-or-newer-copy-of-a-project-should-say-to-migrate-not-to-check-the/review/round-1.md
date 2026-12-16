---
verdict: accepted
judges: 1
---

# Review round 1

Reviewed by a separate read-only agent (`tcw:reviewer`) that did not write the code, on fix/TCW-169 at 93bfdfe8 (implement round 1, 03c3a1ed, with main merged in on top, so the code as it would land, after TCW-171 and TCW-159). Recorded by the coordinating session of the autonomous bug run on 2026-12-15. HEAD and `git status` were the same before and after the review.

## Checks run for this round

- Full suite, bare `pytest -p no:cacheprovider -rf -q` from the worktree root as CI runs it: `9690 passed, 118 skipped in 1124.11s (0:18:44)`, no failures or errors.
- Before and after: the new tests copied onto main's code (7dc017c3): 6 failed, 19 passed. The 6 are exactly those the round says fail before the fix (criteria 1, 2, 4 first half, 6, both of 9), failing for the spec's reason ("check the spelling", or nothing recorded).
- Documentation entries, checked by hand against `work.documentation`: changelog and release-notes `upcoming/` entries and use-cases S-9 are done; no other entry fires. The "check the spelling" text in docs/guide/cli.md and skills/work/SKILL.md describes a truly unknown ID and is still right.
- Capability record `cli/find-a-projects-folder-from-its-id` describes what the code now does (one sentence narrower than the code; finding E).

## Acceptance criteria

1. Met — `test_a_3x_copy_reached_in_passing_says_to_migrate`, exact text.
2. Met — `test_a_newer_copy_reached_in_passing_says_to_upgrade`.
3. Met — another project's 3.x copy, and another tool's root file, passed over with nothing recorded.
4. Met, both halves — a copy beats a folder not on this machine; a found folder beats a copy met earlier.
5. Met — the search decides over a copy reached in passing.
6. Met — `tcw project path` exits 1 with the message, no "check the spelling".
7. Met — the whole test file (25) and the full suite pass.
8. Met, by the fallback the criterion itself allows (a direct `project_folder` call before `check()`): a store path naming the project is itself an error at its key, so the store-path route cannot give exit 0. The validate comparison test does not look the project up and guards nothing about recording; finding A adds a test that does.
9. Met — a parent link to a 3.x copy is recorded exactly once; `tcw validate` exits 1.

## Findings

Belongs to this change, small, folded in after this verdict (tests and wording only, no code):

- A. A test where validate really looks the project up and nothing is recorded: an item reference `lib.work/...` to a 3.x copy gives the migrate message and validate runs to its count line (it said "check the spelling" on main; exit code unchanged).
- B. Tests for two behavior changes the spec allows (Design 4) but nothing tests: a newer-version parent reached in passing is now reported as unresolved with the upgrade message (on main: "not on this machine"); a 3.x child reached in passing is now an error (on main: unresolved, exit 0).
- C. The implement round says the newer-parent case is unchanged; `check()` is, but validate's message changed (for the better). Correct the round.
- D. The QA plan's manifest wording: a manifest is `tcw-version:` and a `projects:` mapping, not a bare `sib: ../sib`.
- E. Optional: the capability record's "the only entry that places it" is narrower than the code (criterion 4 also lets the copy win over a folder not on this machine).

Also checked and fine: `placements()` may now hold a copy answer with no folder; `tcw/provision.py`'s `_keep` keeps only placements with a folder, `_changed_answer`'s message for one is accurate, and a "not on this machine" answer already had that shape. `tcw project provision lib` now prints the migrate message instead of "check the spelling".

Needs a separate change: none.

## Autonomous decisions

- Accepted on the reviewer's recommendation, with A–E folded in as tests and wording after the verdict rather than as a second implement round, since none changes code.
