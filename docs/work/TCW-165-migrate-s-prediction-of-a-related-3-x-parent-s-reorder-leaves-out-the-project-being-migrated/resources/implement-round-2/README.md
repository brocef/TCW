# Implement round 2: criterion 10 measured on the merged code

The spec (revision 3.1, Dependencies) asks whichever of TCW-165 and TCW-166
lands second to measure criterion 10 again on the merged code. TCW-166 landed
first, so this is that measurement.

- **The new code** is the source as committed on `fix/TCW-165` at
  `bbf95518` (main merged in at `c39b7561`, then Steps 7a, 7b and 8), taken
  with `git archive` into a folder `newtree`. No patch is applied.
- **`main`** is `main` at `eaf067b3`, the commit merged in, without this
  item's change (`git archive eaf067b3 tcw` into `maintree`). The two
  folders differ only in `tcw/migrate/config.py`.

Every script in `run2.py` imports `tcw` from the folder it is given; a check
that `newtree` and `maintree` each load their own copy, and not the
worktree's installed one, was made first.

## The scripts

They are the copies of `../spec-revision-3/` and `../spec-revision-3.1/`
that plan Step 9 asks for, edited so that they measure the source:

- `dry.py` runs the new code from `newtree` with no `PATCH` and none of
  `FIX5`, `E3D`, `ANC` or `TRIALSTAT` (the trial counts needed the patch's
  hooks and are not reported); its variant is called `new`.
- `withheld.py` runs `e2e2.py` (which also records the files) with
  `maintree` and `newtree`, no patch.
- `trees.py` compares `new` with `main` only (the spec's version also
  compared the alternative).
- `build.py` and `dry.py` call `run2.py` in place of `run.py` (the same
  runner plus a job that records file digests; its other output is the
  same).
- `go.sh` runs it all, at most three processes at once: `build.py` for the
  three sets, `cases.py`, `dry.py` on each set, `e2e2.py` on the four
  shards of the 2,522 pairs with each code, `withheld.py`, `trees.py`.
  Every path in it is absolute. It needs `gen.py` and the three
  `families-*.json` from `../spec-revision-3/` beside it.
- `against31.py OLD NEW` compares this run's outputs pair by pair with
  spec revision 3.1's (its `all-main-*.json` and `all-C-*.json`, and
  revision 3's `withheld-main.json` and `withheld-chosen.json`).
- `c166.json`: the four cases whose comparison moved, run with `main`
  just before and just after the TCW-166 merge (`180fee71^1`, `180fee71`).

`results.log` holds every summary line.

## Results, beside spec revision 3.1's

| Measurement | Spec revision 3.1 | This round |
| ----------- | ----------------- | ---------- |
| 10.1: 2,522 pairs of `families-400.json`, agree with `tcw validate`: `main` | 2,421 | 2,423 |
| 10.1: the same, new code | 2,481 | 2,482 |
| 10.1: pairs where `main` agrees and the new code does not | none | none |
| 10.1: `families-g3` and `families-s4` runs that withhold (115), agree: `main` / new | 1 / 111 | 2 / 111 |
| 10.1: of those, `main` agrees and the new code does not | `seed-s4-571` (`ws/c0/gc`) | `seed-s4-571` (`ws/c0/gc`) only |
| 10.2: dry runs settled in one round, identical to `main` (400 / g3 / s4) | 2,458 / 896 / 3,672 | 2,458 / 896 / 3,672, none differ |
| 10.2: dry runs that withhold (400 / g3 / s4) | 64 / 30 / 85 | 64 / 30 / 85 |
| 10.3: most rounds of any run | 2 | 2 (first runs); 1 (every later run of the 2,522 sequences) |
| 10.4: pairs whose first run withdraws nothing: files after it equal `main`'s | 2,458 of 2,458 | 2,458 of 2,458 |
| 10.4: the same pairs, files after the last run equal `main`'s | 2,458 of 2,458 | 2,458 of 2,458 |
| Pairs whose first run withdraws: files after it differ from `main`'s | 37 of 64 | 37 of 64 |

## Where the merged code changes the results

Compared pair by pair with spec revision 3.1's outputs (`against31.py`), no
first run changed: the order it reports, its rounds and the files it leaves
are the same as measured then, for `main` and for the new code, in all 2,522
pairs. What moved is the later runs of each family (the rest migrated
parents first): 31 pairs per code leave different files after the last run
than they did then. 30 of these pairs are the same for both codes. The
other is one pair for each code (`86-c0` for `main`, `31-c0` for the new
code), each a pair whose first run withdraws something, so its files were
already allowed to differ from `main`'s. Four comparisons changed:

- `273-gc`: both codes report `n2, n1, n0, p, n4, n3, c0, gc`; `tcw
  validate` gave no warning before and now names `n2, n4, n1, n0, p, n3,
  c0, gc`. Both disagree, before and after.
- `334-c0`: `tcw validate` warned before and gives no warning now; both
  codes report no D8 line, so both now agree (`main` +1, new code +1).
- `86-c0`: the same for `main` (+1); the new code withdraws a reorder there
  and already agreed.
- `ds4/235-c0` (a withheld run): the same for `main` (+1); the new code
  already agreed.

All four come from the TCW-166 merge itself: run with `main` just before
it (`180fee71^1`), each gives spec revision 3.1's result; just after it
(`180fee71`, the same code as `maintree`), each gives this round's. In each,
the first run's files are the same before and after, and the files after
the last run differ. So TCW-166's own placement changes what later runs of
these families write. The interaction the spec's Dependencies section
warns of (this item's entries in `family.predicted` steering TCW-166's
placement) changed nothing measured. That covers the active project's links
kept until `plan_links` returns, which change no first run's output or
files, and the second families, which give every withdrawing run the same
answer as before.

## What these families cannot show

The same as spec revision 3.1 says: the generator writes no `extends`
entries, no far project with `parent` or `children` entries and no second
workspace, and each project has one folder. So TCW-166's B20, which needs
two copies of a project, cannot arise. Nor is the part of Design 3.6 that
reads a 3.x parent's `extends` entries exercised.
