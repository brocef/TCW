# Implement round 1 — Show the path of a mention as the other lines of a rename do

## What was done

1. `mentions` in `tcw/rewrite.py` gives each path with `shown`, as the lines around it do.
2. Tests, the changelog and the release note.

## Checks

- Against the code before the change, one of the tests in `test_rewrite.py` and one in `test_jira_write.py` fail.
- Bare `pytest`: `10448 passed, 199 skipped`, none failed, at `553dc3498`, on Python 3.14, the files split over four `pytest` commands run at the same time. After it only one message and its test changed, and two guides; the eight test files that use them passed on Python 3.12 and 3.14. CI ran the whole suite on what was merged, `4f7aac512`, on Python 3.11 and 3.14: passed (run 50431893447).
- The QA plan by hand: every scenario passed.

## What the plan or the spec got wrong

- The QA plan expected absolute paths with `tcw -C <project>`. `-C` works as if started in that folder, so the paths are relative there too, as the other lines are. From a folder below the project they are absolute.
- Two tests elsewhere expected the absolute path (`tests/work/jira/test_jira_write.py`, `tests/work/test_fs_backend.py`).

## Autonomous decisions

- **Moving the item out of `request`.** Brian, on 2026-12-18: "Work autonomously on the backlog".
