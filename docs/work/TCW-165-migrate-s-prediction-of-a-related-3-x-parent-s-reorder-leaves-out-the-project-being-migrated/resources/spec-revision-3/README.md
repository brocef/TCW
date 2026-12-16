# Measurements for spec revision 3

Experiments run while writing spec revision 3, in memory only: `patchE.py`
replaces methods of `tcw.migrate.config._Converter` inside the process that
runs `tcw` (through `run.py`, environment `PATCH=<file>`); no source file was
changed. The code measured is the branch at `caae892e` (revision 1's
implementation) with the patch; `main` is a copy of that tree's `tcw/`
with `main`'s `tcw/migrate/config.py` (`maintree`, made by hand:
`cp -R <worktree>/tcw maintree/ && git show main:tcw/migrate/config.py >
maintree/tcw/migrate/config.py`). The paths written into the scripts are
the scratch folders they ran in (the worktree's `.venv/bin/python`, the
worktree, `r3/`); change them at the top of each script to run elsewhere.

## The families

- `gen.py` is review round 1's generator, unchanged. **It adds the
  environment variable `OFF` to the seed**, and the review ran it with
  `OFF=1000`; its other variable, `THREE`, only decides which far projects
  are migrated first and does not change any file's text.
- `families-400.json`: review round 1's 400 families (`OFF=1000`): for each
  seed, the far projects it migrated first (`premigrate`, in order) and the
  3.x projects (`targets`), copied from the review's `state.json`.
- `families-g3.json`: the spec review's 150 families (`OFF=20000`,
  `THREE=0.8`), made with `lists.py 20000 0.8 150`.
- `families-s4.json`: 600 more (`OFF=30000`, `THREE=0.8`), made with
  `lists.py 30000 0.8 600`.
- `build.py LISTS OFF DIR TREE`: rebuilds a set with `gen.py` and migrates
  its `premigrate` projects with the code at `TREE` (`maintree` here).
  Rebuilt this way, all 2,826 files of the 400 families equal the review's.
- `fixtures.json`: the named families of the spec, by the text of every
  file, the folders that are git repositories, the projects migrated first,
  and the runs (`first`, `rest` in order, `validate`). The `seed-*` entries
  are `gen.py` with `OFF=1000`; the others were written by hand.
  `mkhand.py fixtures.json DIR TREE` builds them; `hand.json` is the
  hand-made part on its own.

## The scripts

- `run.py TREE JOBS OUT`: review round 1's in-process runner; counts the
  rounds of each run (calls of `recheck`). It changes into each job's
  folder and writes `OUT` afterwards, so **`OUT` must be an absolute
  path**; a relative one is written into the last job's folder.
- `e2e.py TREE CASES OUT [PATCH]`: for each case, copy its family, migrate
  `first`, then each of `rest`, then `tcw validate` in `validate`; record
  the order the first run's D8 line names and the order validate's warning
  names (None when none).
- `cases.py FAMDIR LISTS N`: writes the pair lists `runall.sh` reads
  (`all-cases-{0..3}.json`; made with `cases.py <dir>/fam400
  families-400.json 4`).
- `runall.sh`: the 2,522 pairs of `families-400.json`
  (`all-cases-{0..3}.json`, parents first), at most three processes at
  once; `JOBS` names variant:shard pairs (`E` is `patchE.py` alone, `C` the
  chosen design, `main` main's code).
- `dbg.py`, `dbg2.py`, `ppa.py`: print the pairs each round records and
  checks, the graphs compared, and `family.predicted` after planning. `compare400.py` compares the
  outputs.
- `both.sh`: the chosen design over everything: `runall.sh` with `C`, the
  three `dry.py` sets, and `withheld.py`.
- `fixcheck.sh`: every run of `fixtures.json` with `main`, revision 1,
  revision 2's design (`../spec-revision-2/patchD.py`), `patchE.py` alone,
  and the chosen design, with the rounds each first run took.
- `dry.py FAMDIR LISTS NAME`: dry-runs every 3.x project of a set with
  `main` and with the chosen design (it always sets `PATCH=patchE.py`
  with `FIX5`, `E3D` and `ANC`; to measure the source, copy it and remove
  that, as plan Step 9 says; `withheld.py` the same): rounds, and
  whether every run settled in one round prints byte for byte what `main`
  prints (Goal 3). With `TRIALSTAT`, it also counts re-checks that met a
  reorder recorded during a trial, and how many of those failed.
- `withheld.py`: the pairs of `families-g3.json` and `families-s4.json`
  where the chosen design withheld anything (from `dry.py`'s output), run
  end to end with both codes.
- `patchE.py`: spec Design 3.1-3.4. `FIX5=1` adds spec Design 2;
  `E3D=1` adds Design 3.5 (revision 2's 3d); `ANC=own` adds Design 3.6.
  The chosen design is `patchE.py` with all three. (`ANC=1`, which copied
  this run's own predictions of `R`'s parents, fixed none of the five
  cause-D runs and was dropped.) `TRIALSTAT=<file>` writes one line per re-check:
  the pairs recorded only during a trial, and which of them failed.

## Order of a full run

`build.py` for each set (into `fam400`, `famg3`, `fams4`), `cases.py`,
`runall.sh` (default `JOBS` for `patchE.py` alone and `main`), then
`both.sh` (the chosen design: `runall.sh` with `C`, `dry.py` on each set,
`withheld.py`), `compare400.py`, and `fixcheck.sh`. About two hours on one
machine with three processes.

## Results

`results.log` holds every summary line, in the order the spec cites them;
`fixcheck.log` the named families run by run. Revision 2's `patchD.py`
figures are from `../spec-revision-2/results.log` (`par-D`) over the same
families.
