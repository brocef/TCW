# Implement round 1 — The web app names files from the project's folder

## What was done

On the branch `auto/fixes`, together with the other items of the run.

- `showing_from` in `tcw/output.py` sets, for one thread, the folder that paths are shown from. `tcw serve` uses it for each request.
- A server started in a folder inside the project says on standard error where paths are shown from.
- After the two reviews: the warnings about a saved object name their files the same way, also inside a YAML error's text. Only a path that starts with the project's folder is shortened. `_located` moved from `tcw/cli.py` to `tcw/findings.py`, for both to use.

## Test result

`python scripts/run_tests.py` on the final commit d06118638, on macOS with Python 3.14.6: 11590 passed, 201 skipped, none failed. The rule was broken in a copy of the tree, and `tests/serve/test_shown_paths.py` failed for it. The results on Windows and in CI are in the review round.

## What the plan or the spec got wrong

Criterion 1 says that the answer holds no absolute path. As first built, that held for a refused save and not for the warnings of a successful one. An item's own `path` property is a full path on purpose, so the criterion is about messages. One of the new tests waited for ever when its line did not come; it now fails.

## Records

`web`.

## Rejections answered

None.

## Autonomous decisions

- Moved out of request on Brian's choice of 2026-12-22 for this run, "CI plus small fixes".
- Which folder? Both advisors (Codex, and a Plan subagent; both read-only) agreed with the leaning: the served project's, because a browser has no current folder.
