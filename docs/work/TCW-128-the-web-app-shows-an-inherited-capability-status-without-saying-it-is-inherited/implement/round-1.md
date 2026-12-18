# Implement round 1 — The web app shows an inherited capability Status without saying it is inherited

## What was done

1. **Tests first**, in `tests/serve/test_overrides.py` (`tcw128`), `content-views.test.tsx` and `shared-components.test.tsx`.
2. `Capability.status_from`, filled from `Combined.declared_by`; `statusFrom` in the server's records; "(inherited)" in the row and "inherited from" on the page.
3. **Mutations.** Each behavior was broken in a scratch copy. One survived, the server also sending the store's own key, and a test was added.
4. `tcw.capabilities/web`, the web viewer guide, the changelog and the release note.

## Checks

On the branch `fix/web-backlog`, which holds TCW-249, 126, 127, 129, 128, 247 and 248:

- Bare `pytest`: `10226 passed, 199 skipped`, none failed, at `82ad53026`, which holds all twelve items of this batch. The files were split over eight `pytest` commands run at the same time.
- `pnpm test`: 397 passed. `pnpm lint`, `pnpm typecheck` and `pnpm check:build`: exit 0.
- End to end: 27 passed. `tcw validate`: 0 errors, 0 warnings.
- The QA plan in a real browser: both scenarios passed.

## What the plan or the spec got wrong

- Nothing.

## Autonomous decisions

- **Moving the item out of `request`.** Brian, on 2026-12-18: "Work autonomously on the backlog". Nearly every open item was at `request`, so the sentence can only mean moving them on.
- **The command line's `--json` was left as it is.** Nobody asked for the key there, and its shape is a contract.
