# Plan — tcw serve sees a git remote added while it runs

Implements `../spec/spec.md`, in the branch `auto/fixes`.

## Step 1 — Tests

`tests/test_worktree_remote_forms.py`: criteria 1 to 4, with real git repositories. Its helper that empties `_REPOSITORY_CACHE` by hand goes if nothing needs it.

## Step 2 — The cache

`tcw/store/project.py`: `_repository_of` caches the common directory alone; the entries are kept in the state of the command or request (`command_state`, `tcw/config.py`).

## Documentation Sync

- `docs/guide/web-viewer.md` [Guide-Topic-Change] and the capability record: what a running server sees at the next request, and what needs a restart.
- `docs/release-notes/upcoming/` [Public-API] and `docs/changelogs/upcoming/` [Any-Code-Change].

## Verification

A running server and `git remote set-url`, on macOS and on Windows.
