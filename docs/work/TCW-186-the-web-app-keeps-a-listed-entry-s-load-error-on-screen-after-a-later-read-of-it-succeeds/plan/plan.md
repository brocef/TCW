# Plan — The web app keeps a listed entry's load error on screen after a later read of it succeeds

Implements [the spec](../spec/spec.md). Four steps: the tests that fail
first, the fix with its rebuilt bundle, then the documentation entries, then
the checks CI runs. Step 1's tests are meant to fail until Step 2 and are
committed with it.

No dependency on another item, so no blocker is recorded. TCW-185, which
reworked this code, is on `main`.

## Step 1 — Tests written first (AC 1-4)

**Changes** `web/client/src/ui/app.test.tsx`: three tests, added after
"a listed term read again after it failed shows loading, not unselected"
(around line 1405), in the group of record-failure tests.

All three use `serve` and `renderApp` and wrap `globalThis.fetch` as the
neighboring tests do (for example lines 1332-1370). The board's read is
`GET /api/work` with no query string for the served project (it is
`/api/work?...` only under a scope), so match it with `/^\/api\/work(\?|$)/`.
Each test **holds the term's read until the board's read has answered**: a
term read that starts before the board answers is made stale by the board's
answer (the board changes the list data, on which the record effect depends,
`app.tsx:684`) and its result is dropped, so without the hold the failure is
never shown. Do it with a promise the wrapper resolves after delegating the
board's request, as the test at lines 1332-1370 does with `held`:
a term read that arrives before the board has answered awaits that promise
and then answers normally (it is stale anyway); the reads counted below are
those made after the board answered.

1. `test("a listed term read again after it failed shows its page, not the error", …)`
   (AC 1 and 2). The taxonomy list (`"/api/taxonomy$"`) holds
   `term("thing", { name: "Thing", kind: "Vocabulary" })` and
   `term("other", { name: "Other", kind: "Vocabulary" })`; reads of
   `/api/taxonomy/thing` and `/api/taxonomy/other` answer
   `{ term: <record>, coreRevision: "r1" }`, except that the first read of
   `thing` made after the board answered returns
   `{ ok: false, status: 500, statusText: "500", json: async () => ({ error: "broke" }) }`.
   - `renderApp("/taxonomy/thing")`; `await screen.findByText(/Failed to load: .*broke/)`.
   - Click `screen.getByRole("treeitem", { name: /Other/ })`; wait until
     Other has been read once (a counter in the wrapper); `await act(async () => {})`
     so its answer is applied; assert `/Failed to load: .*broke/` is still
     shown (AC 2).
   - Click `screen.getByRole("treeitem", { name: /Thing/ })`; wait until
     Thing has been read a second time; `await waitFor(...)` until no text
     matches `/Failed to load/`; then
     `await screen.findByRole("button", { name: "Edit" })` (Thing's page is
     shown) (AC 1).
2. `test("a listed term's successful read leaves the board's error", …)`
   (AC 3). Extra route `[/^GET \/api\/work(\?|$)/, 500, { error: "board broke" }]`
   and the list holding `thing`, whose read answers. Hold the term's read
   until the board has answered (failed). Assert
   `/Failed to load: board broke/` is shown; wait until the term has been
   read; `await act(async () => {})`; assert the same line is still shown.
3. `test("a listed term's failed read leaves the board's error", …)`
   (AC 4). As test 2, but the term's read answers 500 with
   `{ error: "term broke" }`. After the term has been read and its answer
   applied: `/Failed to load: board broke/` is shown and
   `screen.queryByText(/term broke/)` is `null`.

**Done when** `pnpm vitest run web/client/src/ui/app.test.tsx` shows tests 1
and 3 failing and test 2 passing on the current code: test 1 at the wait for
the "Failed to load" line to go, test 3 at the assertion that the board's
message is shown. (Test 2 guards behavior that is already right and must stay
right.) This was confirmed with prototypes of these tests in a scratch copy at
spec; record the real failure messages in the implement round. If test 1 or 3
passes before Step 2, it is not observing the defect: stop and rework it.

## Step 2 — Remember which read set the error line (spec D1-D5; AC 1-6)

**Changes** `web/client/src/ui/app.tsx`.

1. Beside `TAnswer` (`app.tsx:146`), add the type and a small helper:

   ```ts
   /** The page's error line: its message, and the page key of the entry
    * whose failed read set it, or null when a list, board or project read
    * set it (TCW-186). */
   type TLoadError = { message: string; page: string | null } | null

   /** An error line set by a list, board or project read. */
   function listError(message: string): TLoadError {
       return { message, page: null }
   }
   ```

