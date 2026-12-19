# Implement round 1 — Do not pass over a closed folder inside a store when converting, moving or removing records

## What was done

1. `Walk.closed` and `Walk.unread` in `tcw/object_folders.py` list the folders that may not be read; `shape_problems` and `removal_blockers` report them.
2. `convert-records` (`tcw/convert_records.py`), moves and renames (`tcw/rewrite.py`), `rm` and `reset` (`tcw/store/fs.py`) refuse beside one.
3. `tcw/validate.py` says once why a closed taxonomy cannot be read, and leaves the files in a closed folder to the line about the folder.
4. The seven records that `capabilities.yaml` names, and the guide `docs/guide/linking-and-validation.md`.
5. Tests, the changelog and the release note.

## Checks

- Against the code before the change, all 18 cases that `tests/test_closed_folders.py` had at first fail, and against the code the review rejected, 21 of the 42 it then had do.
- Bare `pytest`: `10448 passed, 199 skipped`, none failed, at `553dc3498`, on Python 3.14, the files split over four `pytest` commands run at the same time. After it only one message and its test changed, and two guides; the eight test files that use them passed on Python 3.12 and 3.14. CI ran the whole suite on what was merged, `4f7aac512`, on Python 3.11 and 3.14: passed (run 50431893447).
- The QA plan by hand: every scenario passed.

## What the plan or the spec got wrong

- In a folder that may be listed and not entered (mode 444), `tcw validate` also reported each record's files as "not a regular file". The scan now leaves those to the line about the folder.
- The first design let the walk go into a closed folder and left each caller to sort out what came of it. The walk now stops there.
- The spec left out what the review then found: a store closed whole, which a rename passed over, leaving a broken reference; a closed `resources/` or stage folder, which no command mentioned; and `tcw capabilities reset`, which called a closed folder nested. The spec has them now.
- A second review found the same failure one step further: a store in a checkout of its declared repository, a folder deeper in `resources/` or a stage folder, and `tcw work tickets adopt`, which the new walk had made blind to a folder of mode 444. The spec has these too.
- On Python 3.12 an object with a `resources/` that lists its names and lets none be read stopped `tcw validate` and `tcw taxonomy show`. A test of the review's findings showed it.

## Autonomous decisions

- **Moving the item out of `request`.** Brian, on 2026-12-18: "Work autonomously on the backlog".
- **A folder closed on purpose stops every rename in these stores** until it is opened. Passing over it could leave an old identifier behind without a word.
- **What the reviews found was taken into this item**, not filed, since each was the failure the item is about.
