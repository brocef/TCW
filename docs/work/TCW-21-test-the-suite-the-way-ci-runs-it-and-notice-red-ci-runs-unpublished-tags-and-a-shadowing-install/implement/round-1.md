# Implement round 1 — Test the suite the way CI runs it, and notice red CI runs, unpublished tags and a shadowing install

## What was done

1. **Tests first**, in `tests/test_suite_collects.py` and `tests/test_cut_version.py`.
2. `tests/test_suite_collects.py` starts the collection as CI does, in a process of its own.
3. `scripts/cut_version.py --check` asks for the last finished CI run on `main` and for the pushed tags PyPI does not list. A cut prints the same notices and is never stopped by them.
4. `AGENTS.md`, `docs/development/releasing.md`, `CONTRIBUTING.md` and the changelog. No release note: this is about the project's own releases.

## Checks

On the branch `fix/small-backlog`, which holds TCW-21, 160, 240 and 208:

- Bare `pytest`: `10226 passed, 199 skipped`, none failed, at `82ad53026`, which holds all twelve items of this batch. The files were split over eight `pytest` commands run at the same time.
- `tcw validate`: 0 errors, 0 warnings. The QA plan by hand: every scenario passed, with `gh` and the network and without them.

## What the plan or the spec got wrong

- The spec did not say what happens when a reply is cut off or has another shape. The review found that it stopped the cut. Every failure of the two questions is now a notice.

## Autonomous decisions

- **Moving the item out of `request`.** Brian, on 2026-12-18: "Work autonomously on the backlog". Nearly every open item was at `request`, so the sentence can only mean moving them on.
- **Where the notices are printed.** At `--check` and at a cut, the two moments when somebody is about to release. Nothing new runs on a schedule.
- **The age of a tag counts from when it was made**, as the spec says, since git keeps no time of a push.
