# Measurements for spec revision 3.1

Run after the second spec review, in memory only (no source file changed),
over the families and `main` results of `../spec-revision-3/` (its
`fam400`, `famg3`, `fams4` folders, `maintree`, and the `*-main.res.json`
and `*.jobs.json` files that `dry.py` wrote there). The paths written into
these scripts are the scratch folders they ran in; change them at the top
of each script to run elsewhere. Every output path given to `run2.py`
must be absolute (it changes into each job's folder before writing).

- `patchF.py`: `../spec-revision-3/patchE.py` with two more settings.
  `SEED=orig` makes Design 3.6 put in the projects of the pair's
  `original` list rather than `R`'s `parent` and `upstream` entries (spec
  revision 3.1); `SEEDSTAT=<file>` appends a line whenever the two sets
  differ (no run wrote one). `ALT=1` is the second spec review's
  alternative: convert `R` itself in the second family and withhold the
  reorder when the parents it returns are not the recorded reordered
  list (spec, Alternatives). The chosen design is `ANC=own FIX5=1 E3D=1
  SEED=orig`; the alternative adds `ALT=1`.
- `run2.py`: `run.py` plus a job `["__digest__", folder]` that records a
  SHA-256 digest of every file under the folder outside `.git`.
- `e2e2.py`: `e2e.py` run through `run2.py`, recording the family's
  digests after the first run (`dfirst`) and after the last (`dlast`), and
  the most rounds any later run took (`restrounds`).
- `dry2.py NAME TAG`: dry-runs `../spec-revision-3/NAME.jobs.json` with the
  worktree and `patchF.py` (settings from the environment) and compares
  with that folder's `NAME-main.res.json` (Goal 3 and rounds).
- `go.sh`: the whole run: the alternative's dry runs of `d400` and `ds4`,
  then the 2,522 pairs end to end with the alternative, the chosen design
  and `main`, at most three processes at once. The `dg3` dry run was run
  by hand the same way.
- `trees.py`: agreement and file comparison over the 2,522 pairs
  (criterion 10.4).
- `wcases.py`, `gcases.py`: the runs of `families-s4.json` and
  `families-g3.json` where either design withheld anything, as `e2e2.py`
  cases; each was run with all three codes.
- `cmp.py`: compares `e2e2.py` outputs case by case.
- `why165.py TREE FOLDER`: prints, for a dry run in `FOLDER`, each
  recorded pair and what the chosen design and the alternative decide.
- `mig.py TREE FOLDER...`: migrates each folder in order and prints its D8
  lines; used to check by hand what `n0`'s own run writes in seed 165 of
  `families-s4.json` and seed 76 of `families-g3.json`.

`results.log` holds the summaries the spec cites.
