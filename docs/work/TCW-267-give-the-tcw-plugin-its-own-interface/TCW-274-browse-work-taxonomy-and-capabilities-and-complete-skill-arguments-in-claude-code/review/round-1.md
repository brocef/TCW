---
verdict: rejected
judges: 1
---

# Review round 1

A separate reviewer, who did not write the code and could only read it, checked implement round 1 with the feature branch
merged in, at `31be27dee`. The reviewer ran sessions of their own in simulated terminals, with a stand-in for the model. The
lead session checked finding 1 against the code and agrees.

## What implement must do

1. **A second `/tcw-browse` keeps the old search text.** Must change. In a wide window the pane stays open beside the chat.
   After `/tcw-browse`, typing `jira`, Escape and `/tcw-browse taxonomy`, the screen says "Taxonomy 91 of 91" above
   "Find: jira", and the next letters are added to it. Seen in 2.1.357 and 2.1.299 at 160x50. `openBrowse` in
   `hooks/mod/pane.tsx` gives the new list the same field key, `find 0`, and the same text as the old one, so Claude Code
   keeps the field. A counter in a variable of the file is no way out: it starts again after `/reload-plugins`, while the
   pane stays.
2. **A list that arrives late moves the keyboard to another entry.** `readListOf` in `hooks/mod/reading.ts`. With one more
   item above, the keyboard went from TCW-99 to TCW-92, and Enter opened TCW-92.
3. **A title with tabs takes two rows,** and rare Chinese characters from U+20000 on count as one column.
   `linesOf` in `hooks/mod/lists.ts`, `WIDE` in `hooks/mod/texts.ts`.
4. **Records.** `plugin/turn-the-interface-off` does not name the suggestions. Two points under "Open" in implement round 1
   are out of date: the change for Windows is merged in, and Page Up does bring back the title of an opened term in 2.1.299.
5. **What Tab takes.** Decided by the lead session, since the spec leaves it open: suggested items are ordered by priority,
   and within one priority as `tcw work list` has them, as in `/tcw-browse`. It needs a sentence in the spec and the guide.
6. **Five breaks on purpose have no result.** They were still waiting when the round was written, which says that all 57 were
   run again: two in `turns.ts`, two in `browse.tsx`, one in `lists.ts`.

## Checks

- The five Python test files that the item changes: 187 passed. `tcw validate`: 0 errors, 0 warnings. Both by the reviewer.
- `scripts/test_mod.py` and the whole suite were not run on the merged code. The next review needs both.

## Criteria

All 16 are met, but for finding 1, which is on a second opening of a list (criterion 2). Seen in the reviewer's own sessions:
1 to 4, 7, 8, 10, 12, 13, 14, and the Feature in 5. By tests: 6, 16, and the partial term in 5. By code and tests, without
repeating the measurements of the implement round: 9 and 11. By reading: 15.

## Tried without a fault

`/reload-plugins` during a first read, `/clear` during a read, `b` while a term is read, letters and Enter with 0 to 200 ms
between them, output of `tcw` that is no JSON, and Chinese, Japanese, right-to-left and quoted text in titles. No new code or
test compares file paths in a way that would fail on Windows, by reading only.

## Not tried

2.1.325 by the reviewer, VS Code, the desktop app, Windows and a real model.
