---
verdict: accepted
judges: 2
---

# Review round 2

Reviewed by a separate read-only agent (`tcw:reviewer`) that did not write the code or the earlier reviews, on fix/TCW-165 at 8ec4fb71 (main at eaf067b3, holding TCW-166, merged in as c39b7561; main has since moved only by web-client and documentation merges, and a test merge is clean). This is also the combined review of TCW-165 with TCW-166, which change the same files. Recorded by the coordinating session of the autonomous bug run on 2026-12-16.

## Checks run for this round

- `tests/migrate/` and `tests/test_ownership_sweep.py` on 8ec4fb71: 485 passed.
- Full suite: relied on the run on f6e5418b (`9738 passed, 118 skipped`, no failures). The only later code commit, 46986aef, was verified to change comments only (a two-line comment removed, a docstring rewrapped); nothing else outside the item folder changed after it.
- The new tests against older code (tests from 8ec4fb71, `tcw/` from the older commit, the import checked to resolve to the copy): on main eaf067b3, 5 fail (criteria 1, 5 widened, 6, 12, 14); on revision 1 merged (c39b7561), 12 fail (5 widened, the five families of 8, the three runs of 9, 13, 14, 15); at Step 7a (d524d72d), 5 widened and 15 fail and 14 passes. As the implementer reported.
- Criterion 10, re-run on fresh `git archive` trees of 8ec4fb71 and eaf067b3 with the families rebuilt: all 2,522 dry runs of the 400-family set (2,458 one-round runs byte-identical to main, none different, 64 withhold); end to end, shard 0 (631 pairs): main agrees in 604, the new code in 620, no pair where main agrees and the new code does not, the files after the first and the last run identical to main's for all 614 pairs whose first run withdraws nothing, at most 2 rounds; every field of both result files identical to the implementer's. Not re-run: shards 1-3 and the g3/s4 withholding sets.
- The measurement scripts in `resources/implement-round-2/` run the committed code with no patch: no PATCH, FIX5, E3D or ANC setting, and `run2.py` asserts which tree `tcw` imports from.
- The four comparisons the implementer attributed to TCW-166 (334-c0, 86-c0, ds4/235-c0, 273-gc) re-run on trees of 180fee71^1 and 180fee71: 0 of 4 agree before TCW-166's merge; after it, the first three agree and 273-gc still does not. TCW-166's own effect, as reported.
- Cost, a family widened to N children: N=10, 0.09 s on main against 0.11 s; N=40, 0.58 against 0.69; N=80, 2.04 against 2.53 — about 20-25% more, in line with the spec's Risks.

## Acceptance criteria

1-6 met. 7 met (the suite run above and the 485). 8 and 9 met. 10 met over the stated family sets, with the probe below outside them. 11 met: the search is recorded and no third round was found. 12-15 met.

## Review round 1's list

Causes A and B are fixed: the tests of criteria 8 and 9 pass, and each failed on revision 1's code when the reviewer ran it.

## Combined with TCW-166

- Stale cached answers across rounds cannot arise: TCW-166's placement reads `family.predicted` only for projects in its read order, so the only 3.x prediction it reads is the active project's, while rounds differ only in related projects' predictions; the second families are new `Family` objects with empty caches.
- A B20 cannot be lost in a plan that goes ahead: after the final round, `_below` and `_consulted` call `quiet()` on every placed project, and TCW-166's `_recall_conflict` puts every kept B20 back. The `try`/`finally` in `plan_links` removes the active project's prediction on every path.
- A B20 can now be added in a run that withdraws nothing (`review/round-2-evidence/b20probe.py`). Active 3.x `a` with children `s` and `m`, upstream `x`, and `capabilities.extends: [e]` (so E4 makes `e` a parent); 3.x `ws/s` naming `e` as upstream; 4.0 `ws/m` with parents `[a, z]`; `x`'s manifest places `z` at one folder and `e`'s at another, both holding a `z`. The merged code stops with B20 and main does not; with `a`'s children listed `m` before `s`, the merged code gives no B20 either. By TCW-166's own rule the B20 is right (after migration `x` and `e` are both `m`'s ancestors), so this is not a wrong answer, but whether it fires depends on when the walk first reaches `m`. The spec's Dependencies section anticipated that Goal 3 holds only without TCW-166.

## Findings

Belongs to this change (folded in by the coordinating session in this round's commit):
- The changelog's last sentence, "A run that withholds nothing gives the same output and writes the same files as before", is narrowed to name the exception the probe shows.
- The implement round's statement that the interaction with TCW-166 "changed nothing measured" holds for the generated families only, which have no `extends` entries and no manifests; this round records the probe.

The release note is within Design 7 ("in more families than before", then run `tcw validate`). Only the changelog and release-note entries fire (`tcw work docs`, checked by hand).

Needs a separate change (filed): TCW-166's placement decision for a 4.0 member below the active project depends on when the walk first reaches it — during the conversion it uses the active project's 3.x entries, after it the converted links — so a B20, and the placement, can depend on the order the active project's children are listed. The second families likewise place using the active project's 3.x entries rather than the links its file will hold. One fix: make `Family._links_of` for the active project use one source throughout.

## Autonomous decisions

- Accepted on the reviewer's recommendation with the changelog sentence narrowed, rather than sent back: the probe's B20 is the right answer by TCW-166's rule, the family shape needs `extends` and two manifests placing one project differently, and its cause — the order dependence — sits in TCW-166's placement, so it is filed as its own item.
