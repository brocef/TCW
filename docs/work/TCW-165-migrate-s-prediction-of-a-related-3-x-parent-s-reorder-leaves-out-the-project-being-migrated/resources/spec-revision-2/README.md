# Measurements for spec revision 2

Experiments run while writing spec revision 2, in memory only: each
`patch*.py` replaces methods of `tcw.migrate.config._Converter` inside the
process that runs `tcw` (through the reviewer's `run.py`, `PATCH=<file>`); no
source file was changed. Paths in the scripts are the scratch folders they
ran in, and they read the reviewer's families (`../../review/round-1-evidence/`,
`gen.py`, built for seeds 0-399 with far projects premigrated).

- `e2e.py NAME PICKS [PATCH]`: migrate the named project, then the rest of
  its family (`ORDER=parents`: far projects highest number first, then `ws`,
  `c0`, `c1`, `gc`; otherwise the generator's order), then `tcw validate` in
  the named project; count the pairs where the D8 order and validate's order
  agree. `TREE=` picks the code: the branch, or a copy with `main`'s
  `tcw/migrate/config.py`.
- `patchA.py` (the reviewer's, in `review/round-1-evidence/`): predict again
  the projects in progress when a reorder was decided.
- `patchB.py`: A, and the re-check looks only at projects the reordered
  project's own walk places (`MODE=recheck`), or also in the in-round check
  (`MODE=all`).
- `patchC.py`: B, and reorders recorded during a trial are forgotten with it.
- `patchD.py`: C, but every project other than the active one is predicted
  again for each pair (spec Design 3b).
- `search.py`: dry-run every 3.x project of N new random families, counting
  rounds.
- `results.log`: every run's output. `all-*` and `par-*` are 2,522
  (seed, project) pairs each, in the two orders.
