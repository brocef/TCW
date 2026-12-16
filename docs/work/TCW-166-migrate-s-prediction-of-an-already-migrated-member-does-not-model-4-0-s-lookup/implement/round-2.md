# Implement round 2

This item changes TCW's own code, so it was worked in the worktree on branch
`fix/TCW-166` without driving the lifecycle through the `tcw` CLI; the lead
session moves the ticket. This round answers review round 1
(`review/round-1.md`, rejected).

## What was done

1. **Both defects reproduced first** with the review's probes, run with the
   worktree's Python from the worktree root: `climb_probe.py` gave `far/x`
   with no blocker on a fresh family, and `None` with B5 ("project 'x' is not
   on this machine") after `quiet("p")`; `reset_probe.py` gave B20 after the
   walk, then `member("x")` and `quiet("x")` each returned None with no
   blocker once `blockers` was emptied.
2. **Tests first** (added to `tests/migrate/test_migrate_family_lookup.py`).
   Each one whose fixture names TCW 4's answer checks it against TCW 4 itself
   (`FsProjectRegistry`) before checking migrate. Run against round 1's code:
   **6 failed, 14 passed** (the 14 being round 1's tests), each new test
   failing at the migrate half, never at the TCW 4 half:
   - `test_a_parent_read_earlier_still_has_its_own_parents_read` (defect A,
     the probe's layout): B5 for `x` where TCW 4 gives `far/x`.
   - `test_b20_comes_back_when_a_kept_conflict_is_read_again[member]` and
     `[quiet]` (defect B, the probe's sequence): `[] == ['B20']`.
   - `test_in_passing_moves_on_only_through_a_migrated_holder`: `one/x`
     (through a 3.x project's manifest) where TCW 4 gives `two/x`.
   - `test_in_passing_follows_the_shared_entry_too` and
     `test_in_passing_a_shared_entry_that_finds_it_beats_a_personal_one_that_does_not`:
     B5 where TCW 4 gives `far/x`.
3. **Defect A** (`Family._climb`, `tcw/migrate/family.py`). A parent already
   in `read` is no longer skipped: when its answer is not `absent` or
   `conflict`, the copy already read is used if it is the same folder as the
   answer (else the answer's folder is read), and a 4.0 one is climbed. It is
   added to `read`/`order` only if it was not there. `_climbed` is now keyed
   by the project and its folder, so a project climbed from one folder does
   not stop a climb of a different copy; it still stops loops, as before.
4. **Defect B** (`Family._recall_conflict`). `member` and `quiet`, when the
   placement found is a `conflict`, put that conflict's B20 (kept in
   `_conflicts` by project and asking member) back in `blockers` if it is
   missing, then return None. Every other path checked:
   - `place()` never returns None for a conflict; it returns the `Placed`,
     whose `here` is false, and its only callers (`config.py:958` and `:975`)
     call `member` first, which now restores B20. At `:958`, B14 is added
     only when `blockers` is empty, which it no longer is.
   - A walk (`_walk_to`) reaching an already-settled key restores B20 through
     `_settle`, as in round 1.
   - `_climb` and `_decide` skip a `conflict` answer and record nothing,
     which is right: they run only inside a walk, which `_settle` covers.
   - The callers that read `placed` directly (`still_3x_reports`,
     `related_store_blockers`, `_below`, `_consulted`, `_below_graphs`) go
     through `quiet` or treat a conflict as not here.
5. **`_in_passing`, both differences fixed** (the review left them to my
   judgment). TCW 4's `_located_by` moves on only into a folder whose probe
   is a readable 4.0 project of the entry's ID, and it reads each manifest's
   entries separately, the personal one's first, so a personal entry that
   finds nothing does not hide the shared one's. Migrate now does the same:
   - `manifest_layers_4` gives one mapping per manifest (personal first);
     `manifest_entries_4` is those merged, unchanged in result, so its other
     callers (`config.py:570`, `:1430`) and every step that merges (the
     member's own manifests, the consulted ones, B20) behave as before.
     `Family._manifests` caches the layers; `_entries` merges them.
   - `_in_passing` follows every entry of both manifests, only into a folder
     holding its project as 4.0 (`_holds_4`), and checks each manifest of a
     folder reached for the project in turn: a 4.0 holder decides at once;
     else the first 3.x copy; else the first folder not on this machine, as
     before.
6. **Spec QA plan scenario 3** now names `ws/kid` for `ws/c` (`c` is
   reserved in TCW 4), in `spec/spec.md`'s QA plan section only.
7. **Documentation.** The changelog entry now says a parent read earlier is
   still climbed, how the manifests reached in passing are followed, that
   B20 is recorded again for a kept conflict, and names
   `manifest_layers_4`. The release notes are unchanged: what a user sees
   (no false "not on this machine", B20 in place of a guess) is what they
   already say. The migration guide, use-cases S-9 and the rest are
   unaffected: no blocker, key or setup changed.

## Test result

After the fix, run just now from the worktree root:

- `tests/migrate/test_migrate_family_lookup.py`: 20 passed.
- `tests/migrate/`: 449 passed.
- `tests/test_project_lookup.py tests/test_ownership_sweep.py`: 74 passed.
- The two probes: `far/x` with no blocker after `quiet("p")`; B20 back after
  `member("x")` and after `quiet("x")`.
- Whole suite, as CI runs it
  (`PATH="$PWD/.venv/bin:$PATH" pytest -p no:cacheprovider -rf -q`), started
  00:16:31 and finished 00:35:54 on 2026-12-16, so it did not cross
  midnight: **`9719 passed, 118 skipped in 1160.17s (0:19:20)`**, no FAILED
  or ERROR lines. The changelog entry was edited while it ran (text only;
  no code or test changed after it started).

## What the plan or spec got wrong

- **The spec's QA plan used the reserved ID `c`**, as round 1 reported;
  fixed in the spec this round.
- **Round 1's claim that B20 is "kept across a reset of `blockers`"** held
  only when a walk ran again; the review was right. It now holds for every
  reading of the project.
- **Round 1's `_climb` modelled TCW 4's walk up only for parents not yet
  read.** TCW 4's `_walk_up` is guarded by the config it walks, not by
  whether the project was read; the code now matches.
- **Round 1's `_in_passing` read the manifests merged**, which is TCW 4's
  rule for a family's manifests but not for the ones reached in passing.
  Nothing else in the plan or spec was found wrong this round.

## Records changed

None (`capabilities.yaml`: `changed: []`, as the spec says).

## Rejections answered

- `review/round-1.md` (rejected): defect A (step 3), defect B (step 4), the
  QA plan's `c` (step 6), the clean full suite (Test result), and the two
  optional `_in_passing` differences (step 5). Its "needs a separate change"
  items (the midnight date tests, the suite-order problem, and whether B20
  should fire only for commands the active project would run) are left to
  their own items and the spec, as it says.

## Notes for review and qa

- **For TCW-165's combined review**, in addition to round 1's notes:
  `_climbed` now holds `(project, folder identity)` pairs, and
  `Family._manifests` holds per-manifest lists (use `_entries` for the
  merged view). `member` and `quiet` may now add B20 to `blockers` when
  they meet a kept conflict, so a TCW-165 round that sets `blockers` back
  and then reads a conflicting project gets B20 back without a walk.

## Autonomous decisions

- **Both `_in_passing` differences fixed, not left.** Each was a few lines,
  each test checks TCW 4's own answer first, and the merged view every other
  step uses is unchanged (`manifest_entries_4` gives the same result). A
  third difference of the same kind was found and fixed with them: a
  personal entry in a manifest reached in passing that names a folder not
  on this machine no longer hides the shared manifest's entry that finds
  the project, as in TCW 4.
- **A parent read from another folder than its answer** is climbed from the
  answer's folder, as TCW 4 would read it, without replacing the copy
  already in `read`; `_climbed` is keyed by folder so that climb is not
  skipped. No test reaches this case; it keeps the climb faithful rather
  than climbing a copy TCW 4 would not read.
- **`quiet` restores B20 too**, not only `member`: the walk records B20
  whichever reading starts it, so a reading that finds the kept conflict
  does the same.
