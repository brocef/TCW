# Plan — The web app's link picker moves its caret one frame late

Follows `spec/spec.md`. The web client is TypeScript and React under
`web/client/src`, tested with vitest and Testing Library in a simulated
browser (jsdom) (`pnpm test`, config in `vitest.config.ts`). `tcw serve`
serves the committed build in `tcw/serve/dist`, which `pnpm build` writes and
`pnpm check:build` compares against a fresh build. CI runs only
`pnpm check:build` for the web client (`.github/workflows/test.yml`,
`web-build` job), so the vitest, lint and type checks below are run locally.

## Steps

### 1. The failing tests

File: `web/client/src/ui/shared-components.test.tsx`, after `a link typed in
full ends the line on the first Enter`.

- `choosing a link puts the caret after it in the same update, by key`:
  1. Stub `window.requestAnimationFrame` with `vi.fn()` that never runs its
     callback, restored in a `finally` (so a caret placed one frame late is
     never placed at all, and the test cannot pass by accident).
  2. Render `LinkEditor` (`shared-components.test.tsx:359-380`) inside
     `ThemeProvider`, with the `fetch` stub the neighbouring tests use.
  3. `fireEvent.change` the text box to `See tcw://x and more` with
     `selectionStart: 11, selectionEnd: 11`; the list opens.
  4. `fireEvent.keyDown(area, { key: "Enter" })`.
  5. Expect, with no `waitFor`: `area.value` is `See
     tcw://p.work/2026-10-01-x and more`; `area.selectionStart` and
     `area.selectionEnd` are 29; `document.activeElement` is `area`.
- `choosing a link puts the caret after it in the same update, by pointer`:
  the same, choosing with `fireEvent.pointerDown` on the option named
  `The X item` instead of Enter.

Done when: both tests fail on the caret assertion (38, not 29) with every
other test passing. The by-key case was confirmed before the spec was written.

### 2. Place the caret in a layout effect

File: `web/client/src/ui/shared-components.tsx`.

- Import `useLayoutEffect` from React beside the hooks already imported.
- In `MarkdownEditor`, add `const pendingCaret = useRef<{ text: string;
  caret: number } | null>(null)` next to `area`.
- In `insert` (`shared-components.tsx:524-535`): replace the
  `window.requestAnimationFrame(...)` block with `pendingCaret.current = {
  text: next, caret }`. Keep `onChange(next)` and `setTyping(null)`.
- Add a layout effect with no dependency list (it runs after every render):
  if `pendingCaret.current` is set and `area.current?.value ===
  pendingCaret.current.text`, focus `area.current`, call
  `setSelectionRange(caret, caret)`, and set `pendingCaret.current = null`.
  A short comment says why it is a layout effect: the caret must move after
  React writes the new text and before the browser draws it.
- In the text box's `onChange` handler, set `pendingCaret.current = null`
  first, so a caret wanted for text the person has since changed is dropped.

Done when: both step 1 tests pass; the existing editor tests still pass;
`grep -n "requestAnimationFrame" web/client/src/ui/shared-components.tsx`
prints nothing; `pnpm test`, `pnpm lint` (eslint-plugin-react-hooks 7, whose
rules TCW-185 adopted, must report nothing for the new effect and ref) and
`pnpm typecheck` pass.

### 3. Rebuild the committed web client

Run `pnpm build`, then `pnpm check:build`.

Done when: `pnpm check:build` exits 0 with the rebuilt `tcw/serve/dist`
staged with the change. If TCW-122, TCW-124, TCW-125 or TCW-186 has landed
on `main` first, rebase onto it before building, since each build renames the
bundle file.

### 4. Documentation Sync

Evaluated with the `documentation-sync` skill. Entries whose trigger fires:

- `docs/changelogs/upcoming/TCW-123-the-web-app-s-link-picker-moves-its-caret-one-frame-late.md`
  (Any-Code-Change): under `## Fixed`, "`MarkdownEditor` places the caret
  after an inserted `tcw://` link in a layout effect, in the same update as
  the text, instead of one animation frame later
  (`web/client/src/ui/shared-components.tsx`)."
- `docs/release-notes/upcoming/TCW-123-the-web-app-s-link-picker-moves-its-caret-one-frame-late.md`
  (Public-API, a fix a user sees): under `## Fixes`, one plain sentence:
  choosing a link from the editor's list no longer makes the text cursor jump
  to the end of the text for a moment.

Not firing: `README.md`, `CONTRIBUTING.md`, `docs/development/documentation.md`,
`docs/guide/jira.md`, `docs/guide/<topic>.md` (`docs/guide/web-viewer.md:259-261`
describes what typing `tcw://` offers and inserts, which does not change),
`examples/<setup>/README.md`, `skills/<component>/SKILL.md`,
`skills/configure/references/*`, `docs/development/use-cases.md`.

Done when: both files exist and `tcw validate` passes.

## Verification

Anything the tests cannot check:

- jsdom does not draw, so whether the jump is gone is seen only in a real
  browser: run `tcw serve` in this repository and follow the QA plan's
  scenarios 1 and 2, inserting into the middle of a long document. The caret
  appears straight after the link with no flash at the end of the text.
