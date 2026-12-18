# Plan — Report a ledger kept in an unfetched repository as unresolved in every tcw validate case

Implements `../spec/spec.md`.

## Step 1 — An owner whose parent's ledger is not here

Tests first, in `tests/work/test_gates.py`. Then `InheritedUnavailable.absent` (`tcw/errors.py`), `unavailable` (`tcw/store/base.py`), its caller in `tcw/store/fs.py`, and `_unchecked_from` (`tcw/work/gates.py`).

## Step 2 — The project's own store

Tests first: `test_validate_reports_a_declared_tree_store_rather_than_aborting` and the two `tcw/validate` tests on an unprovisioned declaration change their expected severity, and the work store gets one. Then `tcw/validate.py`.

## Documentation Sync

- `docs/capabilities/cli/validate-a-project`, and the guides where they say what `unresolved` covers.
- `docs/release-notes/upcoming/` and `docs/changelogs/upcoming/`: one entry each.

## Verification

The QA plan, with the command line.
