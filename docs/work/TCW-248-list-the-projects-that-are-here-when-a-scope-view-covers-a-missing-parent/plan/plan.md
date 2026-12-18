# Plan — List the projects that are here when a --scope view covers a missing parent

Implements `../spec/spec.md`. Worked in one branch with TCW-128 and TCW-247, after them: D2 uses TCW-247's reading of a detail.

## Step 1 — The list

Tests first, in `tests/test_scope_trees.py`: criteria 1 to 5. Then `list_rows` in `tcw/tree_scope.py`.

## Step 2 — The web app

Tests first, in `tests/serve/test_overrides.py`: criterion 6. Then `_read_for_detail` in `tcw/store/fs.py`, which falls back to the owner's declaration whichever project owns the entry.

## Documentation Sync

- `docs/development/use-cases.md` [Project-Setup-Change]: UC-6.
- `docs/guide/cli.md` [Public-CLI-API] and `docs/guide/multi-repo.md`, `docs/guide/taxonomy-and-capabilities.md`, `docs/guide/web-viewer.md` [Guide-Topic-Change].
- `docs/capabilities/`: the records in `capabilities.yaml`.
- `docs/release-notes/upcoming/` and `docs/changelogs/upcoming/`: one entry each.

## Verification

The QA plan on the ticket, with the command line and in a real browser.
