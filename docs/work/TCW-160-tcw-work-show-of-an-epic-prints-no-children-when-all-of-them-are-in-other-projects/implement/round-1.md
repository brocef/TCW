# Implement round 1 — tcw work show of an epic prints no children when all of them are in other projects

## What was done

1. **Tests first**, in `tests/work/test_scope_work.py` (`tcw160`).
2. `_show` in `tcw/work/cli.py` prints one note on standard error, under the default scope, when the project declares children.
3. The record `work/read-a-work-item`, the command line guide, the changelog and the release note.

## Checks

On the branch `fix/small-backlog`, which holds TCW-21, 160, 240 and 208:

- Bare `pytest`: `10226 passed, 199 skipped`, none failed, at `82ad53026`, which holds all twelve items of this batch. The files were split over eight `pytest` commands run at the same time.
- `tcw validate`: 0 errors, 0 warnings. The QA plan by hand: both scenarios passed.

## What the plan or the spec got wrong

- Criterion 4 first used a child whose configuration is broken. That stops every command of its parent, on main too. It now uses a child's item that cannot be read.

## Autonomous decisions

- **Moving the item out of `request`.** Brian, on 2026-12-18: "Work autonomously on the backlog". Nearly every open item was at `request`, so the sentence can only mean moving them on.
- **A note, and not the children themselves.** Reading every child project on each `show` would make it slow and make it fail for reasons of other projects. The note names the option that does it.
