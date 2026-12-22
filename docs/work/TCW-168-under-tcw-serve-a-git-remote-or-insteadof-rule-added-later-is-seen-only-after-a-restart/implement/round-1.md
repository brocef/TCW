# Implement round 1 — A running server sees a changed git remote

## What was done

On the branch `auto/fixes`, together with the other items of the run.

- `tcw/store/project.py` keeps which checkout a folder is in for the life of the process, as before. The remotes and `insteadOf` rules are read once for each command or request.

## Test result

`python scripts/run_tests.py` on the final commit d06118638, on macOS with Python 3.14.6: 11590 passed, 201 skipped, none failed. The rule was broken in a copy of the tree, and `tests/test_worktree_remote_forms.py` failed for it. By hand, with a separate server process: the new code sees the change at the next request, and the code of `main` does not. The results on Windows and in CI are in the review round.

## What the plan or the spec got wrong

Nothing in the design. A guard refuses the word git in the text the first version used as a key, so the key was renamed.

## Records

`web`.

## Rejections answered

None.

## Autonomous decisions

- Moved out of request on Brian's choice of 2026-12-22 for this run, "CI plus small fixes".
- Read again when the file's time changes, or once for each request? The advisors split. Codex preferred each request, the subagent the file's time. Chosen: each request, because it needs no argument about clocks and file systems, and it starts `git` no more often.
