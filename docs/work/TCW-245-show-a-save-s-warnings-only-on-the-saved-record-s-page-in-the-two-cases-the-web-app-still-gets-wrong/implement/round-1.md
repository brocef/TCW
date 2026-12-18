# Implement round 1

On `fix/TCW-245`, in the worktree `.claude/worktrees/TCW-245`, branched from
main at 960f2e7e. TCW's own Python code is not changed, so the lifecycle is
driven with the `tcw` CLI.

## What was done

1. **Steps 1–3, the record save** (3552df633).
   - Each opening of the record editor has an `id` (`TEditorSession`, D7).
     `saving` is now `savingEditor === editor.id` (D5).
   - `App` keeps a visit number, raised whenever the page shown (axis,
     selection, scope) changes (D1). It is adopted while rendering, and a
     layout effect copies it into a ref.
   - `save` checks once, when its answer arrives, that the visit and its
     editor are both still current (D2). A late answer shows only its toast,
     and reads the lists again only under the scope it started in.
   - `saveMessage` builds the "with N validation issues" toast for both the
     current and the late path.
   - Tests C1, C2, C3, C7, C10 and C16 were each red first, at the line that
     names the defect. One example: C1 found the amber box on Beta's page.
2. **Step 4, the work forms** (6beff145e).
   - `onSaved`, `onDirty`, `onCreated` and `onAdopted` are arrows written in
     the JSX that hold that render's `visit`, and go through `onVisit`.
   - A late `onSaved`, `onCreated` or `onAdopted` does `lateWorkAnswer`: its
     toast, the item lists dropped, and the board read again only under the
     scope it started in.
   - `onCreated` also requires the new-item form that started it to still be
     open (D7).
   - `openFile` and `newFile` return without changing the page when their
     answer is late.
   - Tests C4, C5, C6a, C6b, C8 and the D7 new-item cancel test were each red
     first.
3. **Step 5, create opens the new record** (7e3772c12).
   - A taxonomy or capability create moves to the new record with
     `navigateTo(axis, itemKey(...), true)`, then calls `showSaveResult` (D4).
   - The list read is outside the save's error handling. A failed read shows
     "Saved, but the lists could not be read again: …" (C15).
   - `enterCreate` asks `confirmLeave` first (D6). "+ Create" is disabled
     while a create is saving.
   - C12, C13, C14, C15 and C17 were red first.
   - C9 passed on its first run, because C10's code already covered it.
     Mutation check: with `isCurrent(started, opened.id)` changed to
     `isCurrent(started)`, C9 went red (it moved to `/taxonomy/ledger`), and
     so did C10. The code was restored, and the restore checked with
     `git diff`.
4. **Step 7, the build** (7b2d457b4): `pnpm build`, with the rebuilt
   `tcw/serve/dist` committed. `pnpm check:build` exited 0.
5. **Step 6, the end-to-end test** (49fe3fe91).
   - The test first failed in setup, before reaching this change: both
     `web/e2e/parity.spec.ts` and `web/e2e/missing-parent.spec.ts` still
     called `tcw init`, which 4.0 renamed `tcw project new`. Both now call
     `tcw project new`.
   - It then failed where the spec predicted, at `parity.spec.ts:168`: a
     strict-mode violation, because "React Vocabulary" was both the new
     page's heading and its tree row.
   - After each create, the test now waits for the heading and for the tree
     row. The click that opened the record is removed, since the record is
     already open.
6. **Step 8, documentation** (c93fb484a).
   - `docs/release-notes/upcoming/<folder>.md` and
     `docs/changelogs/upcoming/<folder>.md`.
   - `docs/guide/web-viewer.md`: a new entry opens on its own page, and a
     save left behind still happens, ending in a short message, without
     changing the page you moved to.
   - The other entries do not fire. There is no CLI, configuration, skill,
     Jira or setup change. The examples' READMEs only say how to start
     `tcw serve`.

