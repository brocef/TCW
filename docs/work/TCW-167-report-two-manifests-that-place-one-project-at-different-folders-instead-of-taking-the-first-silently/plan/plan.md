# Plan — Report two manifests that place one project at different folders, instead of taking the first silently

1. **Failing tests** for criteria 1 to 5 in `tests/test_manifest_cousins.py`, beside those of the same step.
2. **`_answer`** reads on after the deciding entry, and records the warning. _Proof:_ criteria 1 to 4.
3. **The record** `cli/validate-a-project`, and the guide's section on how a project is found.

The riskiest is reading on: a manifest read later has to leave no problem recorded, which `record=False` already sees to.

## Documentation

- `docs/changelogs/upcoming/` and `docs/release-notes/upcoming/`, one file each.
- `docs/guide/multi-repo.md`, where the order of the lookup is told.

## Verification

The tests of manifests and of `tcw validate` on Python 3.12 and 3.14, the full suite with the batch, and the two layouts by hand.
