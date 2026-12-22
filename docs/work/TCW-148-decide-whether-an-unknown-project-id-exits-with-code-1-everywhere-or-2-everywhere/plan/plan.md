# Plan: one exit code for an unknown project ID

Implements `../spec/spec.md`, in the branch `auto/next`.

## Step 1: Tests

`tests/test_scope_reader.py` and `tests/test_exit_codes` cases: criteria 1 and 2.

## Step 2: The code

`tcw/scope.py`: `cover` raises what `_not_covered` returns, `UnknownProject` or `UsageError`. `tcw/serve/records.py`, `scope_of`: both become 400.

## Documentation Sync

- `docs/guide/cli.md` [Guide-Topic-Change]: the paragraph on `--project`, and the table.
- The capability record.
- `docs/release-notes/upcoming/` [Public-API] and `docs/changelogs/upcoming/` [Any-Code-Change], one file each named by the item's folder.

## Verification

The scenarios of the QA plan by hand on macOS, the whole suite as CI runs it, and the same scenarios on the Windows computer.
