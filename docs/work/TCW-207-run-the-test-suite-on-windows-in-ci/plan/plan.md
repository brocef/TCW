# Plan — Run the test suite on Windows in CI

Implements `../spec/spec.md`, in the branch `auto/ci` with TCW-90.

## Step 1 — migrate (D5)

A test in `tests/migrate/test_migrate_manifests.py` that gives a path with `\` and stands in for either system, then `_plan_entry` in `tcw/migrate/config.py`.

## Step 2 — The tests (D4)

`tests/migrate/test_migrate_family_lookup.py`, `tests/test_manifest_cousins.py`, `tests/test_broken_neighbour.py`, `tests/test_tree_move.py`, `tests/test_rewrite.py`, `tests/test_cli_contract.py`. Done when the Windows session's run of the suite passes.

## Step 3 — The job and the line ends (D1 to D3)

`.github/workflows/test.yml`, `.gitattributes`. Done when a run started on the branch passes.

## Documentation Sync

- `CONTRIBUTING.md` [Contributor-Workflow-Change]: "On Windows".
- `docs/development/use-cases.md` [Project-Setup-Change]: S-12.
- The capability record.
- `docs/release-notes/upcoming/` [Public-API] for D5, and `docs/changelogs/upcoming/` [Any-Code-Change].

## Verification

CI on the branch, and the suite on the Windows computer with Python 3.12 and 3.14.
