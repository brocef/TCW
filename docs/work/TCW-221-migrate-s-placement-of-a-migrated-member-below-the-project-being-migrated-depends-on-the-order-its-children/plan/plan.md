# Plan — Place a migrated child the same way whatever the order of the children

1. **Tests first**, in `tests/migrate/test_migrate_family_lookup.py`: criteria 1 and 2, each in both orders. _Proof:_ one order of criterion 1 fails.
2. **The links.** `_links_of` adds the projects that `extends` names; `_parents_of` loses its case.
3. The changelog and the release note.
