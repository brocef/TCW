# Plan — The web app's browser back and forward buttons leave the file stage selection in place

Follows `spec/spec.md`. The web client is TypeScript and React under
`web/client/src`, tested with vitest and Testing Library in a simulated
browser (jsdom) (`pnpm test`, config in `vitest.config.ts`). `tcw serve`
serves the committed build in `tcw/serve/dist`, which `pnpm build` writes and
`pnpm check:build` compares against a fresh build. CI runs only
`pnpm check:build` for the web client (`.github/workflows/test.yml`,
`web-build` job), so the vitest, lint and type checks below are run locally.

## Steps

### 1. The failing test

File: `web/client/src/ui/app.test.tsx`.

- In `Where` (`app.test.tsx:31-43`), add a second button, **Browser
  forward**, whose click calls `navigate(1)`, beside **Browser back**.
- Add a test, `browser back and forward bring an item back on its own stage,
  not the file last edited`, placed after `coming back from a stage file's
  editor shows that stage's tab` (`app.test.tsx:343`):
  1. `serve({}, [...])` with the same two extra answers that test uses
     (`/api/work/2026-10-01-a$` answering `workDetail("2026-10-01-a")`, and
     `POST /api/work/2026-10-01-a/files` answering
     `{ path: "lessons/lessons.md", template: "" }`).
  2. `renderApp(["/work", "/work/2026-10-01-a"], 1)`.
  3. Open the **Lessons** tab (`fireEvent.mouseDown`), click **Create** in the
     tab panel, wait for the heading `Create lessons/lessons.md`, click
     **Cancel**, and wait for the Lessons tab to be selected (the existing
     behaviour, asserted so the test proves the memory was set).
  4. Click **Browser back**; wait for `where` to read `/work`.
  5. Click **Browser forward**; wait for `where` to read
     `/work/2026-10-01-a`.
  6. Expect the **Ask** tab to have `aria-selected="true"` and the
     **Lessons** tab `aria-selected="false"`.

Done when: `pnpm test web/client/src/ui/app.test.tsx` fails on this test
only, at step 6 (Lessons still selected), with every other test passing. This
was confirmed before the spec was written, with the same steps in a scratch
copy.

### 2. Forget the remembered stage on a history move

File: `web/client/src/ui/app.tsx`.

- Move the `fileStage` state declaration, with its two-line comment
  (`app.tsx:733-738`), up to just before the comment that opens the
  history-adopting block (`app.tsx:520`, "A path the page did not move to
  itself…"). Nothing else moves.
- Inside that block's inner branch (`if (route.axis !== axis || route.key !==
  selected)`, `app.tsx:528`), add `setFileStage(null)` as its first line,
  matching the order in `navigateTo` (`app.tsx:750`).
- Extend the block's comment by one clause saying that the remembered stage
  is among what is dropped, as `navigateTo` drops it.

Done when: the step 1 test passes, `coming back from a stage file's editor
shows that stage's tab` still passes, and `pnpm test`, `pnpm lint` and
`pnpm typecheck` all pass.

### 3. Rebuild the committed web client

Run `pnpm build`, then `pnpm check:build`.

Done when: `pnpm check:build` exits 0 with the rebuilt `tcw/serve/dist`
staged with the change. If another item (TCW-123, TCW-124, TCW-125 or
TCW-186) has landed on `main` first, rebase onto it before building, since
each build renames the bundle file and two builds cannot be merged by hand.

### 4. Documentation Sync

Evaluated with the `documentation-sync` skill. Entries whose trigger fires:

- `docs/changelogs/upcoming/TCW-122-the-web-app-s-browser-back-and-forward-buttons-leave-the-file-stage-selection-in-place.md`
  (Any-Code-Change): under `## Fixed`, "The web app's history moves (Back,
  Forward) clear the remembered stage-file tab, as in-app navigation does
  (`web/client/src/ui/app.tsx`)."
- `docs/release-notes/upcoming/TCW-122-the-web-app-s-browser-back-and-forward-buttons-leave-the-file-stage-selection-in-place.md`
  (Public-API, a fix a user sees): under `## Fixes`, one plain sentence:
  returning to a work item with the browser's Back or Forward button now opens
  it on its own stage, not on the tab of the file last edited.

Not firing: `README.md`, `CONTRIBUTING.md`, `docs/development/documentation.md`
(no new Markdown location), `docs/guide/jira.md`, `docs/guide/<topic>.md`
(no guide describes which tab an item page opens on: `grep -rn "tab"
docs/guide/web*.md` finds none on this), `examples/<setup>/README.md`,
`skills/<component>/SKILL.md`, `skills/configure/references/*`,
`docs/development/use-cases.md` (no setup behaves differently).

Done when: both files exist and `tcw validate` passes.

## Verification

Anything the tests cannot check:

- In a real browser, run `tcw serve` in this repository and follow the QA
  plan's scenario 1 (open an item, edit and cancel another stage's file,
  Back, Forward). The item opens on its own stage's tab. jsdom's history is
  React Router's memory history in the test, not the browser's, so this
  confirms the real `popstate` path reaches the same block.
