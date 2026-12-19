# Implement round 1 — Name the repository in the manifest entry that provision suggests

## What was done

1. `_way_out` in `tcw/provision.py` names the path and the repository in both of its forms.
2. Tests, the changelog and the release note.

## Checks

- Against the code before the change, the tests of the advice in `test_project_provision.py` fail.
- Bare `pytest`: `10448 passed, 199 skipped`, none failed, at `553dc3498`, on Python 3.14, the files split over four `pytest` commands run at the same time. After it only one message and its test changed, and two guides; the eight test files that use them passed on Python 3.12 and 3.14. CI ran the whole suite on what was merged, `4f7aac512`, on Python 3.11 and 3.14: passed (run 50431893447).
- The QA plan by hand: every scenario passed.

## What the plan or the spec got wrong

- Nothing.

## Autonomous decisions

- **Moving the item out of `request`.** Brian, on 2026-12-18: "Work autonomously on the backlog".
