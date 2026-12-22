# Plan — Name a blocker in a project whose Jira settings are not here

Implements `../spec/spec.md`, in the branch `auto/fixes`.

## Step 1 — Tests

`tests/work/test_blocker_undecided.py`, new: criteria 1, 2, 4 and 5. Criterion 3 is `test_a_parent_whose_jira_settings_are_undecided_stops_with_exit_7` in `tests/work/jira/test_jira_recorded.py`, to which `--blocked-by` is added.

## Step 2 — The lookup

`tcw/work/open.py`: `existing_item`. `tcw/work/cli.py`: its two callers.

## Documentation Sync

- `docs/guide/work.md` [Guide-Topic-Change] where it says what a blocker needs, and the capability record.
- `docs/release-notes/upcoming/` [Public-API] and `docs/changelogs/upcoming/` [Any-Code-Change].

## Verification

By hand with two scratch projects, on macOS and on Windows.
