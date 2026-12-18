# Implement round 3

Answers `review/round-2.md` (rejected, judging round 2). On `fix/TCW-245`,
code at `99adf6131`.

## What was done

1. **Tests first.** Three new tests in `web/client/src/ui/app.test.tsx`.
   Each was red before the fix, at the line that names the defect:
   - **R5**, from the reviewer's reproduction: "+ New item" is clicked while
     the new-item create runs. Red at `expect(confirm).not.toHaveBeenCalled()`:
     the click asked, and opened the form again. The test then expects the
     address to move to the new item, and exactly one `POST /api/work`.
   - **R6**: "Tickets" is clicked again while an adoption runs. Red: the
     address never moved to `/work/X-1-please`.
   - **R7**, from the reviewer's reproduction: a comment answers after the
     properties form was opened and cancelled on its page. Red with
     "expected 1 to be 2": the item was not read again.
   - A helper, `cancelAfter`, opens a form and then cancels it, agreeing to
     leave.
2. **B1 fix** (`web/client/src/ui/app.tsx`): a click on "+ New item" or
   "Tickets" while that same form is already open does nothing (`openNewItem`,
   and a new `openTickets`). So the running create or adoption keeps its
   visit, and moves the user when it answers, as main does.
   - This is the second of the two remedies review round 2 offered. A fresh
     form (a key per opening) would discard the draft the create is saving,
     and its answer would still not move the user.
   - It also ends the older problem the review left for a separate change: a
     second click no longer asks, and so no longer "discards" a draft it
     then keeps.
3. **B2 fix:** `lateWorkAnswer` takes the page the save started on. It calls
   `retryDetail` when that page is still the one shown and no form is open
   over it. `current` now also holds `page` and `formOpen`. All four
   `workSavedIn` callers pass `pageNow`. `onCreated` and `onAdopted` start on
   the list page and do not pass it.
4. **Mutation checks:**
   - With the new-item guard removed, only R5 failed.
   - With the Tickets guard removed, only R6 failed.
   - With the late `retryDetail` replaced by `void 0`, only R7 failed, with
     "expected 1 to be 2".
   - My first try at the third check deleted the line instead, which left
     `if (…)` with no body. The test file then failed to load, and no test
     reported a red ✗. It was redone with the no-op shown above.
   - Each time, the code was restored from a copy and confirmed with `cmp`.
5. **Spec.** D2 records the one `retryDetail` a late work save does, and D7
   records the header-button rule. Both say they were added at review
   round 2.
6. **Changelog.** Two entries were added, one for each fix. The sentence the
   review faulted ("moves only while the form that started it is still
   open") is now true, since a second click no longer replaces that form.
7. **Build.** `pnpm build`, with the rebuilt `tcw/serve/dist` committed.

## Test results (run just now, at `99adf6131`)

- `pnpm test`: 19 files, 353 tests passed (350 in round 2, plus R5–R7).
- `pnpm lint`, `pnpm typecheck` and `pnpm check:build`: each exit 0.
- `PATH="$PWD/.venv/bin:$PATH" pnpm test:e2e`: two runs. Run 2 passed all
  18. In run 1, the only failure was `web/e2e/missing-parent.spec.ts:81`,
  which is TCW-246.
- `pytest`, as CI runs it: `10050 passed, 199 skipped in 1157.89s (0:19:17)`, exit 0, at `99adf6131`.

## What the plan or spec got wrong

- **Spec, D7 (as widened in round 2):** it said each opening is a new form.
  A header button that reopens its own form breaks that: the component is
  kept, so its draft and its running save are kept while the visit changes.
  The spec now forbids reopening the form that is already open.
- **Spec, D2:** "no `retryDetail`" was too broad. A save whose own page is
  still shown, with nothing over it, has to read the item again, or what it
  saved does not show.

## Records changed

None. `capabilities.yaml` still declares no change. Review round 2 found
`tcw.capabilities/web/editing` still true.

## Rejections answered

- `review/round-2.md`: B1 (with R5 and R6), B2 (with R7) and the changelog
  sentence. Its item left for a separate change, a second "+ New item" click
  keeping the draft, is answered by B1's fix.

## Left for later

- TCW-246.
