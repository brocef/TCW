# Plan — Show a save's warnings only on the saved record's page, in the two cases the web app still gets wrong

Implements the spec (`../spec/spec.md`, D1 to D7, criteria 1 to 20). All code
is browser-side, in `web/client/src/ui/`. No Python changes except the
rebuilt `tcw/serve/dist`.

**Where the work is done.** In a git worktree at
`.claude/worktrees/TCW-245` on a branch `fix/TCW-245` cut from `main`, as the
implement stage's instructions require, with its own `pnpm install`. No
Python source changes, so the shared editable install is not affected.
Merged to `main` after review.

**Checks after every step.** `pnpm test`, `pnpm typecheck` and `pnpm lint`
pass. A step that adds tests names which ones must fail before its code
change and pass after it. Each test is first run against the code before
the step, and its failure is read for the expected reason, not only seen to
be red.

## Step 1 — A test helper that holds a request's answer

**Changes** `web/client/src/ui/app.test.tsx`.

Add `holdRequest(method: string, path: RegExp): { release(): void;
reached: Promise<void> }`. It wraps the `globalThis.fetch` that `serve()`
installed (so call it after `serve`). The first request whose method and URL
match waits until `release()` is called, then gets the faked answer. Every
other request is answered at once. `reached` resolves when the held request
is sent. It is modeled on the existing hold at `app.test.tsx:1078-1089`, and
that test is not changed.

Add `leaveTo(name: RegExp)`. It spies on `window.confirm` returning true,
clicks the tree row with that name, asserts the confirm was asked once, and
restores the spy. This is the spec's "Leave".

**Done when** the suite passes unchanged. The helpers are used from step 3
on, since an unused helper fails `pnpm lint`'s unused-variable rule. So
steps 1 and 3 land in one commit, with step 1 written first.

## Step 2 — The visit number and the refs (D1), no behavior change

**Changes** `web/client/src/ui/app.tsx`.

1. `const pageNow = pageKey(axis, selected ?? "") + "\u0000" + scopeKey`,
   computed in the render after the history-adoption block (`:544-556`).
2. State `const [visit, setVisit] = useState(0)` and
   `const [shownPage, setShownPage] = useState(pageNow)`. Right after
   `pageNow`: `if (pageNow !== shownPage) { setShownPage(pageNow);
   setVisit((v) => v + 1) }`. This is the same adopt-while-rendering
   pattern as `shownPath`.
3. A ref `current = useRef({ visit: 0, scope: scopeKey, editor: null as
   number | null, workMode: null as TWorkMode })`, filled in a
   `useLayoutEffect` with no dependency list, so it runs on every applied
   render: `current.current = { visit, scope: scopeKey, editor: editor?.id
   ?? null, workMode }`. The `editor` field is added in step 3; until then
   it is left out.
4. A helper inside `App`, `isCurrent(started: { visit: number; editor?:
   number | null })`. It returns `current.current.visit === started.visit`,
   and when `editor` is given, also `current.current.editor ===
   started.editor`.

**Done when** the suite, typecheck and lint pass, with no test changed.
The lint run checks the ref is written only in the layout effect
(`react-hooks/refs`).

## Step 3 — Record saves: D2, D5, D7 for `save` (criteria 1, 2, 3, 7, 10, 16)

**Tests first**, in `app.test.tsx`, each failing against step 2's code:

- **C1** "TCW-245 C1: a record save's warnings do not follow the user to
  another page". Two capabilities A and B. Edit A, change the name, Save;
  `holdRequest("PATCH", /capabilities\/a$/)`; `leaveTo(/B/)`; release with
  `warnings: ["Partial requires Gaps"]`. B's page shows no warning box, and
  the toast "Saved with 1 validation issue" is shown. Fails today: box
  shown.
- **C2** "…a form opened on the next page survives the late answer". As C1,
  then click Edit on B (its Save button enabled) and change B's name before
  the release. After it, B's form is open with the new name, and a click on
  a third capability C calls `confirm`. Fails today: the form is closed, and
  its Save button is disabled.
- **C3** "…a refused save shows nothing on the next page". As C2, but
  release with `409` and the stale-revision body `isStaleWrite` reads. B's
  form shows no error text and no "changed elsewhere" banner. Fails today:
  the conflict banner shows.
- **C7** "…'+ Create' during an edit save". Edit A, Save, hold; click
  "+ Create Capabilities" (enabled) with confirm returning true; release
  with a warning. The create form is open and no box is shown. Fails today:
  the create form is closed and the box is shown.
- **C10** "…an edit cancelled and reopened keeps its new draft". Edit A,
  Save, hold; Cancel (confirm true); Edit; change the name. The Save button
  is enabled. Release. The form is open with the new name, and Save is
  still enabled. Fails today: Save is disabled, then the form closes.
