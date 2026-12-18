# Plan — The web app shows an inherited capability Status without saying it is inherited

Implements `../spec/spec.md`. Worked in one branch with TCW-247 and TCW-248, which touch the same files.

## Step 1 — The store and the server

Tests first, in `tests/serve/test_overrides.py` (criteria 1 to 4 as the server answers them) and one beside the existing `--json` tests for criterion 5. Then `status_from` in `tcw/store/base.py` (`Capability`), `_record` in `tcw/store/fs.py`, and `jsonable` in `tcw/serve/records.py`.

## Step 2 — The page

Tests first, in `web/client/src/ui/shared-components.test.tsx` (row) and `content-views.test.tsx` (page), criteria 1, 2, 4 and 6. Then `statusFrom` in `web/client/src/model/types.ts`, the row in `shared-components.tsx`, the badge in `content-views.tsx`.

## Step 3 — Build

`pnpm build`, proved by `pnpm check:build`.

## Documentation Sync

- `docs/capabilities/web/description.md`: what a row and a page say of an inherited status.
- `docs/guide/web-viewer.md` [Guide-Topic-Change]: the same, for users.
- `docs/release-notes/upcoming/` and `docs/changelogs/upcoming/`: one entry each.

## Verification

The QA plan on the ticket, in a real browser.
