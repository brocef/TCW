# Plan: Jira settings in a parent that keeps its work in files

Implements `../spec/spec.md`, in the branch `auto/next`.

## Step 1: Tests

`tests/test_inherited_config.py`: criteria 1 to 3; the test that holds today's error changes.

## Step 2: The code

`tcw/work/config.py`: no finding for `work.jira` itself; `tcw/work/jira/config.py`: a check of names alone, used there.

## Documentation Sync

- `docs/guide/jira.md` [Jira-Change] and `docs/guide/configuration.md` [Guide-Topic-Change].
- `skills/configure/references/jira.md` [Configuration-Key-Change].
- The two capability records.
- `docs/release-notes/upcoming/` [Public-API] and `docs/changelogs/upcoming/` [Any-Code-Change], one file each named by the item's folder.

## Verification

The scenarios of the QA plan by hand on macOS, the whole suite as CI runs it, and the same scenarios on the Windows computer.
