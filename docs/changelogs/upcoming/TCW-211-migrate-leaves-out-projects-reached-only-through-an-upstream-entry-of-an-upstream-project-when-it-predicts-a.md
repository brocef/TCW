## Fixed

- `tcw migrate` reads the projects above an `upstream` project of another project when it works out a load order, as TCW 4 does once the family is migrated (`Family._walk_above` in `tcw/migrate/family.py`). It left them out, so it could write a list of parents that `tcw validate` later asks to reorder, name a wrong load order (D8), or not name a far project that is still 3.x (A8) (TCW-211).
- A short taxonomy reference to a term of a project that an `upstream` project extends is written with that project's name. It became a reference to the project's own taxonomy, where the term does not exist. One that TCW 3 refused as ambiguous now stops the run (B10); one of the terms was chosen without a message. A term of a project that TCW 3 need not have read no longer makes a reference ambiguous (TCW-211).
- `tcw migrate` reorders the parents of a project also when that only moves projects that pass nothing to it, so fewer converted projects give a load-order warning (`_value_orders` in `tcw/migrate/config.py`) (TCW-211).

## Changed

- `tcw migrate` stops at a loop of parent links between the projects above an `upstream` project (B4), which TCW 4 refuses, and at a manifest there that cannot be used (B5, B20). The B4 message says that a parent, upstream or extends entry can make the loop (TCW-211).
