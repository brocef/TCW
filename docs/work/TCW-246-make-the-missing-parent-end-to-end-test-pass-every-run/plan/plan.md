# Plan — Make the missing-parent end-to-end test pass every run

Implements `../spec/spec.md`, D1 to D8. Browser code in
`web/client/src/ui/app.tsx`, its tests, the end-to-end test, and the rebuilt
`tcw/serve/dist`. No Python change. Worked in the worktree
`.claude/worktrees/TCW-246`, branch `fix/TCW-246`.

## Step 1 — Tests first

`web/client/src/ui/app.test.tsx`: a helper that serves a missing parent (both
`scope=up` reads answer 503) and can hold those reads or the board's. One test
for each of criteria 1 to 9 and 12 to 18, named `TCW-246 C<n>`. Run them against today's
code and read each failure. C2's "suggestions last" half passes today and is
checked by a mutation in step 3 instead.

Change TCW-186's tests where D5 says: "a listed term read again after it
failed…" (Other's page no longer shows Thing's failure) and "a listed term's
failed read leaves the board's error" (both are shown).

Steps 1 and 2 land in one commit, so that the tests pass after it.

## Step 2 — The code

In `app.tsx`:

1. `type TRead` and `failures`, a partial record from `TRead` to message, in
   place of `TLoadError`, `listError` and `loadProblem`. `settle(results)`
   merges in one update: a message sets, an empty string clears (D1).
2. `readAxis` reads an axis's list and its suggestions, each settled alone, and
   the project's own list when the suggestions failed (D2, D3). `applyRecords`
   stores what succeeded and settles the rest. `loadRecords` returns the first
   **list** failure's text, or "", and no longer throws (D6). Its callers:
   `save`, `refreshConflict`.
3. The board's and the project's reads settle their own. `load` goes:
   Retry and `reloadBoard` raise a number the two effects depend on (D1).
4. The record effect stores a listed entry's failure in its answer, and takes
   `detailVersion` so Retry reads it again (D5). `failedAnswer` keeps a page
   already shown, for both detail effects (D7).
5. The pane draws the notice, then the page (D4).

## Step 3 — Mutation checks

Break each behavior of D1 to D8 in a scratch copy and confirm that the test
named for it fails. The implement round lists them.

## Step 4 — End to end

`web/e2e/missing-parent.spec.ts`: the fixture gains a capability before the
parent is added; a test for the tree, and one that holds the suggestion reads
until a title is typed. Build, then run the file 20 times and the whole suite
once.

## Step 5 — Documentation

Entries expected to fire (`tcw work docs`): `docs/guide/web-viewer.md` ("When
another project cannot be read"), the `tcw.capabilities/web` description, the
release note and changelog entries named by this item's folder, and
`docs/development/use-cases.md` UC-6 (a known gap naming the separate item).
File that item first.

## Step 6 — Checks

`pnpm test`, `pnpm lint`, `pnpm typecheck`, `pnpm build` then
`pnpm check:build` after committing, the end-to-end suite, and `pytest` as CI
runs it.

## Verification

What the tests cannot check: how the notice looks above a form and above a page,
in the light and dark themes. Looked at in a browser during qa, with the QA
plan's scenarios.