## Verification (plan's Verification section)

Run in a real browser (headless Chromium through Playwright, against
`tcw serve` from this worktree on a scratch project made with
`tcw project new`). Writes were slowed by 2.5 s with `page.route`, instead of
wrapping `window.fetch` from the console: the same delay, without needing the
Chrome profile.

1. **Slow saves:**
   - QA 1: Alpha's save finished after the move to Beta. Beta's page had no
     amber box, and the save was on disk.
   - QA 2: Beta's editor, opened while Alpha saved, did not have the `saving`
     class, and its button read "Save". Its draft survived Alpha's answer.
   - C10: after Cancel and Edit during a save, the new editor was not drawn
     as saving, and kept its text.
   - QA 6: a Partial capability with no Gaps opened on
     `/capabilities/newcap` with the amber box.
   - QA 8: the box was gone after moving to Gamma.
   - QA 9: "+ Create" over an unsaved edit asked "You have unsaved changes.
     Leave without saving?". Cancel kept the edit, and OK opened the create
     form.
   - QA 10: during an edit save, "+ Create" stayed enabled and asked first.
     The create form stayed open after the save finished, with no box; the
     toast "Saved with 1 validation issue" was shown.
   - QA 11: "+ Create" was disabled while a create saved.
   - QA 12: a create cancelled while running left the address at
     `/capabilities`, with no box.
2. **The tree after a create:** with the parent "Group" (which already has a
   child) collapsed, the create of `group/third` opened its page. Group stayed
   collapsed, so the new row was not visible until Group was opened. This is
   as the spec's Risk said. It is information for review, not a criterion.
3. **The Jira-key swap:** I opened `/work/TCW-129` on TCW's own project
   (Jira mode) three times, recording the address each time the page
   changed. Each time the address became the folder before the item's
   controls (its stage tabs and "Create") appeared. So the Risk does not
   happen.

## Test results (run just now)

- `pnpm test`: 19 files, 346 tests passed (328 before this change).
- `pnpm lint`: exit 0. `pnpm typecheck`: exit 0. `pnpm check:build`: exit 0.
- `PATH="$PWD/.venv/bin:$PATH" pnpm test:e2e`: 18 passed on most runs. Over
  13 full runs, 2 failed, both at `web/e2e/missing-parent.spec.ts:81`. That
  test fails the same way on main's own build (3 of 8 runs of that file), so
  it is older than this change. It is filed as TCW-246.
- `pytest` (as CI runs it, from this worktree's virtual environment):
  10049 passed, 199 skipped, exit 0 (21 minutes).

## What the plan or spec got wrong

- **Plan, where the work is done:** it named no worktree. It now names
  `.claude/worktrees/TCW-245`, which needs its own `pnpm install`.
- **Plan, step 4:** it had a `bindVisit` factory called while rendering.
  `pnpm lint`'s `react-hooks/refs` rule refuses that, because the functions
  it returns read a ref. It was replaced by arrows written in the JSX that
  hold the render's `visit` and call `onVisit` only when called, and the plan
  was corrected.
- **Plan, step 6:** it has to run after step 7, since the test serves the
  built app. It needs the worktree's own `tcw` first on the `PATH`, from a
  virtual environment with `.[dev]` installed. And the suite could not run at
  all until `tcw init` became `tcw project new`. The plan now says all three.
- **Spec, D3:** it said a late `onSaved` only reads the item lists again,
  which contradicts D2's rule that every late save shows its toast. The code
  shows the toast, and D3 now says so.
- **Spec, D5** was already corrected at the plan stage (recorded in the
  spec's Notes).

## Records changed

None. `capabilities.yaml` declares no change: `tcw.capabilities/web/editing`
already says what the fixed behavior is.

## Rejections answered

None; this is the first round.

## Left for later

- TCW-246: the intermittent failure at `web/e2e/missing-parent.spec.ts:81`,
  which predates this change.
