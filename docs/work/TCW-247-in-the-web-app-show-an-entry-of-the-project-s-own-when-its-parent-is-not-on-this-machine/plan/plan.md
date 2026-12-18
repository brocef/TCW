# Plan — In the web app, show an entry of the project's own when its parent is not on this machine

Implements `../spec/spec.md`. Worked in one branch with TCW-128 and TCW-248.

## Step 1 — The store

Tests first, in `tests/test_tree_parent_missing.py`: the details of own objects (D1, D2) and the saves of D3. Then `tcw/store/fs.py`: `_found` for an own object, `_chain_texts`, and the Feature check of `update_term`.

## Step 2 — The server

Tests first, in `tests/serve/test_overrides.py`: criteria 1 and 3 to 7. Then `tcw/serve/records.py`: `unavailable` in the two detail answers and in the answers of the two saves.

## Step 3 — The page

Tests first, in `web/client/src/ui/content-views.test.tsx`: criterion 2. Then `unavailable` in `web/client/src/model/types.ts` and the reason under the "partial" line in `content-views.tsx`. `web/e2e/missing-parent.spec.ts` opens the project's own capability and saves it.

## Step 4 — Build

`pnpm build`, proved by `pnpm check:build`.

## Documentation Sync

- `docs/capabilities/web/description.md` and `docs/capabilities/web/editing/description.md`.
- `docs/guide/web-viewer.md` [Guide-Topic-Change].
- `docs/development/use-cases.md` [Project-Setup-Change]: remove UC-6's known gap, and say what the web app now does.
- `docs/release-notes/upcoming/` and `docs/changelogs/upcoming/`: one entry each.

## Verification

The QA plan on the ticket, in a real browser.
