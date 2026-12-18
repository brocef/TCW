# Plan — Close the properties form when the browser's Back button changes the web app's scope

Implements `../spec/spec.md`. Worked in one branch with TCW-126, TCW-127 and TCW-129, which touch the same files or the same build.

## Step 1 — Tests first

`web/client/src/ui/app.test.tsx`: one test for each of criteria 1 to 5, named `TCW-249 C<n>`. Run them, and read why each fails. C5 passes today; it is proved by a mutation in step 3.

## Step 2 — The code

`web/client/src/ui/app.tsx`: D1 in `blocker`, D2 where `shownPath` is compared.

## Step 3 — Mutation checks

Undo D1 alone, then D2 alone, then compare raw query strings, and confirm that a test named for each fails.

## Step 4 — Build

`pnpm build`, which rewrites `tcw/serve/dist`. `pnpm check:build` proves it.

## Documentation Sync

- `docs/guide/web-viewer.md` [Guide-Topic-Change]: say what Back does across a scope, if the guide speaks of the scope control and open forms.
- `docs/release-notes/upcoming/` and `docs/changelogs/upcoming/`: one entry each.

## Verification

The QA plan on the ticket, in a real browser, since the tests run the app without one.
