---
verdict: rejected
judges: 1
---

# Review round 1

Reviewed by a separate read-only agent (`tcw:reviewer`) that did not write the code, on fix/TCW-166 at 28754189 (code 1bf8fea4), made from main at 752bad59, which has not moved since. Recorded by the coordinating session of the autonomous bug run on 2026-12-16, after reproducing both defects below with the reviewer's probes (`round-1-evidence/`, run with the worktree's Python from the worktree root).

## Checks run for this round

- Full suite, bare `pytest` from the worktree root: `23 failed, 9690 passed, 118 skipped`. All 23 are in files this change does not touch (`tests/test_state_files.py` and six files under `tests/work/`), and all come from the run crossing midnight: a test expected `2026-12-15-add-a-widget` and the command made `2026-12-16-add-a-widget`. Those seven files rerun: 114 passed. A clean full run that does not cross midnight is still owed.
- Before the fix: the new test file on a throwaway worktree of 752bad59: 9 failed, 5 passed, each for the spec's reason (B5 for criteria 1 and 2, the A12 line for criterion 4, no B20 for 5a). The round's count of 8 predates the B20 reset test.
- The moved lookup code (`entry_config_path`, `worktree_copy`, `family_order`, `projects_below`) has the same bodies as before; TCW 4's own lookup is unchanged.
- Documentation entries: the changelog and release-notes entries, the migration guide (B20 and when M6 now writes the entry) and use-cases S-9 are present and accurate; nothing else fires. `capabilities.yaml` declares no change, which is right.

## Acceptance criteria

1. Met — an entry only in a migrated member's ancestor's manifest: migrate gives `far/x`, as TCW 4 does.
2. Met — a relative entry read from a linked worktree: `code/x`, as TCW 4.
3. Met — an entry naming a repository read as written: `elsewhere/x` (passed on main too, as planned).
4. Met — M6 writes the entry an ancestor's manifest would overrule; no A12; `tcw project path x` gives `ws/x`.
5. Met — M6 still leaves the entry out when nothing overrules the search. 5a met (B20 across two parent orders and two read orders; none when the copies agree). 5b met (an answer kept once given, checked against TCW 4's registry).
6. Met — checked on 752bad59 as above.
7. Partly met — the existing migrate and worktree tests pass unchanged; the full suite is owed a clean run.

## Departures judged

- `_climb` follows TCW 4's walk up in the listed order, through a diamond and a cycle — except defect A.
- B20 follows the spec's rule; it may fire where commands run in these three projects would agree, which the spec chose (a command reaching `m` only as a child reads `kid` and not `g`). It can miss a conflict among projects placed after `_settle` ran for a member (a grandchild). Its survival across a reset of `blockers` holds only when the walk runs again — defect B.
- M6 narrowed to a disagreeing entry: same outcome when the entries agree. Accepted.
- "Below" by any parent link (`Links.consulted`): matches TCW 4's `_family`. Accepted.
- `_in_passing` keeps TCW 4's order (a 4.0 holder, then a 3.x copy, then a folder not on this machine) and stops at the first; two minor differences listed below.

## Why rejected

- **Defect A: `_climb` skips a parent that was already read.** `if ... or project_id in self.read: continue` means a parent read earlier by `place()` or `quiet()` is never climbed, so its own parents are never read; TCW 4 walks up through it anyway. Layout (`climb_probe.py`): `ws/m` 4.0 with parents `[p, x]`; `ws/p` 4.0 with parent `g`; `ws/g` 4.0 whose manifest says `x: ../../far/x`; `far/x` 4.0; `ws/a` 3.x naming `m` and `p` as parents. TCW 4 from `m`: `far/x`. Migrate `member("x")` on a fresh family: `far/x`. After `quiet("p")` first: None, with B5 "project 'x' is not on this machine". Not reachable through `tcw migrate --dry-run` in that layout, since nothing there reads `x`, but the order of reads is not something the code controls.
- **Defect B: B20 is lost after a reset of `blockers`.** Layout `copies_layout(tmp, ["x", "g"], "../../other/x")` (`reset_probe.py`): `_walk_to("\0")` records B20; after `blockers[:] = []`, `member("x")` and `quiet("x")` return None with no blocker at all, because the cached placement (`how="conflict"`) returns None without walking. So a run can refuse to place `x` and say nothing. The round's "kept across a reset" claim holds only when the walk runs again.

## What implement must do

Belongs to this change:
1. Defect A: in `_climb`, when the parent is already read and is 4.0, still climb it (`_climbed` already prevents loops). Test: the probe's layout, `quiet("p")` then `member("x") == far/x` with no blockers, checked against TCW 4's answer.
2. Defect B: when `place()` or `quiet()` returns None for a conflict, put the conflict's B20 back in `blockers` if it is missing. Test: the probe's sequence, expecting B20 after `member("x")`.
3. QA plan scenario 3 names `ws/c`, but `c` is a reserved ID in TCW 4: use another (the tests use `kid`).
4. One clean full suite run that does not cross midnight.

Needs a separate change:
- Date tests that compute today's date at a different moment from the command, so they fail when a run crosses midnight (23 here). Filed.
- The suite-order problem the implement round reports (migrate tests run before `tests/test_project_lookup.py` break five lookup tests). Filed.
- Two minor differences in `_in_passing`: it moves on through folders holding a 3.x copy (TCW 4 only through 4.0 holders), and when both manifests name one ID it keeps only the personal entry (TCW 4 also follows the shared one's folder). Noted; small enough to fold into round 2 if the implementer finds them safe, otherwise left.
- Whether B20 should fire only for commands the active project would actually run: a spec-level choice, kept as the spec has it.

For TCW-165 (the combined review later): it depends on `plan_manifests`/`plan_links`' new arguments and `Links.consulted`; `Family.answers`, `_settled`, `_conflicts` and `_peeked` are never reset between TCW-165's rounds while `_links_of` reads `family.predicted`, so round-1 answers and B20 decisions survive a later round's different prediction; and `_climb` reads 4.0 ancestors earlier, so `family.read` and `order` grow sooner than TCW-165's spec assumed.

## Autonomous decisions

- Rejected on the reviewer's recommendation after reproducing both defects. The `_in_passing` differences are left to the implementer's judgment in round 2 rather than required.
