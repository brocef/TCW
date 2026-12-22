# Plan — Run CI on Python 3.12 as well

Implements `../spec/spec.md`, in one branch with TCW-207.

## Step 1 — The matrix

`.github/workflows/test.yml`: add 3.12 to `python-version` and rewrite the comment above it. Done when a run started on the branch by hand (`gh workflow run test.yml --ref <branch>`) passes with that job in it.

## Documentation Sync

- `docs/changelogs/upcoming/` [Any-Code-Change]: one entry, under Internal.
- `CONTRIBUTING.md` [Contributor-Workflow-Change]: does not name the Python versions CI runs, so no change here. TCW-207 changes its Windows section.
- No other entry fires: nothing a user sees changes.

## Verification

The CI run itself.
