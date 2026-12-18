# Plan — Read the served project's own entry once on first load

Implements `../spec/spec.md`. Worked in one branch with TCW-249, TCW-127 and TCW-129.

## Step 1 — Tests first

`web/client/src/ui/app.test.tsx`: one test for each of criteria 1 to 4, named `TCW-126 C<n>`. Criterion 3 passes today; it is proved by a mutation in step 3.

## Step 2 — The code

`web/client/src/ui/app.tsx`: `listsRead`, raised in `applyRecords`, used where `listRead` and `against` use `data` now.

## Step 3 — Mutation checks

Depend on `data` again: C1, C2 and C4 must fail. Depend on the list's own array: C3 must fail.

## Step 4 — Build

`pnpm build`, proved by `pnpm check:build`.

## Documentation Sync

- `docs/changelogs/upcoming/`: one entry. No release note: nothing a user sees changes.

## Verification

The QA plan on the ticket, which counts requests in a real browser.