- **C16** "…a late answer does not read the old scope's lists". The project
  has `scopes` (as the test at `:1064` sets up). Edit A, Save, hold; change
  the scope (confirm true); wait for the new scope's list read; count the
  list reads; release. No further `GET /api/capabilities` without the new
  scope's query is sent, and the list shown is the new scope's. Fails today:
  the old scope's list read is sent after the release.

**Code**, in `web/client/src/ui/ui-types.ts` and `app.tsx`:

1. `TEditorSession`: both variants gain `id: number`. `enterCreate`
   (`:966`) and `enterCore` (`:990`) set `id: nextEditor.current++`, from a
   ref `nextEditor = useRef(1)` that is written only in these event
   handlers. `setDraft` (`:954`) already spreads `current`, so it keeps
   `id`.
2. **D5.** Replace `const [saving, setSaving] = useState(false)` with
   `const [savingEditor, setSavingEditor] = useState<number | null>(null)`
   and `const saving = editor !== null && savingEditor === editor.id`. Every
   read of `saving` stays as it is (`:1049`, `:1660`). `save` sets
   `setSavingEditor(id)` at its start. Its `finally` runs
   `setSavingEditor((s) => (s === id ? null : s))`.
3. **Message wording.** Extract `saveMessage(message, findings)` from
   `showSaveResult` (`:303-314`): the "… with N validation issue(s)" text.
   `showSaveResult` uses it, and late answers use it for their toast.
4. **D2 in `save`** (`:1048-1163`). At the start, take `started = { visit,
   editor: editor.id }` and `startScope = scopeKey`, and `const id =
   editor.id`. Right after the request's answer (create or update) and
   before any state change, `const live = isCurrent(started)`.
   - Not live, success: `showToast(saveMessage(label,
     findingLines(result.data)))`; then, if `current.current.scope ===
     startScope`, read the lists (step 5 moves the list read out of the
     `try`; here, the existing `await loadRecords(project)` is kept, guarded
     by that scope test). Return.
   - Not live, failure (stale write, refusal, thrown error): return without
     setting `conflict` or `errors`.
   - Live: as today. Step 5 adds D4 for a create.

   The `catch` block reaches state only through the same `live` value. A
   throw before the answer (the request itself) counts as the answer, and
   the check is taken in `catch`.

**Done when** C1, C2, C3, C7, C10 and C16 pass, each after failing for the
reason named. The whole suite passes, TCW-219's four tests among them.

## Step 4 — Work forms, file opening, the new-item form (criteria 4, 5, 6; D3, D7)

**Tests first**, each failing against step 3's code:

- **C4** "TCW-245 C4: a work file save's warnings do not follow the user".
  Open item X's stage file form, type, Save; hold the `PUT`; `leaveTo` item
  Y; release with a warning. Y's page shows no box.
- **C5** "…a new-item create the user left does not move them". Open the
  new-item form, fill in the title, Create; hold `POST /api/work`;
  `leaveTo(/Alpha/)`; release with `full-id` and a warning. The address is
  Alpha's (`Where`), no box is shown, and the create's toast is shown.
- **C6a** "…a file read the user left opens no form". On X, click a stage
  file's edit; hold its `GET`; click Y; release. Y's page shows, and no file
  editor is present.
- **C6b** the same for "new round", holding `POST …/files`.
- **D7 new-item** "…a new-item form cancelled while its create runs does not
  move". Create, hold, Cancel (confirm true), release. The address is
  unchanged (`/work`), and no box is shown.

**Code** in `app.tsx`:

1. `onVisit(bound, onCurrent, onLate?)` runs `onCurrent` while
   `current.current.visit === bound`, else `onLate`. Each callback prop is an
   arrow written in the JSX, holding that render's `visit` (a state value),
   that calls `onVisit` only when the form calls it. (Corrected in
   implement: the first plan had a `bindVisit` factory called while
   rendering, which `pnpm lint`'s `react-hooks/refs` refuses, since the
   functions it returns read the ref.)
2. `onSaved` at the four sites: `(message, response) => workSavedIn(visit,
   scopeKey, message, response)`, which runs `workSaved` or, late,
   `lateWorkAnswer(scopeKey, saveMessage(...))`: the toast,
   `setAllWork(null)`, and `reloadBoard()` only when `current.current.scope`
   is the scope it started under.
3. `onDirty` at `:1697` (the new-item form), `:1717`, `:1731`, `:1768` and
   `:1788`: `(value) => onVisit(visit, () => setter(value))`, so a late call
   is ignored.
