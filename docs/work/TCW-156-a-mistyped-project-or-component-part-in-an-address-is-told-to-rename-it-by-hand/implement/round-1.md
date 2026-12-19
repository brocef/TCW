# Implement round 1 — Refuse a mistyped project or namespace without advice to rename a folder

## What was done

1. `_typed_full_id` in `tcw/ids.py` keeps the plain refusal when the project is a valid ID or the namespace is a known one.
2. Tests, the changelog and the release note.

## Checks

- Against the code before the change, all five cases of the new test in `test_ids.py` fail.
- Bare `pytest`: `10448 passed, 199 skipped`, none failed, at `553dc3498`, on Python 3.14, the files split over four `pytest` commands run at the same time. After it only one message and its test changed, and two guides; the eight test files that use them passed on Python 3.12 and 3.14. CI ran the whole suite on what was merged, `4f7aac512`, on Python 3.11 and 3.14: passed (run 50431893447).
- The QA plan by hand: every scenario passed.

## What the plan or the spec got wrong

- Nothing.

## Autonomous decisions

- **Moving the item out of `request`.** Brian, on 2026-12-18: "Work autonomously on the backlog".
