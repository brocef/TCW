# Plan — Say what an unavailable project leaves out in the CLI's words

Implements `../spec/spec.md`. Worked in one branch with TCW-249, TCW-126 and TCW-129.

## Step 1 — Test first

`web/client/src/ui/app.test.tsx`: one test that opens each of the three pages and checks the new words and the absence of the old ones, named `TCW-127 C1`.

## Step 2 — The code

`web/client/src/ui/app.tsx`: `leftOut`.

## Step 3 — Build

`pnpm build`, proved by `pnpm check:build`.

## Documentation Sync

- `docs/guide/web-viewer.md` [Guide-Topic-Change]: "When another project cannot be read" quotes the old words.
- `docs/release-notes/upcoming/` and `docs/changelogs/upcoming/`: one entry each.

## Verification

The QA plan on the ticket.
