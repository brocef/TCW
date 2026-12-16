---
verdict: accepted
judges: 2
---

# Review round 2

Reviewed by a separate read-only agent (`tcw:reviewer`) that did not write the code and did not do round 1's review, on fix/TCW-166 at 1b6c688e (made from main at 752bad59, which has not moved). Recorded by the coordinating session of the autonomous bug run on 2026-12-16, which also reran round 1's two probes on this commit.

## Checks run for this round

- Round 1's probes, run with the worktree's Python: `climb_probe.py` gives `far/x` with no blockers both on a fresh run and after `quiet("p")` first, as TCW 4 does; `reset_probe.py` gives B20 after the walk, and after the blocker list is emptied `member("x")` and `quiet("x")` each give None with `['B20']`.
- The reviewer's own probe, against TCW 4's registry: a diamond (`m` with parents `p`, `q`, `x`; `p` and `q` both with parent `g`) with four different sets of projects read first, and a cycle (`p` and `g` each the other's parent) with nothing, `g` or `p` read first: all `far/x`, matching TCW 4.
- Full suite: relied on the run of 1b6c688e's code from 00:16:31 to 00:35:52 on 2026-12-16 (bare `pytest` from the worktree root): `9719 passed, 118 skipped`, no failures, not crossing midnight. The code files were last changed at 00:12, before the run started; only the changelog, the spec and the round file changed near or after it, none of them code. The tree was clean at the commit.
- Targeted: `tests/migrate/`, `tests/test_ownership_sweep.py` and `tests/test_project_lookup.py` in one process gave 5 failures, all in `tests/test_project_lookup.py`; that file alone with the ownership tests: 74 passed. This is the known test-order problem filed as TCW-215, not this change.
- Documentation entries: the changelog matches the final behaviour; the release note needs no change; `capabilities.yaml` declares no change, which is right.

## Acceptance criteria (re-checked where round 2 could affect them)

1. Met, re-checked: found through a parent read earlier, a diamond and a cycle.
2. Met (round 2 did not touch the worktree entry rule).
3. Met.
4. Met (M6 unchanged).
5. Met; 5a and 5b re-checked: B20 still fires, and comes back after a reset of the blocker list.
6. Met.
7. Met: the clean full run above; the existing migrate tests pass.

## Round 1's list

1. Defect A — done. `_climb` climbs a parent already read; `_climbed` is keyed by project and folder, which still stops loops.
2. Defect B — done. `_recall_conflict` puts a kept conflict's B20 back from `member()` and `quiet()`. It cannot add a wrong B20 (a project placed as a conflict is never placed again in a run) or the same one twice. Callers that loop over every placed project and call `quiet()` can bring B20 back after a reset without asking for that project itself; round 1's code already did the same on the next full walk, so this is not new.
3. QA plan scenario 3 — done (`ws/kid`). Criterion 5a's text still named the reserved `c`; renamed to `kid` by the coordinating session in this round's commit (wording only; the tests already use `kid`).
4. The optional `_in_passing` differences — done, and judged faithful to TCW 4's `_located_by` and `_answer`: it moves on only into a folder holding the entry's own project as a 4.0 project, reads both manifests separately (personal first) so a personal entry naming a missing folder no longer hides a shared one, marks a folder visited only after that check, and keeps the decision order. `manifest_entries_4`'s merged result is unchanged for both callers.

## Findings

Belongs to this change: none left.

Needs a separate change (filed):
- Two copies of one project on the machine: with `ws/a` (3.x) listing `other/p` (a 4.0 copy of `p` with no parents) before `ws/m`, and `ws/p` having parent `g` whose manifest places `x` at `far/x`, TCW 4 asked from `m` gives `far/x`, while migrate gives B5 "not on this machine" — before this item too, so not a regression. Migrate keys what it has read by project ID alone, so `_consulted` and `_links_of` build `m`'s ancestors from `other/p`. Fixing it means recording which copy each member reached. Probe: `round-1-evidence/round2-two-copies-probe.py`.
- `manifest_layers_4` differs from TCW 4 in two rules that predate round 2: TCW 4 skips all of a project's manifests when either has a format problem, while migrate uses the entries anyway; and it ignores `TCW_NO_PERSONAL_CONFIG`.

For TCW-165 (the combined review when the second of the two lands): `_climbed` holds (project, folder) pairs; `Family._manifests` holds one list per manifest (`_entries` gives the merged view); `member()` and `quiet()` add B20 without a walk, including from loops over every placed project; `_climb` may read a second copy of a parent without keeping it; and `answers`, `_settled`, `_conflicts`, `_peeked` are never cleared between TCW-165's rounds.

## Autonomous decisions

- Accepted on the reviewer's recommendation, with the two-copies case filed separately rather than kept here: it needs two copies of one project ID on a machine, gave the same wrong answer before this item, and its fix is a change to how migrate records what it has read.
