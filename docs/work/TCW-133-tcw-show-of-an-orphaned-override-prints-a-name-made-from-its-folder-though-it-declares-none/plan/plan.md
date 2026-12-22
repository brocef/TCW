# Plan — tcw show of an orphaned override says that it declares no name

Implements `../spec/spec.md`, in the branch `auto/fixes`.

## Step 1 — Tests

`tests/test_show_incomplete.py`, new: criteria 1 to 5, on both axes. They fail on the made-up name.

## Step 2 — The record and the two commands

- `tcw/store/base.py`: `Term` and `Capability` gain `missing` and whether a name is declared.
- `tcw/store/fs.py`: both `_record` functions fill them; `_incomplete` takes the parts, so `validate` and `show` share one sentence.
- `tcw/taxonomy/cli.py`, `tcw/capabilities/cli.py`: D2, D3 and D4.

## Documentation Sync

- `docs/guide/taxonomy-and-capabilities.md` [Guide-Topic-Change]: "An override whose original moved" says what `show` prints.
- The two capability records.
- `docs/release-notes/upcoming/` [Public-API] and `docs/changelogs/upcoming/` [Any-Code-Change].

## Verification

The reproduction by hand, on macOS and on Windows.
