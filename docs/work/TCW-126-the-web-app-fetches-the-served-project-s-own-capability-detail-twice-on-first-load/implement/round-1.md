# Implement round 1 — The web app fetches the served project's own capability detail twice on first load

## What was done

1. **Tests first.** `app.test.tsx`, `TCW-126 C1` to `C4`.
2. `listsRead`, a number raised when the lists are read, replaces the whole `data` as the reason to read an entry again. The board's answer no longer causes it.
3. **An existing test was changed** (criterion 5): "a listed term read again after it failed shows loading…". It relied on the board's answer reading the term again, which is the defect. It now presses the notice's Retry, and checks the same thing.
4. The changelog. No release note: nothing a user sees has changed.

## Checks

On the branch `fix/web-backlog`, which holds TCW-249, 126, 127, 129, 128, 247 and 248:

- Bare `pytest`: `10226 passed, 199 skipped`, none failed, at `82ad53026`, which holds all twelve items of this batch. The files were split over eight `pytest` commands run at the same time.
- `pnpm test`: 397 passed. `pnpm lint`, `pnpm typecheck` and `pnpm check:build`: exit 0.
- End to end: 27 passed. `tcw validate`: 0 errors, 0 warnings.
- The QA plan in a real browser: both scenarios passed; the entry was read once.

## What the plan or the spec got wrong

- A change of scope still reads an entry twice, once for the scope and once for its new lists. It did before, and the item is about the first load.

## Autonomous decisions

- **Moving the item out of `request`.** Brian, on 2026-12-18: "Work autonomously on the backlog". Nearly every open item was at `request`, so the sentence can only mean moving them on.