4. `onCreated` (`:1685`): through `onVisit`, and with D7's form check: the
   live branch also requires `current.current.workMode` to be this render's
   `workMode` object (`{ mode: "new" }`, made once by `openNewItem`), or it
   does the late branch: the toast and the item lists.
5. `onAdopted` (`:1701`): through `onVisit`; late, the toast and the item
   lists.
6. `openFile` (`:1226`) and `newFile` (`:1253`): take `visit` at the start;
   after the `await`, if `!isCurrent({ visit })`, return without calling
   `enterWorkMode` or `setFileStage`. The failure toasts in their `catch` and
   `!result.ok` branches stay as they are.

**Done when** C4, C5, C6a, C6b and the new-item cancel test pass after
failing for the named reason, and the suite passes, TCW-125's test among
them.

## Step 5 — A record create opens its page; "+ Create" (criteria 8, 9, 12-15, 17; D4, D6)

**Tests first**, each failing against step 4's code:

- **C8** "'+ Create' is disabled while a create saves". Start a capability
  create; hold the `POST`; the "+ Create Capabilities" button is disabled;
  release; it is enabled.
- **C9** "a create form cancelled while its create runs opens no page".
  Taxonomy create; hold; Cancel (confirm true); release with a warning. The
  address is `/taxonomy`, no box is shown, and the toast is shown.
