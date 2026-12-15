# Plan — The web app's create form ignores the warnings in the server's answer

Follows `spec/spec.md`. The web client is TypeScript and React under
`web/client/src`, tested with vitest and Testing Library in a simulated
browser (jsdom) (`pnpm test`, config in `vitest.config.ts`). `tcw serve`
serves the committed build in `tcw/serve/dist`, which `pnpm build` writes and
`pnpm check:build` compares against a fresh build. CI runs only
`pnpm check:build` for the web client (`.github/workflows/test.yml`,
`web-build` job), so the vitest, lint and type checks below are run locally.

## Steps

### 1. The failing tests

File: `web/client/src/ui/app.test.tsx`, after `a saved new item opens its
page without asking about unsaved changes` (`app.test.tsx:466`).

- `a new item's page shows the warnings its create answered with`:
  1. `serve({}, [...])` with `POST /api/work` (`/^POST \/api\/work$/`)
     answering 201 `{ "full-id": "p.work/2026-10-02-new", warnings: ["the
     parent is not checked", { severity: "warning", where: "parent",
     message: "q.work/2026-01-01-x: Jira shows no link" }] }`, and
     `/api/work/2026-10-02-new$` answering `workDetail("2026-10-02-new")`.
  2. `renderApp("/work")`; click **+ New item**, set **Title** to `New`,
     click **Save**.
  3. Wait for `where` to read `/work/2026-10-02-new`, then for the item's
     tabs (`findAllByRole("tab")`), so the check happens after the move.
  4. Expect an alert containing `Saved with validation issues`, with list
     items `the parent is not checked` and `warning: parent:
     q.work/2026-01-01-x: Jira shows no link`.
- In the existing test `a saved new item opens its page without asking about
  unsaved changes`, add after the move: `expect(screen.queryByText("Saved
  with validation issues")).toBeNull()`.

File: `web/client/src/ui/work-forms.test.tsx`.

- In `in this project, unticking the first stage leaves it in the inbox
  stage` (`work-forms.test.tsx:262`), change the assertion at lines 277-280
  to expect a third argument, `{ "full-id": "p.work/2026-10-15-new" }` (the
  answer the test's fake server gives).

Done when: the new app test fails at step 4 (no such alert, as the
reproduction found); the form test fails because `onCreated` was called with
two arguments; every other test passes.

### 2. Pass the answer from the form

File: `web/client/src/ui/work-forms.tsx`.

- `onCreated`'s type (`work-forms.tsx:442`) becomes `(folder: string | null,
  message: string, response: unknown) => void`; its doc comment (lines
  440-441) adds "and the server's answer, whose warnings the page shows".
- The success call (`work-forms.tsx:504`) passes `result.data` as the third
  argument.

### 3. Show the answer's warnings

File: `web/client/src/ui/app.tsx`.

- In the `NewItemForm` handler (`app.tsx:1652-1659`), take the third
  parameter, `response`, and call `showSaveResult(message, response)` in
  place of `showToast(message)`. It stays the first line, before
  `navigateTo`, with a one-line comment that `navigateTo` does not clear
  `warnings`, so they are shown on the new item's page.

The form test passes after step 2; the app test passes only after step 3.

Done when: every test in step 1 passes, and `pnpm test`, `pnpm lint` and
`pnpm typecheck` pass.

### 4. Rebuild the committed web client

Run `pnpm build`, then `pnpm check:build`.

Done when: `pnpm check:build` exits 0 with the rebuilt `tcw/serve/dist`
staged with the change. If TCW-122, TCW-123, TCW-124 or TCW-186 has landed
on `main` first, rebase onto it before building, since each build renames the
bundle file.

### 5. Documentation Sync

Evaluated with the `documentation-sync` skill. Entries whose trigger fires:

- `docs/guide/web-viewer.md` (Guide-Topic-Change): the paragraph on a parent
  or blocker in another project in Jira mode (`web-viewer.md:211-214`) ends
  "and Jira shows no link for it." Add that the page says so after the item
  is made, in the box of warnings shown after a save. In the field list, the
  Parent and blocked-by entry (`web-viewer.md:236-244`) already says another
  project's item "is kept with the warning …"; add that the same warning is
  repeated after the item is created.
- `docs/changelogs/upcoming/TCW-125-the-web-app-s-create-form-ignores-the-warnings-in-the-server-s-answer.md`
  (Any-Code-Change): under `## Fixed`, "`NewItemForm` passes the create
  answer to `onCreated`, and the app shows its `warnings` with
  `showSaveResult`, as every other save does (`web/client/src/ui/work-forms.tsx`,
  `web/client/src/ui/app.tsx`)."
- `docs/release-notes/upcoming/TCW-125-the-web-app-s-create-form-ignores-the-warnings-in-the-server-s-answer.md`
  (Public-API, a fix a user sees): under `## Fixes`, one plain sentence:
  creating a work item in the web app now shows the warnings the server
  returns, such as a parent in another project that Jira shows no link for.

Not firing: `README.md`, `CONTRIBUTING.md`, `docs/development/documentation.md`,
`docs/guide/jira.md` (it describes what `tcw work` does to a ticket, which
does not change), `examples/<setup>/README.md`, `skills/<component>/SKILL.md`,
`skills/configure/references/*`, `docs/development/use-cases.md` (S-3's
requirement is already written; the fix meets it rather than changing it).

Done when: the guide is edited, both upcoming files exist, and `tcw validate`
passes.

## Verification

Anything the tests cannot check:

- With a real server: in this repository's checkout, the Jira-mode create is
  covered only by the faked answer in step 1. Run `tcw serve` in a
  filesystem-mode project that has a related project on this machine and
  follow the QA plan's scenario 1, which goes through the real
  `/api/work` handler and confirms the server's finding reaches the box in
  the form `warning: parent: …`.
