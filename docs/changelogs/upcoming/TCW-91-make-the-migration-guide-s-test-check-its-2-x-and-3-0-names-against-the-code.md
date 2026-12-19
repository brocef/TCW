## Changed

- The test of the 2.8 to 3.0.0 migration guide compares its tables with the commands, flags, hook variables and resolutions that the two versions had. `scripts/list_old_names.py` reads them from the tags and keeps them in `tests/data/old-names.json` (TCW-91).

## Fixed

- The guide names `--tags`, `--untags`, `--incl-desc` and `--include-descendants`, which 3.0.0 does not have, and the four resolutions of 2.x (TCW-91).
