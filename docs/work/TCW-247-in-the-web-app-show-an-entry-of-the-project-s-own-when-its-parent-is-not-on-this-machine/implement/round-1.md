# Implement round 1 — In the web app, show an entry of the project's own when its parent is not on this machine

## What was done

1. **Tests first**, in `tests/serve/test_overrides.py` (`tcw247`), `tests/test_tree_parent_missing.py`, `content-views.test.tsx` and `web/e2e/missing-parent.spec.ts`.
2. `_read_for_detail` in `tcw/store/fs.py` reads an object whose project's view cannot be built from its own declaration. `update_term` checks a Feature's vocabulary only where the project's own declaration decides it (D3).
3. The server's answer carries `unavailable`, and the page prints it under the "partial" line.
4. **Mutations.** Each behavior was broken in a scratch copy. Two in `_read_for_detail` survived, and a test of the store itself was added.
5. `tcw.capabilities/web` and `web/editing`, the web viewer guide, UC-6, the changelog and the release note.

## Checks

On the branch `fix/web-backlog`, which holds TCW-249, 126, 127, 129, 128, 247 and 248:

- Bare `pytest`: `10226 passed, 199 skipped`, none failed, at `82ad53026`, which holds all twelve items of this batch. The files were split over eight `pytest` commands run at the same time.
- `pnpm test`: 397 passed. `pnpm lint`, `pnpm typecheck` and `pnpm check:build`: exit 0.
- End to end: 27 passed. `tcw validate`: 0 errors, 0 warnings.
- The QA plan in a real browser: the three scenarios passed.

## What the plan or the spec got wrong

- Criterion 6 said 503 for every entry that only the parent has. By its path alone the answer was and is 404, as the command line exits 4. The criterion now says so.
- Criterion 4 holds for an entry that overrides one of the parent's. An entry that overrides nothing has the same text, and so the same revision, with and without the parent. The criterion now says so.
- D3 missed one case, found at review: a Feature's vocabulary naming an entry whose own declaration gives no kind. Only the parent can tell whether that is a Feature. The save was accepted and wrote what `tcw validate` then reports. It is now refused, with a test that failed before.

## Autonomous decisions

- **Moving the item out of `request`.** Brian, on 2026-12-18: "Work autonomously on the backlog". Nearly every open item was at `request`, so the sentence can only mean moving them on.
- **Allowing edits.** `tcw capabilities set` already allows them in this state, so the page does what the command line does.
