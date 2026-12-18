# Implement round 1 — The web board says its objects are not listed where the CLI says its work items are not listed

## What was done

1. **Test first.** `app.test.tsx`, `TCW-127 C1`, for all three axes.
2. `LEFT_OUT` in `app.tsx` gives each axis the words of `tcw/tree_scope.py` and of the work listing.
3. An existing test of the notice had the old words, and was changed.
4. The web viewer guide, the changelog and the release note.

## Checks

On the branch `fix/web-backlog`, which holds TCW-249, 126, 127, 129, 128, 247 and 248:

- Bare `pytest`: `10226 passed, 199 skipped`, none failed, at `82ad53026`, which holds all twelve items of this batch. The files were split over eight `pytest` commands run at the same time.
- `pnpm test`: 397 passed. `pnpm lint`, `pnpm typecheck` and `pnpm check:build`: exit 0.
- End to end: 27 passed. `tcw validate`: 0 errors, 0 warnings.
- The QA plan in a real browser: passed on all three axes, compared with the command line.

## What the plan or the spec got wrong

- Nothing.

## Autonomous decisions

- **Moving the item out of `request`.** Brian, on 2026-12-18: "Work autonomously on the backlog". Nearly every open item was at `request`, so the sentence can only mean moving them on.
