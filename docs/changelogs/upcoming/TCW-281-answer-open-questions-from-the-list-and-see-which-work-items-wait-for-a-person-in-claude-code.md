## Added

- `/tcw-questions` draws a field under each question (`hooks/mod/answering.tsx`). Typing 1 in the top line puts all unsent answers in the prompt. While the view has the keyboard, no question changes its place and nothing that can be chosen comes or goes above a field, since Claude Code remembers a field by its place. A field that is being typed in is given its earlier text at each drawing, since a new one would take the place of a key pressed just before. A field whose text was cut gets a new key once the keyboard leaves it (`takeCutFields` in `kept.ts`), since Claude Code would else go on showing letters that were not kept.
- An answer is an optional `answer` of its question in the list, with the time of its last change, and `sentAt` or `missed` once a message answered it (`answers.ts`). It is in the question file, whose shape number stays 1. A message answers a question when one of its lines starts with the number and a point. Two copies of a list are joined question by question by these times, so two terminals keep each other's answers. No tool's answer, note or message after a compaction holds an answer.
- `hooks/mod/prompt.ts`: `putInPrompt` is the only function that calls `$.prompt.fill` and `$.prompt.read`. `scripts/test_mod.py` accepts both calls from there alone, and `tests/test_test_mod.py` checks that the mod declares that name once. The text it puts there ends with a line break, so that a second or a held 1 stands on a line of its own and does not change the last answer.

## Changed

- The strip above the prompt is not drawn while `/tcw-questions` is on screen, in any size. Its first row says how many answers were not sent. A closed question whose answer was not sent stays in the strip and the view, and `/tcw-questions back` brings it.
- `/tcw-questions` has no parts and no "whole window" key any more: letters are text in its fields. `hooks/mod/listing.tsx` is gone.

## Fixed

- `SCROLLS_FROM_A_FIELD_SINCE` in `hooks/mod/pane.tsx` is 2.1.337 and not 2.1.334, the first Claude Code in which Page Down scrolls while the keyboard is in a field. `/tcw-browse` named the key in 2.1.334 to 2.1.336, where it does nothing there.
- The size of the question list is counted as Claude Code 2.1.358 counts a value it keeps, with one more character for each object. Without that, a list with many questions and answers near the limit was refused.
