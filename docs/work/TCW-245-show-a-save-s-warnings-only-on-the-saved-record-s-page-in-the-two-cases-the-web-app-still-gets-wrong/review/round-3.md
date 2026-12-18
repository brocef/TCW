---
verdict: accepted
judges: 3
---

# Review round 3

Reviewed by a third read-only agent (`tcw:reviewer`). It did not write the
code, and it is neither of the earlier reviewers. It worked from the worktree
at `4c400e8f5`, which was clean and unchanged before and after.
Its reproduction and mutation runs used a scratch copy.

## Checks

- `pnpm test`: 19 files, 353 tests passed. `pnpm lint`, `pnpm typecheck` and
  `pnpm check:build` each exit 0, and the rebuilt bundle matches the
  committed one.
- `PATH="$PWD/.venv/bin:$PATH" pnpm test:e2e`, two runs: all 11
  `parity.spec.ts` tests passed in both. The one failure in each run was
  `missing-parent.spec.ts:81`, which is TCW-246 and fails the same way on
  main's own build.
- The whole suite as CI runs it (bare `pytest`): run by the author at
  `99adf6131`, `10050 passed, 199 skipped in 1157.89s`, exit 0. Only round
  files have changed since.
- `documentation-sync`: three entries fire, the changelog (Any-Code-Change),
  the release notes (Public-API) and `docs/guide/web-viewer.md`
  (Guide-Topic-Change). Each has its file on the branch, and each is true of
  the code. No other entry fires.

## Acceptance criteria

1. Met: "TCW-245 C1".
2. Met: "C2".
3. Met: "C3".
4. Met: "C4".
5. Met: "C5".
6. Met: "C6a" and "C6b".
7. Met: "C7".
8. Met: "C8".
9. Met: "C9".
10. Met: "C10".
11. Met: "TCW-219 AC 3", unchanged.
12. Met: "C12".
13. Met: "C13".
14. Met: "C14".
15. Met: "C15".
16. Met: "C16", and the code skips the old scope's loaders.
17. Met: "C17".
18. Met: no existing line of `app.test.tsx` is removed or changed, and the
    TCW-125 and TCW-219 tests pass.
19. Met: `parity.spec.ts` finds the new record by its heading and tree row.
20. Met: see the checks above.

`capabilities.yaml` (no change) is still right:
`tcw.capabilities/web/editing` says nothing the change contradicts.

## Review round 2's rejection: answered

- **B1:** `openNewItem` and `openTickets` do nothing when their own form is
  already open. With either guard removed, only R5, or only R6, fails. A
  click on the other header button still opens a new form and ends the
  running request's visit, as D7 says.
- **B2:** `lateWorkAnswer` re-reads the item only when the page the save
  started on (which includes the scope) is still shown, and no form is open
  over it. With the re-read replaced by `void 0`, only R7 fails. The re-read
  does not reset the comment box or the declaration draft.
- The changelog sentence round 2 faulted is now true.

## Minor, not blocking

1. No test checks each of `lateWorkAnswer`'s three guards on its own.
   Removing `!formOpen` would let a late answer reset an open properties
   form's draft, and nothing would fail.
2. A page-part save that answers while a form is open over its page is not
   shown once that form is cancelled, until the item is next read. D2 allows
   this on purpose. On main, the same late answer closed the form.
3. R5's "exactly one `POST /api/work`" check cannot fail as written, since
   the test never clicks Save twice. Its other two checks do the work.

## Left for a separate change

- TCW-246.
- A declaration save that answers after a form was opened and closed over
  its page is not refreshed in the reopened declaration section, which loads
  its own data. Main behaves the same.
