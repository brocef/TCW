---
verdict: accepted
judges: 1
---

# Review round 1

Reviewed by a separate read-only agent (`tcw:reviewer`) that did not write the code, on fix/TCW-122 at 28fc8744 (made from main at ebb88db1, which has not moved since). Recorded by the coordinating session of the autonomous bug run on 2026-12-15. `git status` was clean before and after the reviewer's checks.

## Checks run for this round

- `pnpm test`: 18 test files, 316 tests passed.
- `pnpm lint`: exit 0, no warnings.
- `pnpm exec tsc --noEmit`: exit 0.
- `pnpm check:build`: exit 0; the fresh build is the committed `index-TeFH747w.js`, and `index.html` points to it.
- `prettier --check` on the source and entry files the change touches: pass.
- Before the fix (run by the coordinating session, since the reviewer could not change the tree): with main's `web/client/src/ui/app.tsx` put back, `vitest run web/client/src/ui/app.test.tsx` gave `1 failed | 80 passed (81)`, the new test failing; with the fix, `81 passed`.
- Python suite, not rerun (the change touches no Python): on this commit, bare `pytest` from the worktree root gave `9695 passed, 118 skipped`, no failures.
- Documentation entries: the changelog and release-notes `upcoming/` entries fire and are present and accurate; `docs/guide/web-viewer.md` says Back and Forward work but not which tab an item opens on, so it needs no change; nothing else fires.
- `capabilities.yaml` declares no capability change, which is right: no record says which tab an item's page opens on.

## Acceptance criteria

1. Met. The new test (history `/work` then the item; open Lessons, Create, Cancel; Back, Forward) ends with Ask selected and Lessons not, and fails on main's code at that check.
2. Met. "coming back from a stage file's editor shows that stage's tab" still passes: Cancel changes state only, never the address, so the history branch does not run.
3. Met in its intent, not as worded. `pnpm test`, `pnpm lint` and `tsc --noEmit` (the second half of `pnpm typecheck`) pass. The first half of `pnpm typecheck`, a whole-repository `prettier --check`, fails on main itself (about 452 files, mostly Markdown under `docs/`, plus JSON and Python test data), before and after this change; the files this change touches pass it. The criterion's wording is a spec defect, not a failure of the change.
4. Met. `pnpm check:build` passes on the committed bundle.

## Questions judged

- When the tab is cleared: only when the address path changes to a different page than the one held. Moves on the same page (a query-string change, the Jira-key-to-folder replacement, coming back from the editor) keep it; a held Back or Forward the user lets through takes the same branch. No history move found where clearing is wrong.
- Setting state while the page draws: the moved `useState` is still unconditional, its other uses come later, and React discards that pass and draws again before showing anything, as the block's other setters already rely on. No stale value.
- The test's in-memory history is a faithful model: `navigate(-1)` and `navigate(1)` are the same kind of move the browser buttons make and change the path the fixed block reads. The browser's own event wiring is library code; the QA plan's first scenario covers it in a real browser.

## Findings

Belongs to this change: none that block. The spec's line numbers are from 90ce0fb3, not ebb88db1 (the implement round says so; the design is unaffected). The implement round's Markdown fails prettier, like about 230 other files under `docs/work`.

Needs a separate change:
- The repository-wide prettier backlog that makes `pnpm typecheck` fail on main, and with it any spec criterion naming `pnpm typecheck`.
- `errors` and `conflict` are still not cleared on a history move: out of scope by the spec's choice (its Notes).

## Autonomous decisions

- Accepted with criterion 3 judged on its intent, since the failing half of `pnpm typecheck` fails identically on main.
