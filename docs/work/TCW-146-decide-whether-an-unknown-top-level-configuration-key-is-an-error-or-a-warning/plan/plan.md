# Plan: warn about an unknown configuration key

Implements `../spec/spec.md`, in the branch `auto/next`.

## Step 1: Tests

`tests/test_unknown_config_keys.py`: criteria 1 to 6.

## Step 2: The code

`tcw/validate.py`, `config_findings`: one warning for each unknown key of the shared file. `tcw/config_keys.py`: its docstring says that nothing reports such a key.

## Documentation Sync

- `docs/guide/configuration.md`, `docs/guide/linking-and-validation.md` [Guide-Topic-Change].
- `docs/development/use-cases.md` [Project-Setup-Change]: the gap under S-9 goes.
- The capability record.
- `docs/release-notes/upcoming/` [Public-API] and `docs/changelogs/upcoming/` [Any-Code-Change], one file each named by the item's folder.

## Verification

The scenarios of the QA plan by hand on macOS, the whole suite as CI runs it, and the same scenarios on the Windows computer.
