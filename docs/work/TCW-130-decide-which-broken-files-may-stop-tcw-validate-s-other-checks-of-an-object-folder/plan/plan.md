# Plan — A broken file stops only the checks that read it

Implements `../spec/spec.md`, in the branch `auto/fixes`.

## Step 1 — Tests

`tests/test_validate_checks.py`: criteria 1 to 7.

## Step 2 — What stops the checks

`tcw/validate.py`, `_file_findings`: D1, from the same walk of the stores it already makes.

## Step 3 — The shape of the stores

`tcw/validate.py`, the part that runs when the checks are skipped: D2 and D3, through the function each store's own check uses.

## Documentation Sync

- `docs/guide/linking-and-validation.md` [Guide-Topic-Change]: what stops the two checks.
- The capability record.
- `docs/release-notes/upcoming/` [Public-API] and `docs/changelogs/upcoming/` [Any-Code-Change].

## Verification

The reproduction by hand, on macOS and on Windows.