- **C12** "a new taxonomy entry's page shows its create's warnings". The
  `/api/taxonomy$` route answers `{ terms: [] }` until the create's `POST`
  has been answered, and then `{ terms: [created] }` (a call counter in the
  route's handler, or two `serve` rules ordered by the helper). Create with
  `warnings: ["a parent cannot hold the folder"]`. `Where` shows
  `/taxonomy/<slug>`, the heading is the entry's name, and the box holds the
  warning.
- **C13** the same for a capability; then click another capability, and the
  box is gone.
- **C14** a create with no warnings: the page opens, and no box is shown.
- **C15** "a failed list read after a create does not look like a failed
  create". The create answers 201 with a warning, and the following
  `/api/taxonomy` list read answers 500. The page is the new entry's, the
  box is shown, a toast reads "Saved, but the lists could not be read again:
  …", no editor is open, and exactly one `POST /api/taxonomy` was sent.
- **C17** "'+ Create' asks before discarding an edit". Edit an entry, change
  the name, click "+ Create Taxonomy" with confirm returning false. The edit
  form is still open with the change, and confirm was asked once.

**Code** in `app.tsx`:

1. **D4.** In `save`'s live create branch (`:1104`), take
   `record = editor.axis === "taxonomy" ? result.data?.term :
   result.data?.capability`. If it has a `full-id`, call
   `navigateTo(editor.axis, itemKey(editor.axis, record, projectId), true)`
   and then `showSaveResult(...)`. Otherwise keep today's `showSaveResult`
   and `setEditor(null)`. Comment, as TCW-219 D3's is: the box is set after
   the move, which clears it.
2. **The list read outside the error handling.** Move `if (project) await
   loadRecords(project)` out of the `try` (`:1157`) to after the `finally`.
   It is reached only after a successful save, live or late (step 3's
   scope test still applies to the late path), and wrapped in its own
   `try`/`catch` that calls `showToast("Saved, but the lists could not be
   read again: " + errorText(error))`.
3. **D6.** `enterCreate` (`:966`) starts with `if (!confirmLeave())
   return`. The "+ Create" button (`:1525`) gets `disabled={saving &&
   editor?.mode === "create"}`.

**Done when** C8, C9, C12 to C15 and C17 pass after failing for the named
reason. The suite passes, including "AC 19: a new term's labels go in the
create request" (`:2186`), whose fake create answer must still carry a
`full-id`. It does, from `term()`.

## Step 6 — The end-to-end test (criterion 19)

(Corrected in implement: this step runs after step 7, since the test
serves the built app. It also needs the worktree's own `tcw` first on the
`PATH`, from a virtual environment with `pip install -e '.[dev]'`, or it
serves the primary checkout's build. Run as
`PATH="$PWD/.venv/bin:$PATH" pnpm test:e2e`. And it failed in setup before
reaching this change: `web/e2e/parity.spec.ts` and
`web/e2e/missing-parent.spec.ts` still called `tcw init`, which 4.0 renamed
`tcw project new`. Both now call `tcw project new`. The wait after each
create waits for the new page's heading and the new tree row, and the
click that opened the record is removed.)

**Changes** `web/e2e/parity.spec.ts`.

At `:168`, `:178`, `:202` and `:220`, replace each
`page.getByText("<name>", { exact: true })` with the element meant:

- the wait after a create (`:168`, `:202`) becomes
  `page.getByRole("heading", { name: "<name>" })`, since the new page now
  opens;
- the click that opened the record (`:178`, `:220`) is no longer needed,
  because the record is already open. Remove it, and keep the
  `.modified-at` checks that follow, which then read the open page;
- the width and gap checks are unchanged.

**Done when** `pnpm test:e2e` passes. It needs Playwright's Chromium; if
it is not installed, run `pnpm exec playwright install chromium` first.
Before the edit, run it once on this branch and confirm it fails at one of
those lines, so the edit is known to be needed.

## Step 7 — Rebuild the served app (criterion 20)

Run `pnpm build`. That writes `tcw/serve/dist`. Then run `pnpm check:build`,
which exits 0 when `dist` matches the source. Commit `dist` with the change.

## Step 8 — Documentation Sync

Invoke the `documentation-sync` skill over the whole branch. Entries
expected to fire, and what each gets:

- **`docs/changelogs/upcoming/TCW-245-show-a-save-s-warnings-only-on-the-saved-record-s-page-in-the-two-cases-the-web-app-still-gets-wrong.md`**
  [Any-Code-Change]. Under `## Fixed`: a late save, create, adoption or file
  open no longer changes the page the user moved to (D2, D3); creating a
  taxonomy entry or capability opens its page (D4); a list read failing
  after a create no longer reports the create as failed; `saving` belongs
  to its editor (D5); "+ Create" asks before discarding, and is disabled
  while a create saves (D6). Under `## Internal`: the visit number,
  `bindVisit`, and editor identities.
- **`docs/release-notes/upcoming/<same folder name>.md`** [Public-API, as
  user-visible behavior]. Plain language: after creating a taxonomy entry or
  capability, its page opens; warnings no longer appear on a page you moved
  to while a save was running; "+ Create" asks before discarding an edit.
- **`docs/guide/web-viewer.md`** [Guide-Topic-Change]. In the paragraph at
  `:211-217` on the warnings box, add: a save that finishes after you have
  moved on shows only its short message, not the box; a new taxonomy entry
  or capability opens on its own page, with the box when its create warns.
  Look for any other sentence in the guide that says what follows a create,
  and bring it into line.

Expected not to fire, each to be confirmed by the skill: README.md (no
install or purpose change); CONTRIBUTING.md (no workflow change);
`docs/development/documentation.md` (no new Markdown location); jira.md (no
Jira behavior); examples (none describe the web app's create flow, which
the skill checks with `grep -rn "Create" examples/*/README.md`); skills
(agents do not drive the web app); configure references (no key);
use-cases.md (no setup behaves differently).

## Verification — what the tests cannot check

1. **A real browser, a real slow save.** jsdom does not apply CSS, so the
   faded, click-proof editor of D5 is not visible to the tests. Start
   `tcw serve` on a scratch project made with `tcw project new`. In the
   Claude Chrome profile, slow every request by wrapping `window.fetch` with
   a 3-second delay from the page's console (with `javascript_tool`). Then
   run QA plan scenarios 1, 2, 6, 9, 10 and 12, and record what each showed
   in the implement round.
2. **The tree after a create.** The spec's Risk: the new row's parent opens
   only if it had no children before. Create a capability under a parent
   that already has a child, with that parent collapsed. Record whether its
   row opens, as information for the review; it is not a criterion.
3. **The Jira-key swap Risk.** Open a work item by its Jira key in a
   Jira-mode project (TCW's own) and confirm in the browser that the item's
   edit controls appear only after the address has become the folder. If they
   appear earlier, report it in the implement round as a defect against
   D1's Risk.

## Coverage

| Criterion | Step | Test                         |
| --------- | ---- | ---------------------------- |
| 1         | 3    | C1                           |
| 2         | 3    | C2                           |
| 3         | 3    | C3                           |
| 4         | 4    | C4                           |
| 5         | 4    | C5                           |
| 6         | 4    | C6a, C6b                     |
| 7         | 3    | C7                           |
| 8         | 5    | C8                           |
| 9         | 5    | C9                           |
| 10        | 3    | C10                          |
| 11        | 3-5  | existing TCW-219 AC 3        |
| 12        | 5    | C12                          |
| 13        | 5    | C13                          |
| 14        | 5    | C14                          |
| 15        | 5    | C15                          |
| 16        | 3    | C16                          |
| 17        | 5    | C17                          |
| 18        | 3-5  | existing tests, unchanged    |
| 19        | 6    | `pnpm test:e2e`              |
| 20        | 7    | `pnpm check:build`, the rest |

D7's new-item rule has no numbered criterion. Step 4's new-item cancel test
covers it.
