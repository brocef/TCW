# Implement round 4

Four small points of the second review, which found nothing that must change. The review looked at `79d244e65`. Written by
the lead session.

1. **The question file could end with an older list.** `ask` in `hooks/mod/asking.ts` waited for the stored counts before
   it wrote the file. When another call changed the list in that time, the older list was written last. It mattered only
   when the session was then killed before its next message. The file is now written first. New test: "a question closed
   meanwhile is closed in the file". It failed before the change, with the closed question still open in the file.
2. **A background session that was killed is not offered,** because `claude agents --json` still lists it. The behaviour
   stays, since Claude Code treats such a session as one that can go on. The guide, rule 11 and the capability now say so.
3. **The clock.** Rule 11 said that setting the clock back hides no session's questions. That holds for a session that
   ended, not for one that was killed. The sentence is corrected.
4. **Group titles are marked.** The answer "There is no group 7" printed titles, which agents write, as plain text. Each
   now has a line of its own that starts with ">". The changed test failed first.

The branch was merged with `main` (TCW-273, and TCW-272's spec) before the review.

## Left as it is

- After `/branch`, a new session is offered the first conversation's questions while the branch still has them.
- Questions that were brought back, and then lost by going back in the conversation, are not offered again after `/clear`.
  They are there when the first session is resumed.

## Checks

- `python3 scripts/test_mod.py`: 525 passed, 0 failed.
- `tcw validate`: 0 errors.
- The whole suite, on the merged branch before these four changes: 11876 passed, 201 skipped. The review round gives the
  result after them.

## Added after the review, 2026-12-23

The requester used `/tcw-questions` and could not tell how to answer, or what the line about the keyboard meant. The list now
says "To answer, type its number and your answer in the prompt, such as: 1.1. Yes", with the number of the first question
that waits. The keyboard line is reworded, for items too, and the guide says the same. One new test and one changed, both
seen to fail first. Mod tests: 526 passed. Seen at 80x24 in 2.1.357 and 2.1.299.

The line of keys names "Tab, Enter: open" only when a question leads to a work item, and scrolling only "if there is more".
The first correction above was wrong: Ctrl+X, then X does not close the list while the prompt has the keyboard. It does
after Ctrl+X, then Tab, and the line says so now. Escape closes the list in the small box and in the full window, and the
line says "close" there; beside the chat it goes back to the prompt. Escape is not named for the prompt, because it stops
Claude there while Claude works. All of these keys were pressed in the small box in 2.1.357 and 2.1.299, and beside the
chat in 2.1.357. Mod tests: 528 passed.
