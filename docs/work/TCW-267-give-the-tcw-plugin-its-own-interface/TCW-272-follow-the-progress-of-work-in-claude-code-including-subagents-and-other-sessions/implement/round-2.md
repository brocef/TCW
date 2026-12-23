# Implement round 2

This answers `review/round-1.md`, point by point. Written by the lead session. Each fix has a test that failed first.

1. **A printed stage counts only where it is clear that it is this item's** (`moves.ts`). There must be one such line for each
   move, and the item must be able to come there. Otherwise exit code 3 and the list decide, and in doubt nothing is said.
   Rule 4 of the spec has a dated line. The reviewer's sessions with the real `tcw` were run again in 2.1.357 and 2.1.299:
   the footer and the entry gave the item's real stage in every step. After `tcw work advance A | tail -2; ls <folder>` the
   refusal is not said, on purpose.
2. **A stage read by the view no longer outweighs later lists** (`hand.ts`). With Jira's search late, the old stage can come
   back in the footer until the next list.
3. **A move that printed nothing** is no longer called "not moved" when the list still gives the old stage.
4. **"Enter: open"** is not offered in `/tcw-progress` for an item with only a parent or children (`pane.tsx`).
5. **Texts:** the setting says that the entry is a file in the Claude Code folder, and holds the session's ID and a time. The
   guide names the session's ID, and says what a subagent's move does.
6. **The entry says that a blocker is finished** as soon as it was read so (`hand.ts`).
7. **`corrected.clear()`** has a test.

## Checks

- `python3 scripts/test_mod.py`: 816 passed, 0 failed. `tcw validate`: 0 errors.
- Ten breaks of the new code, each in a copy. Two were not noticed at first and got tests. All ten are noticed now.
- The whole suite before these changes: 11885 passed, 201 skipped. The review round gives the result after them.
