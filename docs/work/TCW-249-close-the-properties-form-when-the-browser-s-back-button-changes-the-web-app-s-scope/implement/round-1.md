# Implement round 1 — Close the properties form when the browser's Back button changes the web app's scope

## What was done

1. **Tests first.** `app.test.tsx`, the tests named `TCW-249 C1` to `C5`, `C7` and `C8`.
2. **D1, D2.** In `app.tsx`, `scopeOf` names the scope of an address. The question about unsaved changes is asked for a move that changes it, and `shownScope` closes the form when history changes it.
3. **D3.** `lateWorkAnswer` and the late branch of `save` read the lists again under the scope now shown.
4. **D4.** `savedDetail` and `savedItem` put a save's answer on the page at once.
5. **Mutations.** Each behavior was broken in a scratch copy, and the test named for it failed.
6. **Records.** The changelog and the release note. `tcw.capabilities/web/editing` already says what a save does, and did not need a change.

## Checks

On the branch `fix/web-backlog`, which holds TCW-249, 126, 127, 129, 128, 247 and 248:

- Bare `pytest`: `10226 passed, 199 skipped`, none failed, at `82ad53026`, which holds all twelve items of this batch. The files were split over eight `pytest` commands run at the same time.
- `pnpm test`: 397 passed. `pnpm lint`, `pnpm typecheck` and `pnpm check:build`: exit 0.
- End to end: 27 passed. `tcw validate`: 0 errors, 0 warnings.
- The QA plan in a real browser: the three scenarios passed.

## What the plan or the spec got wrong

- The spec missed that a save answering after the scope changed left the old value on the page. The test of criterion 4 showed it, and D3 was added. It replaces a rule of TCW-245 D2.
- The spec missed D4. QA showed it: a second save right after a first one was refused as stale. Main does the same, 4 times of 4 for a capability.

## Autonomous decisions

- **Moving the item out of `request`.** Brian, on 2026-12-18: "Work autonomously on the backlog". Nearly every open item was at `request`, so the sentence can only mean moving them on.
- **D3 and D4 were folded in** instead of filed: both are small, and both are the refusal or the stale page that this item is about.
