# Implement round 1

## What was done

1. **D1:** the route's first axis and selection are read lazily in `useState`,
   and the `initialRoute` ref is gone.
2. **D2:** the project, board and list loaders are split into readers and
   appliers. The two effects compose them with a stale flag, so an answer the
   scope has moved past is dropped. `load` and `reloadBoard` stay for event
   handlers.
3. **D3:** browser Back and Forward with unsaved work are held before they
   happen by react-router's `useBlocker` (history moves only), and a new path
   is adopted during render. The app tests now render on `createMemoryRouter`
   with `RouterProvider`, because `useBlocker` needs a data router.
4. **D4:** each detail pane keeps its answer with the key of the page it was
   read for (`TAnswer`, `pageKey`), and works out what to show while
   rendering.
5. **D5:** a tree's unseen parent rows are opened during render.
6. **D6–D10:** these changes are in the leaf components.
   - Resets that belonged to a Retry move into its click handler.
   - `DeclarationSection` and `FileView` are keyed, so new input starts fresh.
   - The dead effect in `WorkDocumentTabs` is deleted.
   - `ReferenceInput` shows remote suggestions only while searching.
7. **Tests:** the new tests 5.1–5.7 are added.
8. **Docs:** the changelog and release-note entries are added, plus one
   sentence in `docs/guide/web-viewer.md` about Back and Forward with unsaved
   work.
9. **Plugin:** the version moves to 7.1.1, and `eslint.config.mjs` is
   unchanged.
   - No disable comment names `set-state-in-effect`, `refs` or
     `set-state-in-render`.
   - The bundle is rebuilt.

The multi-review followed:

- **Reviewers.** My adversarial code reviewer and Codex (read-only sandbox)
  reviewed it. `bllm` answered "temporarily disabled for maintenance" on all
  five slices, so it gave no review.
- **Round 1.** Both reviewers found the same defect: a listed entry whose read
  failed could show "Loading..." for good once a board answer cleared the
  error line. It is fixed in 6b246b13, with test 5.6. That commit also folded
  in:
  - `.then().catch()` again, so a throw while storing an answer is reported;
  - `errorText` reused within `app.tsx`;
  - spec wording.
- **Round 2.** It found that such an entry, read again after a list reload,
  showed "Select an entry." instead of "Loading...". It is fixed in b89676f0:
  the empty answer records the list data it answered for, with test 5.7. That
  commit also uses one catch form in all three effects.
- **Round 3.** Codex said DONE. My reviewer's only remaining point was the
  spec's description of the one difference left; that is corrected in
  70a83df3. The user accepted the review as agreement.

## Test results (run just now, at 70a83df3)

- `pnpm lint`: clean.
- `pnpm exec tsc --noEmit`: exit 0.
- `pnpm test`: 18 files, 312 tests passed.
- `pnpm check:build`: the committed bundle matches a fresh build.
- `pytest` (bare, as CI runs it, at b89676f0, with no Python changed since):
  8750 passed, 115 skipped.
- The new tests were each checked against the code before the change:
  - 5.1, 5.3 and 5.5 fail on main.
  - 5.2, 5.4, 5.6 and 5.7 pass on main.
  - 5.6 and 5.7 fail on the round of this change before their fix.
  - Mutations A and B turn 5.2a and 5.2b red.

## What the plan or spec got wrong

- Criterion 5.4 was listed as failing before the change; it passes before and
  after.
- A listed term whose read failed was first to store nothing in the slot, then
  to clear it. Both leave "Loading..." on screen. It now stores an empty
  answer, tied to the list data for the served project's entries.
- D6's key needed a `declaration:` prefix, because a sibling, `WorkDocumentTabs`,
  is keyed on the bare folder.
- The spec's visible differences undersold two things:
  - an answer from an earlier scope shown for a moment;
  - a remaining "Select an entry." case for another project's entry.

  Both are now described.
- The hand check in the real browser (the plan's Verification) was not run in
  this round. The Claude Chrome profile's extension is not connected. It is
  carried into qa.

## Records changed

None. `capabilities.yaml` declares no new, changed or removed capabilities,
and no taxonomy entry changed.

## Rejections answered

None. This is the first round.

## Note on the move

`tcw work advance` moved the item to review before this file was on disk.
The write failed because the `implement/` folder did not exist yet, and the
advance did not check for a round. This round was written immediately after
the move, and describes the work as it stood at the move.
