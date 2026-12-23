# Implement round 5

This answers `review/round-4.md`. Written by the lead session.

1. **The folder that the shell is in counts, not only a `cd` in the same command** (`calls.ts`, `commands.ts`). A folder below
   the project's own also counts as another one, since worktrees are often there.
2. The known limit in `round-4.md` is corrected.

## Checks

- `python3 scripts/test_mod.py`: 833 passed. Two breaks of the new code: both noticed. One of them is the break that the
  reviewer found unnoticed.
- The reviewer's own script for the finding, with the real `tcw`, in 2.1.357 and 2.1.299: the footer and the entry give the
  stage in the worktree after the move, after a list soon after it, and after a list more than a minute later.
- The review round gives the result of the whole suite.
