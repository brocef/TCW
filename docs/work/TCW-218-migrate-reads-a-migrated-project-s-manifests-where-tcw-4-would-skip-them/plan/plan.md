# Plan — Migrate reads a migrated project's manifests where TCW 4 would skip them

1. **Failing tests** for criteria 1 to 5 in `tests/migrate/test_migrate_family_lookup.py`, each with the answer of TCW 4's registry beside it.
2. **`manifest_layers_4`** gives layers or a problem, by TCW 4's rules. _Proof:_ criterion 4.
3. **The lookup** (`_decide`) records B5 and answers `conflict`, which every reader already takes for "not placed, and the blocker is recorded". _Proof:_ criteria 1 to 3.
4. **`clone_entries`.** _Proof:_ criterion 5.

The riskiest is step 3: a run that went through now stops. It does so only where every TCW 4 command in that relative fails for the same file.

## Documentation

- `docs/changelogs/upcoming/` and `docs/release-notes/upcoming/`, one file each.
- `docs/upgrading/migration-guide-3.X-to-4.0.0.md`: B5 gains this case.

## Verification

The migrate tests on Python 3.12 and 3.14, and the full suite with the batch.
