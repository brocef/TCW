# Plan — Make tcw migrate stop where TCW 4 refuses the place a migrated relative's manifest gives

1. **Tests first**, in `tests/migrate/test_migrate_family_lookup.py`: each row of the reproduction, for the member's own manifest and its parent's, against TCW 4's registry; criteria 2 and 3. _Proof:_ those of criterion 1 fail.
2. **The entry.** `manifest_layers_4` keeps an entry that cannot be expanded, with its problem. `_entry_answer` returns the problem of an entry. `_manifest_unread` records it.
3. **The search.** `_decide` compares after an entry of another manifest.
4. The changelog, the release note, and the upgrade guide's lines on B5 and B20.
