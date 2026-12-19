# Implement round 1 — Say which manifest entry settles one project ID found in two folders

## What was done

1. `_duplicate` in `tcw/store/project.py` writes the message for both lookups.
2. Tests, the changelog and the release note.

## Checks

- Against the code before the change, the test in `test_manifest_cli.py` fails.
- Bare `pytest`: `10448 passed, 199 skipped`, none failed, at `553dc3498`, on Python 3.14, the files split over four `pytest` commands run at the same time. After it only one message and its test changed, and two guides; the eight test files that use them passed on Python 3.12 and 3.14. CI ran the whole suite on what was merged, `4f7aac512`, on Python 3.11 and 3.14: passed (run 50431893447).
- The QA plan by hand: every scenario passed.

## What the plan or the spec got wrong

- Where `TCW_PROJECT_<ID>` gave the second folder, the suggested entry would change nothing, since the variable is read first. The review found it; the message now names the variable.

## Autonomous decisions

- **Moving the item out of `request`.** Brian, on 2026-12-18: "Work autonomously on the backlog".
- **The entry goes in the project whose link or lookup led to the second folder**, not always in the one the command runs in, since that is the manifest its lookup reads.
