---
verdict: rejected
judges: 1
---

# Review round 1

Reviewed by a separate read-only agent (`tcw:reviewer`) that did not write the code, on fix/TCW-165 at 7d569e79 (implement round 1, ddc4d360, with main merged in on top: the code as it would land, after TCW-171 and TCW-159). Recorded by the coordinating session of the autonomous bug run on 2026-12-15, after checking the evidence below. HEAD and `git status` were unchanged by the review.

## Checks run for this round

- Full suite, bare `pytest -p no:cacheprovider -rf -q` from the worktree root as CI runs it: `9682 passed, 118 skipped in 1108.57s (0:18:28)`, no failures.
- Before and after: the new tests run against main's `tcw/migrate/config.py` (only that file swapped): three of four failed for the spec's reasons; the criterion-4 test passed, as planned.
- By hand, the reproduction's family: g's D8 line says `(at 'p': 'n2', 'n0' cannot be placed); using depth-first order n1, n2, n0, p, g`, and after migrating p, `tcw validate` in g gives the same order and wording.
- Randomized families, beyond the suite: a generator (`round-1-evidence/gen.py`, one family per seed) built 800 families of far upstream projects n0..n4 (some already migrated), a workspace p with children c0 and c1, and sometimes a grandchild gc under c0. Every 3.x project was dry-run with main's code and this branch's (4,336 runs); where the new code withheld a reorder, the family was then migrated for real (that project, then the rest) and `tcw validate` run in it, comparing the order migrate predicted with the order TCW 4 ends with (`round-1-evidence/e2e.py`, result in `e2e79.log`).
- Documentation entries: the changelog and release-notes entries fire and are present; the migration guide's D8 section needs no edit. The release note's claim that the reported order "is now the one TCW 4 uses once the rest of the family is migrated" is false in the families below.

## Acceptance criteria

1. Met — the reproduction's D8 order is now right (test and by hand).
2. Met — after migrating p, validate in g agrees with g's D8 line.
3. Met — three of the four new tests fail on main's code, for the spec's reasons.
4. Met — a family where the reorder changes nothing below: output identical to main.
5. Met — the active project is not left among the predictions.
6. Met — the round loop stops at its limit with the planned message.
7. Met — the suite above.

Goal 3 (a run that withholds nothing is unchanged) also holds: all 3,166 randomized runs with one round gave output byte-identical to main.

## Why rejected

Every criterion passes as written, but the fix makes the reported load order wrong in two kinds of family where main's code was right, and both come from the spec's Design. Over the 79 end-to-end families, the new code's prediction matched TCW 4's final order in 66 against main's 14 — a large net gain — but in seven (seeds 57, 86, 135, 150, 175, 293, 356) the new code is wrong where main was right; three of them were confirmed by migrating the rest of the family parents first, as the guide says. Two causes:

- **A. A project whose conversion is in progress is rechecked with links that already assume the reorder.** Seed 175, run in `ws/c0/gc`: on its way to p, gc's run converts c0, and with p's predicted reorder in force, c0's own list becomes [n0, p] instead of [p, n0]. `recheck` (`tcw/migrate/config.py`, `_Converter.recheck`) then compares gc's order under p's original list and p's reordered list while leaving c0 at [n0, p] — a combination that never occurs — so p's reorder is withheld. When p is later migrated, c0 is still 3.x, p's run predicts c0 from p's original list, finds the reorder changes nothing below, and reorders anyway. Spec Goal 1 asks for exactly this ("each with its links as this run converts them"), so the defect is in the spec. A fix direction tried in memory only (`round-1-evidence/patchA.py`; no source file changed): in `recheck`, forget the remembered conversions of projects that were in progress, so they are predicted again from the original list. It fixed all five families of this kind (86, 150, 175, 292, 356) and broke none of the other 79.
- **B. A withheld project whose own migration cannot reach the project being migrated.** Seeds 293 (run in ws) and 135 (run in ws/c0): a far project reached only through an `upstream` entry is withheld, but its own `tcw migrate` follows only `parent` and `children` entries, never sees p or c0, and reorders regardless. The spec's safety paragraph ("the later run reorders only when no project below changes its load order") is false for such a project. Main's code was right here by accident, since it too left the active project out. Suggested rule: recheck only the projects below that the reordered project's own family walk would reach.

## What must happen

Belongs to this change — back to spec:

1. Rewrite Design 3, Goal 1 and the safety paragraph to say which projects below a related project are rechecked (only those its own run would reach: cause B), and with which links (projects in progress predicted again from their original lists: cause A).
2. Correct the release note's claim.
3. Rebuild the failing families as test fixtures: their files, without `.git`, are in `round-1-evidence/families/<seed>/` (already-migrated far projects included; each seed's targets are listed in the reviewer's note above and can be rebuilt with `gen.py <seed> <dir>`, migrating the far projects not listed as targets first, highest number first).
4. Plan Step 4 (a family needing a second withdrawal): either a test, or the reason it cannot be built recorded, as the plan asked. In 800 random families no run needed more than two rounds.
5. Minor: `self.reordered` keeps reorders recorded during trial conversions inside `_below_graphs` that the memo later forgets; `recheck` checks those pairs too. No harm seen; the new spec should say whether that is intended.

Needs a separate change (wrong on main too, unchanged here):

- Predictions of far upstream 3.x projects in general: when the run cannot see a project below a far project, it predicts that the far project keeps its list, but that project's own run reorders anyway. Seed 395 (run in ws/c1): n1 predicted [n2, n3], its own run writes [n3, n2].
- Projects reached only through an upstream entry of an upstream project are treated as absent, so the order is computed without them. Seed 31 (run in ws/c0): n3 missing from the predictions. Probably belongs with TCW-166's question of which projects migrate can place.

## Autonomous decisions

- Rejected and returned to spec on the reviewer's recommendation, after the coordinating session checked the end-to-end evidence (`e2e79.log`: 66 of 79 agree with the new code, 14 with main's; the seven regressions listed). The two "separate change" findings are to be filed as their own items, or folded into TCW-166 if its spec covers them.
