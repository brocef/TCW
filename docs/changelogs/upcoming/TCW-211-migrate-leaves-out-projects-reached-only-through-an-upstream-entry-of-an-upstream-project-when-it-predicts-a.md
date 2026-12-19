## Fixed

- `tcw migrate` reads the projects above an `upstream` project of another project when it works out a load order, as TCW 4 does once the family is migrated (`Family._walk_above` in `tcw/migrate/family.py`). It left them out, so it could write a list of parents that `tcw validate` later asks to reorder, name a wrong load order (D8), or not name a far project that is still 3.x (A8) (TCW-211).
- A short taxonomy reference to a term of a project that an `upstream` project extends is written with that project's name. It became a reference to the project's own taxonomy, where the term does not exist. One that TCW 3 refused as ambiguous now stops the run (B10); one of the terms was chosen without a message (TCW-211).
