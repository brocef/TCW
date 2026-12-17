---
verdict: rejected
judges: 1
---

# Review round 1

Reviewed by a separate read-only agent (`tcw:reviewer`), which did not write
the code. It worked from the worktree at `546b0fb1c`, which was clean and
unchanged before and after. Its reproduction test ran in a scratch copy.
The author then checked the rejecting finding against the code; it holds.

## Checks run by the reviewer

- `pnpm test`: 19 files, 346 tests passed. `pnpm lint`, `pnpm typecheck` and
  `pnpm check:build` all exit 0; the rebuilt bundle has the committed name.
- `PATH="$PWD/.venv/bin:$PATH" pnpm test:e2e`: 18 passed.
- `pytest tests/serve -q`: 486 passed. The whole suite, as CI runs it (bare
  `pytest`), was run by the author at `c93fb484a`, and only `round-1.md` has
  changed since: `10049 passed, 199 skipped in 1261.12s`, exit 0.
- `documentation-sync`: the entries that fire are the changelog
  (Any-Code-Change), the release notes (Public-API) and
  `docs/guide/web-viewer.md` (Guide-Topic-Change). Each has a file on the
  branch. No other entry fires.

## Acceptance criteria

All in `web/client/src/ui/app.test.tsx` unless noted.

1. Met. "TCW-245 C1": the question was asked, the toast is shown, and there
   is no warning box.
2. Met. "C2": B's Save is enabled, B's draft is kept, and leaving B asks.
3. Met. "C3": a late 409 keeps B's draft, and shows neither "Stale write
   detected" nor the error.
4. Met. "C4".
5. Met. "C5": the address stays, there is no box, and the toast is shown.
6. Met. "C6a" and "C6b": no file form opens.
7. Met. "C7". It does not itself assert the question; C17 does.
8. Met. "C8".
9. Met. "C9", which has a recorded mutation check.
10. Met. "C10": `saving` comes from `editor.id`, and `finally` clears only its
    own editor's state.
11. Met. "TCW-219 AC 3" still passes, unchanged.
12. Met. "C12".
13. Met. "C13".
14. Met. "C14".
15. Met. "C15": one POST, then the toast, the new page and the box. The list
    read is outside the save's error handling.
16. Met, partly by the test and partly by the code. The test checks that no
    list read for the old scope is sent. The code
    (`saved = current.current.scope === startScope`) keeps the old scope's
    loader from running.
17. Met. "C17".
18. Met. The TCW-125 and TCW-219 tests are unchanged and pass.
19. Met. `parity.spec.ts` waits for the heading and the tree row.
20. Met. See the checks above.

`capabilities.yaml` (no change declared) is right:
`tcw.capabilities/web/editing` says nothing about which page shows a save's
warnings, or where the app goes after a create.

## Why rejected

**A form's late answer still changes a form reopened on the same page.**
The spec's Goal says a save answering after its form was closed changes
nothing on the page now shown, "no unsaved work marked as saved".

The reviewer reproduced this with the new-item form:

1. Start a create, and Cancel it while it runs.
2. Open "+ New item" again and type a title. The visit does not change.
3. The old create answers. `NewItemForm.save` calls `onDirty(false)` before
   `onCreated` (`work-forms.tsx:506`).
4. The prop at `app.tsx:1859` checks only the visit, and `setDirty(false)`
   empties every unsaved flag. Leaving then asks nothing, so the second draft
   can be thrown away.

The reproduction test failed with "expected "bound " to be called 1 times,
but got 0 times".

Checked against the code, the same shape reaches every work form that
replaces the item page. For example: a slow file save, then Cancel, then
open another file. The old answer's `onDirty(false)` clears the new form's
flag, and `workSaved` closes the new form with `setWorkMode(null)`.

Two findings the reviewer listed as older than this change have the same
cause, so they are folded in here:

- `openFile` and `newFile` check only the visit. A read that answers after
  another form was opened on the same item replaces it without asking.
- A late `onAdopted` after the Tickets view was closed still moves the user.

**What implement must do:**

- Bind each work form's callbacks (`onSaved`, `onDirty`, `onCreated`,
  `onAdopted`) to both the render's visit and the form open on that render
  (`workMode`). A call made after either has changed takes the late path, and
  a late `onDirty` is ignored.
- Make `openFile` and `newFile` also require the form that was open when they
  started.
- Add the reviewer's reproduction test. Add one test for a page-replacing
  work form (file or properties) reopened while its save runs.
- Widen D7 in the spec to every form that replaces the page.

**Documentation, also to fix:**

- `docs/guide/web-viewer.md` (around line 186) and the release note say a save
  you left "still happens, and when it finishes a short message says so".
  Only a successful save shows a message; a late failure is silent (the
  spec's Risks). Say "when it succeeds".
- `web-viewer.md:171` is one 125-character line in a paragraph wrapped at
  about 76. Rewrap it.

## Left for a separate change

- TCW-246: the intermittent failure at `web/e2e/missing-parent.spec.ts:81`,
  which predates this change.
