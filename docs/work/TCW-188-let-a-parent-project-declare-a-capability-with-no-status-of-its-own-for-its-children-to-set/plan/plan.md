# Plan: the status Delegated

Implements `../spec/spec.md`, in the branch `auto/next`.

## Step 1: Tests

`tests/test_delegated_status.py`: criteria 1 to 8.

## Step 2: The value and its fields

`tcw/store/base.py`: `CAP_STATUSES`, and `status_requirement_problems`, which `check` and `add` share.

## Step 3: The warning

`tcw/store/fs.py`, `FsCapabilitiesStore.check`: a loop over the combined view, and the same for one capability by name.

## Documentation Sync

- `docs/guide/taxonomy-and-capabilities.md` and `docs/guide/linking-and-validation.md` [Guide-Topic-Change].
- `skills/capabilities/SKILL.md` and `skills/capabilities-create/SKILL.md` [Skill-Driven-Component].
- The capability records and the term `capability/status`.
- `docs/release-notes/upcoming/` [Public-API] and `docs/changelogs/upcoming/` [Any-Code-Change], one file each named by the item's folder.

## Verification

The scenarios of the QA plan by hand on macOS, the whole suite as CI runs it, and the same scenarios on the Windows computer.
