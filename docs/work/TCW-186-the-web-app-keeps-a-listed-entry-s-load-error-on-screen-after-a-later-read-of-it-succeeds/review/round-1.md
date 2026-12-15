---
verdict: accepted
judges: 1
---

# Review round 1

Reviewed by a separate read-only agent (`tcw:reviewer`), not the agent that wrote the code, over branch `fix/TCW-186` against main. Recorded by the coordinating session of the autonomous bug run on 2026-12-15.

## Checks run for this round

- **Suite, as CI runs it:** `.venv/bin/pytest -q` from the worktree root: `9287 passed, 115 skipped in 1176.65s`, exit 0.
- **Web:** `pnpm test` 18 files, 315 tests passed; `pnpm lint` exit 0; `pnpm check:build` exit 0 with the tree clean afterwards; `tsc --noEmit` exit 0.
- **Documentation entries** (`tcw work docs`, read entry by entry; the `documentation-sync` skill itself was not invoked by a subagent): Any-Code-Change and Public-API fired and are answered by the upcoming changelog and release-note files named for this item. No guide or example mentions "Failed to load"; nothing else fired.

## Acceptance criteria

1. **Met.** "a listed term read again after it failed shows its page, not the error"; the fix at `web/client/src/ui/app.tsx:668` clears the line only when the same page set it, after the stale-read return (D5 holds).
2. **Met.** Same test: opening another entry leaves the first entry's error.
3. **Met.** Changing line 668 to clear on any entry success makes tests 1 and 3 fail, so they check the rule.
4. **Met.** The D4 guard at `app.tsx:690-694`; removing it makes "a listed term's failed read leaves the board's error" fail.
5. **Met.** All 80 tests in `app.test.tsx` pass, and the whole web suite.
6. **Partly met.** `pnpm lint` and `tsc --noEmit` pass. `pnpm typecheck` exits 1, but only its `prettier --check .` step fails, on 389 files across the repository: the implementer found 388 with this change set aside, and the extra is this item's own Markdown. No code file this change touches is flagged. The criterion as written cannot pass for any change today; this does not bear on the fix, and CI does not run `typecheck`.
7. **Met.** 8. **Met.**

## Capability records

`capabilities.yaml` declares empty lists, which is right: no web capability record describes the load-error line.

## Findings

- D4's text says "page is null and a message is set"; the code checks only `page === null`. It differs only if `errorText` returned an empty string, which changes nothing a user sees. Not acted on.
- The repository-wide formatting failure behind `pnpm typecheck` is outside this item.

## Autonomous decisions

- Accepted with criterion 6 partly met, because its failing part is a repository-wide formatting state that predates the change and that CI does not check. Recorded by the coordinating session on the reviewer's recommendation, in the requester's absence (autonomous run authorised by Brian on 2026-12-15).
