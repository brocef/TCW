# Implement round 1 — The web end-to-end tests accept any server already listening on their port as ready

## What was done

1. `web/e2e/server.ts`: `startServer` runs a command, takes the address from what it prints, and stops what it started. Its tests are `web/e2e/server.spec.ts`.
2. The `parity`, `jira` and `missing-parent` specs use it with `--port 0`, so the system picks a free port. No port is named in `web/e2e`.
3. **Proof.** With another program answering on 8891, 8892 and 8895, two runs of the whole suite at the same time passed. Main's `missing-parent.spec.ts` accepted that program as its server and failed.
4. The changelog. No release note: this is about the project's own tests.

## Checks

On the branch `fix/web-backlog`, which holds TCW-249, 126, 127, 129, 128, 247 and 248:

- Bare `pytest`: `10226 passed, 199 skipped`, none failed, at `82ad53026`, which holds all twelve items of this batch. The files were split over eight `pytest` commands run at the same time.
- `pnpm test`: 397 passed. `pnpm lint`, `pnpm typecheck` and `pnpm check:build`: exit 0.
- End to end: 27 passed. `tcw validate`: 0 errors, 0 warnings.
- The QA plan in a real browser: both scenarios passed.

## What the plan or the spec got wrong

- A test of the helper first failed: Node prints a process ID in color under Playwright. The test prints it as text.

## Autonomous decisions

- **Moving the item out of `request`.** Brian, on 2026-12-18: "Work autonomously on the backlog". Nearly every open item was at `request`, so the sentence can only mean moving them on.
