---
verdict: accepted
judges: 1
---

# Review round 1

Reviewed by a separate read-only agent (`tcw:reviewer`) that did not write the code, on fix/TCW-125 at 3adba619 (made from main at 5da2d42b, which has not moved). Recorded by the coordinating session of the autonomous bug run on 2026-12-16.

## Checks run for this round

- `pnpm test`: 19 files, 322 tests passed. `pnpm lint`: exit 0. `pnpm exec tsc --noEmit`: exit 0. `pnpm check:build`: exit 0.
- Python suite: the change touches no Python file; relied on the run of this commit (`9723 passed, 118 skipped`, no failures), started after the bundle was built and staged.
- The tests failing before the fix: the reviewer copied the web client into a throwaway folder with main's `app.tsx` and `work-forms.tsx` and the new tests: `Tests 2 failed | 103 passed (105)` — the app test with `Unable to find an accessible element with the role "alert"` on the new item's page, the form test because `onCreated` was called without the answer.

## Acceptance criteria

1. Met: the new item's page shows both warning shapes the create answered with (a plain string and a structured severity/field/message), in the "Saved with validation issues" box.
2. Met: a create with no warnings opens the new page with no box.
3. Met: the form passes the server's answer as `onCreated`'s third argument.
4. Met in intent, judged as for TCW-122..124: test, lint, tsc and check:build pass; `pnpm typecheck` fails on main itself for its whole-repository prettier half.

`capabilities.yaml` declares no change, which is right: `web/editing` already promises the warning, and the code now keeps that promise.

## What the reviewer checked beyond the criteria

- Every path: the success path shows the warnings before moving, and the move does not clear them; there is one box, so they show once; an error answer carries no warnings; the new-item form has one entry point, which clears earlier warnings; a child item and Jira mode use this same form.
- `onCreated` has one implementation and one handler; every other write in the web client already passes its answer to the same display.
- Both warning shapes match what the server sends (`checked_reference` and `reported` in tcw/serve's work routes), formatted by the same function every other save uses.
- Jira mode (QA scenario 2, not run by hand: no Jira here) is covered from both sides: a server test proves a Jira create answers with the recorded-link warning in structured form, and the new client test proves a structured warning reaches the box.
- The guide text added to `docs/guide/web-viewer.md` is accurate for files and Jira mode. The headless browser comparison in the implement round is credible: its two warning lines are the server's real texts.

## Findings

Belongs to this change:
- QA plan scenario 1 expected "1 validation issue"; a parent in another files-mode project gives 2 ("not checked" and "not nested"). Corrected in the spec's QA plan by the coordinating session in this round's commit (wording only).

Needs a separate change (filed):
- The "Saved with validation issues" box stays up on every page the user visits after a save or a create, until the next save or until a form is opened: `navigateTo` never clears the warnings. This was already true of every save before this change; this change relies on the box surviving the move to the new item, so a fix must keep that (for example, clear the warnings on a move unless it is the move that follows a save).

## Autonomous decisions

- Accepted on the reviewer's recommendation, with the lingering warnings box filed separately rather than fixed here: it predates this change, affects every save, and its fix must be designed around the behaviour this item depends on.
