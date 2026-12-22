# Plan — Say why the user-wide file takes no tcw-version line

Implements `../spec/spec.md`, in the branch `auto/fixes`.

## Step 1 — Tests, then the message

`tests/config/test_personal_merge.py`: criteria 1 to 3. Then `_allowed` in `tcw/config.py`.

## Documentation Sync

- `docs/guide/configuration.md` [Guide-Topic-Change], `skills/configure/references/personal.md` and `skills/configure/references/work.md` [Configuration-Key-Change]: they quote the old message or give no reason.
- The capability record.
- `docs/release-notes/upcoming/` [Public-API] and `docs/changelogs/upcoming/` [Any-Code-Change].

## Verification

The reproduction by hand, on macOS and on Windows.
