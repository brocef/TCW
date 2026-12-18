# Implement round 1 — List the projects that are here when a --scope view covers a missing parent

## What was done

1. **Tests first**, in `tests/test_scope_trees.py` and `tests/serve/test_overrides.py` (`tcw248`).
2. `list_rows` and `show_row` in `tcw/tree_scope.py` read the project that `--project` keeps from its own declarations when its view cannot be built, marked partial, with the warning.
3. **Mutations.** Each behavior was broken in a scratch copy, and a test failed for it.
4. UC-6, the command line, related projects, taxonomy and web viewer guides, the two skills, seven capability records, the changelog and the release note.

## Checks

On the branch `fix/web-backlog`, which holds TCW-249, 126, 127, 129, 128, 247 and 248:

- Bare `pytest`: `10226 passed, 199 skipped`, none failed, at `82ad53026`, which holds all twelve items of this batch. The files were split over eight `pytest` commands run at the same time.
- `pnpm test`: 397 passed. `pnpm lint`, `pnpm typecheck` and `pnpm check:build`: exit 0.
- End to end: 27 passed. `tcw validate`: 0 errors, 0 warnings.
- The QA plan in a real browser: the three scenarios passed.

## What the plan or the spec got wrong

- The first version also changed `show` of another project's entry by full identifier without `--project`. TCW-112's criterion 26 chose exit 7 there, and its test failed. The change was narrowed, and D2 says so.
- `--project <child>` first warned that it shows that project's own declarations, and then, when one of its files could not be read, that the project is unavailable, and listed nothing. The first line is now printed only when something is shown (found at review).

## Autonomous decisions

- **Moving the item out of `request`.** Brian, on 2026-12-18: "Work autonomously on the backlog". Nearly every open item was at `request`, so the sentence can only mean moving them on.
- **Whether `--scope up`, `down` and `all` should list what is here, or keep exit 7.** Two read-only advisors were asked on one stand-alone brief.
    - Codex: keep exit 7 and correct UC-6. Partial records do not say what overrides what, so grouping them would print two capabilities where there is one.
    - A second agent: the same, from running it. With a child that overrides an entry's description, a degraded `down` prints two rows for one entry and says that nothing overrides it. It proposed the `--project` change.
    - Chosen: keep exit 7, correct UC-6, and make `--project` work, which meets the ticket's stated reason. The ticket names this alternative itself.
