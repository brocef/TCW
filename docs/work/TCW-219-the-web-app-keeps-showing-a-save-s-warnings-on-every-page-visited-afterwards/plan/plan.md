# Plan — The web app keeps showing a save's warnings on every page visited afterwards

Spec: [`../spec/spec.md`](../spec/spec.md). Worked on branch `fix/TCW-206`
together with TCW-206 and TCW-220.

## Steps

**Step 1. Tests (red).** In `web/client/src/ui/app.test.tsx`, beside the
TCW-125 test "a new item's page shows the warnings its create answered with":

- AC 2: the same create with a warning; once the new item's page shows the
  box, click the tree row of `2026-10-01-a` (served as in the other tests);
  the box is gone once that item's page has loaded.
- AC 3: open an existing taxonomy entry or capability (whichever the file's
  existing save tests already serve), save it with a `PATCH` answering
  `warnings: ["…"]`; the box shows; click another axis tab; the box is gone.
- AC 4: the AC 2 flow, then the "Browser back" button the test harness
  renders; the box is gone on the page gone back to.

AC 1 and AC 5 are the existing tests at `app.test.tsx:519-592`, kept
unchanged. Done when AC 2, 3 and 4 fail with the box still shown and the
rest of the file passes.

**Step 2. The fix (green).** In `web/client/src/ui/app.tsx`:

- `navigateTo` clears the warnings with the other page state (D1).
- The history-adoption branch (`:545-554`) clears them too (D2).
- `onCreated` calls `navigateTo("work", folder, true)` first and
  `showSaveResult(message, response)` after it, and its comment says why
  (D3).

Done when the whole file passes, TCW-125's test included.

**Step 3. Checks.** `pnpm test`, `pnpm typecheck`, `pnpm lint`, from the
worktree root. Done when all pass.

## Documentation Sync

- `docs/changelogs/upcoming/TCW-219-the-web-app-keeps-showing-a-save-s-warnings-on-every-page-visited-afterwards.md`
  [Any-Code-Change]: a `## Fixed` entry.
- `docs/release-notes/upcoming/<same folder name>.md` [Public-API]: a
  `## Fixes` entry.
- `docs/guide/web-viewer.md` [Guide-Topic-Change]: read for any sentence on
  how long the "Saved with validation issues" box stays; brought into line if
  one is found, else does not fire.
- The rest do not fire: no command, key, setup, skill or example changes.

## Verification

- A by-hand check in a browser is left to qa (the QA plan's four
  scenarios); the component tests render the whole app over a faked server,
  which covers the state logic but not the look.
