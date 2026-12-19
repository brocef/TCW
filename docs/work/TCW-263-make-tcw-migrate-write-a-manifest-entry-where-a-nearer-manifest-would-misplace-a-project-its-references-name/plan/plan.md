# Plan — Write a manifest entry for a project that only the references name

1. **Tests first**, in `tests/migrate/test_migrate_family_lookup.py`: criteria 1 to 5. _Proof:_ the tests of criterion 1 fail.
2. **The entries.** `add_named` in `tcw/migrate/config.py`, beside `plan_manifests`; it uses `_plan_entry` and `_overruled`.
3. **The order.** `make_plan` (`tcw/migrate/plan.py`) plans the stores before it finishes the manifests.
4. **Documents.** The guide's paragraph on manifest entries, the changelog and the release note.
5. The full suite on Python 3.12 and 3.14, and the reproduction by hand.
