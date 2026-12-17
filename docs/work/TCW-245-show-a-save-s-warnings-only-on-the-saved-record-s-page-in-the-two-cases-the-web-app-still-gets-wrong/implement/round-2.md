# Implement round 2

Answers `review/round-1.md` (rejected, judging round 1). On `fix/TCW-245`,
rebased onto main at `ce41c6053`, which now holds TCW-241.

## What was done

1. **Tests first.** Four new tests in `web/client/src/ui/app.test.tsx`,
   using two helpers, `leavingAsks` and `cancelConfirmed`. Each was red
   before the fix, at the line that names the defect:
   - **R1**, the reviewer's reproduction: a new-item create answers after
     its form was cancelled and reopened. Red with "expected "bound " to be
     called 1 times, but got 0 times": leaving did not ask, because the old
     form's `onDirty(false)` had cleared the new form's unsaved flag.
   - **R2**: a file save answers after its form was cancelled and reopened.
     Red at the check that the reopened form still holds "Second.". The form
     was gone, closed by the old answer's `workSaved`.
   - **R3**: a file read answers after the properties form was opened on the
     same item. Red: the file form replaced the properties form.
   - **R4**: an adoption answers after the Tickets view was left for "+ New
     item" on the same page. Red: the address moved to `/work/X-1-please`.
2. **Fix** (`web/client/src/ui/app.tsx`): the visit number of D1 now also
   goes up when the open work form changes (`workMode !== shownForm`). The
   form is adopted while rendering, beside the page.
   - `enterWorkMode` makes a new `workMode` object at each opening, and the
     only other change is to `null`. So closing a form and opening it again
     is a change too.
   - Each form's callbacks, and `openFile` and `newFile`, already check the
     visit, so they all take the late path once their form has closed or
     been replaced.
   - The separate form check in `onCreated`, from round 1, is removed, since
     the visit now covers it. The `workMode` field of `current` is removed
     with it.
3. **Mutation check.** With `|| workMode !== shownForm` removed, R1–R4 and
   the round-1 test "TCW-245 D7: a new-item form cancelled while its create
   runs does not move" all went red: 5 failed, 17 passed. Restored, and
   confirmed with `grep`.
4. **Documentation.**
   - `docs/guide/web-viewer.md` and the release note now say a left save's
     message comes "when it succeeds", not "when it finishes", since a late
     failure is silent. Both also cover a form cancelled and opened again
     while it saves.
   - The long line at `web-viewer.md:171` is rewrapped.
   - The changelog entry says what raises the visit.
5. **Spec.** D7 is widened to every work form that replaces the item page.
   The out-of-scope bullet that kept those forms "as today" is removed.
6. **Build.** `pnpm build`, with the rebuilt `tcw/serve/dist` committed.
7. **Rebase.** Local main had three unpushed lifecycle commits for this
   item. They were rebased onto origin/main, which now has TCW-241's merge,
   and TCW-246's new folder was committed. The branch was then rebased onto
   main with no conflicts.

## Test results (run just now, on the rebased branch at `44e2b9bec`)

- `pnpm test`: 19 files, 350 tests passed (346 in round 1, plus R1–R4).
- `pnpm lint`, `pnpm typecheck` and `pnpm check:build`: each exit 0.
- `PATH="$PWD/.venv/bin:$PATH" pnpm test:e2e` (before the rebase): 4 runs,
  of which 2 passed all 18 tests. In the other 2, the only failure was
  `web/e2e/missing-parent.spec.ts:81`, which is TCW-246 and fails the same
  way on main.
- `pytest`, as CI runs it, from this worktree's virtual environment:
  10050 passed, 199 skipped, exit 0 (26 minutes, at `44e2b9bec`).

## What the plan or spec got wrong

- **Spec, D7 and the out-of-scope list:** they kept work forms on the same
  page "as today", on the reasoning that only the record editor and the
  new-item form are moved by a late answer. That was wrong. The new-item
  form's `onDirty` runs before `onCreated`'s form check, and every work
  form's `onSaved` closes whatever form is open (`setWorkMode(null)`). So a
  late answer could mark a reopened form's draft as saved, or close it. D7
  now covers every form that replaces the item page.
- **Round 1's guide and release-note text** said a left save's message
  comes when it finishes. It comes only when the save succeeds.

## Records changed

None. `capabilities.yaml` still declares no change, and review round 1
found `tcw.capabilities/web/editing` still true.

## Rejections answered

- `review/round-1.md`: the late new-item answer that clears a reopened
  form's unsaved flag (R1), widened to every page-replacing work form (R2).
  Its two findings for a separate change were folded in here, since they
  have the same cause: `openFile`/`newFile` after another form opened (R3),
  and `onAdopted` after the Tickets view was left (R4). The documentation
  corrections are also done.

## Left for later

- TCW-246: `web/e2e/missing-parent.spec.ts:81`, which predates this change.
