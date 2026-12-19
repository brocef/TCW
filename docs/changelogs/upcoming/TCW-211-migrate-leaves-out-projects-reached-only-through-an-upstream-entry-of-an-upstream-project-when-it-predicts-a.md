## Fixed

- `tcw migrate` reads the projects above an `upstream` project of another project when it works out a load order, as TCW 4 does once the family is migrated (`Family._walk_above` in `tcw/migrate/family.py`). It left them out, so it could write a list of parents that `tcw validate` later asks to reorder, name a wrong load order (D8), or not name a far project that is still 3.x (A8) (TCW-211).
- A short taxonomy reference to a term of a project that an `upstream` project extends is written with that project's name. It became a reference to the project's own taxonomy, where the term does not exist. One that TCW 3 refused as ambiguous now stops the run (B10) where the files still show it; one of the terms was chosen without a message. The run also stops at a reference that can name the term of a project, or a term in another project's folder of that name, when a project already on TCW 4 hides which of them TCW 3 read (TCW-211).
- A term of a project that TCW 3 need not have read, because only a parent of a migrated project leads to it, no longer makes a short reference ambiguous or takes a reference to the project's own term (`View.owner_among` in `tcw/migrate/references.py`) (TCW-211).
- A project that only a reference written in full by hand names, as the message of B10 asks, gets its manifest entry too (TCW-211).
- `tcw migrate` reorders the parents of a project also when that keeps, for each of taxonomy, capabilities and configuration, the order of the projects that pass it. It had to keep the whole load order. So fewer converted projects give a load-order warning (`_value_orders` in `tcw/migrate/config.py`) (TCW-211).

## Changed

- `tcw migrate` stops at a loop of parent links between the projects above an `upstream` project (B4), which TCW 4 refuses, and at a manifest there that cannot be used (B5, B20). The B4 message says that a parent, upstream or extends entry can make the loop (TCW-211).
