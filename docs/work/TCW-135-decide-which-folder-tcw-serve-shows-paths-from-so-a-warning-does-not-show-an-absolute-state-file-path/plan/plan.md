# Plan — tcw serve shows paths from the served project's folder

Implements `../spec/spec.md`, in the branch `auto/fixes`.

## Step 1 — Tests

- `tests/test_output_paths.py`, new: criteria 3, 4 and 5 on `shown()`.
- `tests/serve/test_shown_paths.py`, new: criteria 1, 2 and 6 through the server.

## Step 2 — The base

`tcw/output.py`: `showing_from(folder)`, a context manager that holds the base for this thread, and `shown()` reads it. `tcw/serve/server.py`, `_api`: entered beside `command_span()`; `serve` prints D3's line.

## Documentation Sync

- `docs/guide/web-viewer.md` [Guide-Topic-Change] and the capability record: one sentence.
- `docs/release-notes/upcoming/` [Public-API] and `docs/changelogs/upcoming/` [Any-Code-Change].

## Verification

A server started in a subfolder, on macOS and on Windows.
