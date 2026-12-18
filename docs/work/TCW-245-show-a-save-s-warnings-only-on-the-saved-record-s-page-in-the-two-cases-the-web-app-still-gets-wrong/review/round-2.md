---
verdict: rejected
judges: 2
---

# Review round 2

Reviewed by a second read-only agent (`tcw:reviewer`). It did not write the
code, and it is not the round-1 reviewer. It worked from the worktree at
`f98276f1c`, which was clean and unchanged before and after. Its
reproduction tests ran in a scratch copy. The author then checked both
blocking findings against the code; both hold.

## Checks run by the reviewer

- `pnpm test`: 19 files, 350 tests passed. `pnpm lint`, `pnpm typecheck` and
  `pnpm check:build` each exit 0, and the bundle has the committed name.
- `PATH="$PWD/.venv/bin:$PATH" pnpm test:e2e`: 18 passed.
- `pytest tests/serve -q`: 486 passed. The whole suite, as CI runs it, was run
  by the author at `44e2b9bec`, and only `implement/round-2.md` has changed
  since: `10050 passed, 199 skipped`, exit 0.
- `documentation-sync`: the changelog, release-note and guide entries fire,
  and each has a file on the branch. No other entry fires.

## Acceptance criteria

1–17: met. Each "TCW-245 C<n>" test is present and passes; criterion 6 has
C6a and C6b. For 16, the code also skips the list read once the scope has
changed. 18: met, since the older TCW-125 and TCW-219 tests are unchanged
(the diff only adds lines to `app.test.tsx`) and pass. 19: met. 20: met (see
the checks above).

`capabilities.yaml` (no change) is still right.

## Review round 1's rejection: answered

- Form callbacks, `openFile` and `newFile` all check the visit, which now
  goes up when the open form changes.
- Mutation check: with `|| workMode !== shownForm` removed, D7, R1, R2, R3
  and R4 all failed. R1 and R2 end by checking that leaving asks, so a
  cleared unsaved flag cannot pass by accident.
- D7 is widened, the guide says "when it succeeds", and the long line is
  rewrapped.

## Why rejected

**B1 (blocking): clicking "+ New item" while a new-item create runs can make
a duplicate item.**

- `enterWorkMode` makes a new `{ mode: "new" }` object, which starts a new
  visit. But `NewItemForm` has no key, so React keeps the same component,
  with its draft.
- The create's answer then counts as late: it shows only the toast and does
  not move the user. The form still shows "First", Save is enabled, and the
  unsaved flag is cleared, so a second Save sends a second `POST /api/work`.
- Main moves to the new item and sends one POST. This has been in TCW-245
  since round 1.
- Clicking "Tickets" again while an adoption runs has the same cause: the
  user stays on Tickets, and X-1 still offers Adopt.

**B2 (minor, new in round 2): a late page-part answer no longer shows on its
own page.** The steps: type a comment and click Add, then open the
properties form and Cancel it, and only then does the comment answer. Round
2 shows the toast but reads the item 0 times, so the comment is missing from
the page. Main and round 1 read it once.

**Changelog:** its sentence "A new-item create moves only while the form
that started it is still open" is not true under B1.

**What implement must do:**

- Make reopening the same header form either a fresh form or no new opening.
- Let a late work save re-read the item while its page is still the one
  shown, or record why not.
- Add a test for each, and correct the changelog.

## Left for a separate change

- Clicking "+ New item" while its form is open (no save running) keeps the
  old draft even after the user agreed to discard it. This is already so on
  main; B1's fix may also fix it.
- TCW-246.