2. Replace `const [loadError, setLoadError] = useState("")` (`app.tsx:286`)
   with
   `const [loadProblem, setLoadProblem] = useState<TLoadError>(null)` and
   `const loadError = loadProblem?.message ?? ""`, so the drawing at
   `app.tsx:1597-1611` is unchanged.
3. The list writes (D2): each `setLoadError("")` at lines 432, 444, 460, 477
   becomes `setLoadProblem(null)`; each `setLoadError(errorText(error))` at
   lines 434, 446, 464, 480 becomes
   `setLoadProblem(listError(errorText(error)))`.
4. The record effect's success (D3, D5), `app.tsx:651-654`, becomes:

   ```ts
   .then((found) => {
       if (stale) return
       setRecordAnswer({ page, detail: found, message: "" })
       // A failure of this page's earlier read set the error line; this
       // answer replaces it. One set by another read stays (TCW-186).
       setLoadProblem((old) => (old?.page === page ? null : old))
   })
   ```

5. The record effect's listed failure (D4), `setLoadError(String(error))` at
   `app.tsx:671`, becomes:

   ```ts
   // A list's error stays: only a list read clears or replaces it.
   setLoadProblem((old) =>
       old !== null && old.page === null
           ? old
           : { message: String(error), page }
   )
   ```

   and the comment above it (`app.tsx:657-663`) gains one sentence: "That
   line is cleared by this entry's next successful read, or by a list read."
6. `grep -n "setLoadError" web/client/src/ui/app.tsx` finds nothing.

`setLoadProblem` is a state setter, which the hooks lint rule knows is
stable, so no dependency list changes; `listError` is a module function.

**Done when** the three Step 1 tests pass; `pnpm test` passes in full (AC 5;
no existing test edited); `pnpm lint` and `pnpm typecheck` exit 0 (AC 6).

## Step 3 — Rebuild the bundle (AC 7)

**Changes** `tcw/serve/dist/` (generated).

Run `pnpm build`, then `pnpm check:build`, and commit the regenerated files
with Steps 1 and 2.

**Done when** `pnpm check:build` exits 0 with the bundle committed, and
`git status` shows nothing left over under `tcw/serve/dist`.

## Step 4 — Documentation Sync

Evaluate every entry from `tcw work docs`; invoke the `documentation-sync`
skill to do it. Expected outcome per entry:

- `docs/changelogs/upcoming/<folder>.md` — **fires** (Any-Code-Change).
  Create
  `docs/changelogs/upcoming/TCW-186-the-web-app-keeps-a-listed-entry-s-load-error-on-screen-after-a-later-read-of-it-succeeds.md`
  with a `## Fixed` entry: the web client's page error line records which read
  set it; a listed term's or capability's successful read clears an error its
  own earlier failure set; an entry's read never clears or replaces an error a
  list, board or project read set.
- `docs/release-notes/upcoming/<folder>.md` — **fires** (Public-API: what the
  web app shows). Create the file of the same name with a `## Fixes` entry in
  plain words: in the web viewer, a term or capability that failed to load
  and then loads on a later try now shows its page, instead of the "Failed to
  load" message staying on screen until Retry.
- `docs/guide/<topic>.md` — does not fire: `docs/guide/web-viewer.md`
  describes neither the error line nor when it clears (its one Retry, at line
  218, is the Jira fallback banner).
- `README.md`, `examples/<setup>/README.md`, `skills/<component>/SKILL.md`,
  `skills/configure/references/<document>.md`, `docs/guide/jira.md`,
  `CONTRIBUTING.md`, `docs/development/documentation.md`,
  `docs/development/use-cases.md` — do not fire: no command, key, skill,
  workflow, documentation layout or setup changes.

**Done when** both entry files exist and `pytest tests/test_documentation_layout.py`
passes.

## Verification

- **As CI runs it:** bare `pytest` from the repository root (AC 8), and
  `pnpm check:build` (AC 7). `pnpm lint`, `pnpm typecheck` and `pnpm test`
  (AC 5, 6), which CI does not run, are run by hand.
- **In a browser, which the tests do not cover:** the tests use jsdom, not a
  browser. In the dedicated Claude Chrome profile, run `tcw serve` in a copy
  of `examples/unary/bookshelf`, open a term's page, make its read fail once
  (for example, make its `tcw-taxonomy.yaml` unreadable with
  `chmod 000`, click another term, restore the permissions with `chmod 644`,
  and click the first term again) and confirm its page shows with no
  "Failed to load" line. If the server answers an unreadable file with
  something other than a failed read, say so in the implement round rather
  than counting this check as done; the vitest test of AC 1 is then the
  evidence.
- **Not tested separately:** another project's listed entry under a scope
  (spec, Use cases): it shares the code path with the served project's
  entry, so the served project's tests cover the rule.
