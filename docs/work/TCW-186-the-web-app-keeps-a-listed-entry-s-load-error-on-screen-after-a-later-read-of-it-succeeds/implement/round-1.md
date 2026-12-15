# Implement round 1

## What was done

1. **Step 1, the tests first.** Three tests are added to
   `web/client/src/ui/app.test.tsx`, after "a listed term read again after it
   failed shows loading, not unselected". Each one uses a shared helper,
   `holdEntryReadsUntilBoard`, which holds a term's read until the board has
   answered (spec, Acceptance criteria, opening note).
   - "a listed term read again after it failed shows its page, not the
     error" (AC 1 and 2).
   - "a listed term's successful read leaves the board's error" (AC 3).
   - "a listed term's failed read leaves the board's error" (AC 4).

   On the unfixed code, tests 1 and 3 failed and test 2 passed, as the plan
   expected:
   - Test 1 failed at the wait for the "Failed to load" line to go
     (`AssertionError: expected <span …(2)></span> to be null`, at
     `await waitFor(() => expect(screen.queryByText(/Failed to load/)).toBeNull())`).
     This is the defect: Thing's second read succeeded, and the line stayed.
   - Test 3 failed at the first `findByText(/Failed to load: board broke/)`
     (`Unable to find an element with the text: /Failed to load: board broke/`).
     The term's message had replaced the board's, which is the defect AC 4
     names.
2. **Step 2, the fix**, in `web/client/src/ui/app.tsx`, as the plan gives it:
   - `TLoadError` and `listError` are added beside `TAnswer`.
   - `loadError` is now derived from
     `loadProblem: { message, page } | null`.
   - The four list, board and project reads clear the value or set
     `listError(...)` (D2).
   - The record effect's success clears the line only when its `page` is the
     page just read, behind the `stale` guard (D3, D5).
   - The record effect's listed failure leaves a list's error alone (D4), and
     its comment gains the sentence the plan gives.
   - `grep setLoadError` finds nothing.
3. **Step 3, the bundle.** `pnpm build` rebuilt `tcw/serve/dist`, and it is
   committed. `pnpm check:build` exits 0 on the committed tree.
4. **Step 4, Documentation Sync.**
   - Added `docs/changelogs/upcoming/<folder>.md` (`## Fixed`) and
     `docs/release-notes/upcoming/<folder>.md` (`## Fixes`).
   - No other entry fires. `docs/guide/web-viewer.md` mentions Retry only for
     the Jira fallback banner (line 218), and nothing describes when the error
     line clears. README, the example READMEs, skills, configure references,
     jira.md, CONTRIBUTING.md, documentation.md and use-cases.md are
     unaffected: no command, key, skill, workflow, layout or setup changes.
5. **Browser check.** Run against `tcw serve` (the worktree's install, so the
   rebuilt bundle) in a copy of `examples/unary/bookshelf`. It was driven by a
   headless Playwright script rather than the Chrome profile; see Autonomous
   decisions.
   - The page opened at `/taxonomy/book`.
   - `chmod 000 docs/taxonomy/shelf/tcw-taxonomy.yaml`, then a click on Shelf:
     "Failed to load: HttpError: [Errno 13] Permission denied: …".
   - A click on Book: the error line stays (1 line).
   - `chmod 644`, then a click on Shelf: no error line, and Shelf's page is
     shown with its Edit button.
   - The same script against the old bundle (`git checkout -- tcw/serve/dist`,
     then rebuilt afterwards) left the error line on screen and showed no Edit
     button. So the check observes the defect.

## Test results (run just now)

- `pnpm test`: 18 files, 315 tests passed.
- `pnpm lint`: exit 0. `pnpm tsc --noEmit`: exit 0.
- `pnpm prettier --check` on the two changed files: clean.
- `pnpm check:build`: exit 0 on the committed tree.
- `pytest tests/test_documentation_layout.py`: 14 passed.
- The full Python suite, `.venv/bin/pytest -q -x` from the worktree root:
  `9287 passed, 115 skipped in 1332.66s`.

`pnpm typecheck` as a whole exits 1, because its `prettify:check` step
reports 388 files. The same 388 are reported with this change stashed, and
none of them is a file this change touches, so this failure was already there
before this change. CI does not run `pnpm typecheck`.

## What the plan or spec got wrong

- **The browser check's file-permission method.** It works only if the file
  is made unreadable after the list has loaded. An unreadable term file also
  fails the list read (`GET /api/taxonomy` answers 500), so the file must
  stay readable until the page has loaded, and then it can be locked. Moving
  between entries reads only the entry, not the list.
- **Test 3's failure point.** The plan expects test 3 to fail "at the
  assertion that the board's message is shown". It does, but at the first
  such assertion (the `findByText`), not the later one, because the term's
  message replaces the board's before the first find succeeds.
- Otherwise nothing was wrong: the code matched the plan's line references,
  and the design was built as written.

## Records changed

None. `capabilities.yaml` declares empty lists, as the spec says.

## Rejections answered

None (first round).

## Autonomous decisions

The spec lists no autonomous decisions. These were made during
implementation:

- **The tests hold the term's read with a shared helper.**
  - Question: how should the tests hold the term's read?
  - Options: inline wrappers in each test, as the prototype did, or one
    helper.
  - Choice: one helper, `holdEntryReadsUntilBoard`.
  - Why: the plan asks all three tests to hold the read. The prototype's
    tests 2 and 3 did not, and without the hold, test 3's outcome depends on
    timing.
- **The browser check ran in headless Playwright Chromium.**
  - Question: where should the browser check run?
  - Options: the dedicated Claude Chrome profile, or a headless Chromium
    driven by the repository's own `@playwright/test`.
  - Choice: headless Chromium.
  - Why: it touches no profile, is repeatable as a script, and could be run
    against both the old and the new bundle to show that the check sees the
    defect.
