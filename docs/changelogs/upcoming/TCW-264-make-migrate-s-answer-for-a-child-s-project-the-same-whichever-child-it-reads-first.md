## Fixed

- `tcw migrate` depends less on which relative it reads first, where the family holds two copies of a project that a migrated relative names (`tcw/migrate/family.py`, TCW-264):
    - A lookup counts the manifests of all projects placed so far, not only of those read (`_could_consult`), and leaves out those that TCW 4 does not read when it runs in the migrated project (`_read_too`).
    - What the search found is compared again with the manifests placed later (`_settle`), as TCW 4 does (`_recheck_search_answers`), also when the entry names a folder that is not there or the search found two. One order stopped with B20 and another went through to a result that TCW 4 refuses.
    - B20 is not given where TCW 4 reads the migrated project's own new entry first, and that entry agrees with the search (`_refuses`).
    - The same holds for a project that only an `extends` names, when that makes it a parent.
    - A project that TCW 4 does not ask for stays where the search found it, also when a manifest disagrees. Before, the run stopped when it needed the project and had read that manifest first (TCW-261).
    - The project's own 4.0 parents are read before its children, as TCW 4 does, and an ancestor's question counts only the manifests read by then.
    - For an ancestor, an answer from a child's manifest that agrees with the search is compared again too, since TCW 4 has not read the child when it asks.
    - An answer is kept for each folder of the project that asks, not for its ID, so what one copy of a project is told does not stand for another copy.
    - A project is read in the folder where it was placed, also when another copy of it was read before.
    - Where several manifests place a project in one folder, B20 names the same one in every order.
