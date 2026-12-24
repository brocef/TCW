# Implement round 1

The work is on branch `tcw-281-answers`, in the worktree `.worktrees/tcw-281-answers`. It is not merged or pushed. This
is the first round, so it answers no rejection. The lead session moves the item by hand. "Newest" is Claude Code 2.1.358.

## Open

- **Not tried:** a real model, the desktop app, VS Code, Windows and Linux. No program with a window was used.
- **The code of steps 6 and 7 was written before its tests,** against the plan. The new tests were then run on the code
  of before: 52 failed and 108 passed, because the fields and rows they look for were not there. Four new tests passed there
  too: all backgrounds in the desktop app, coming back within 50 milliseconds, a drawing without the keyboard that
  writes nothing, and an item that asks for no number of rows. Only the breaks on purpose show that they can fail. Tests
  added later for faults found in sessions did fail first, but for the one on a long answer drawn as one row, whose rule was
  broken afterwards.
- **In a box above the prompt, `/tcw-browse` shows the line that names the keys of an entry only at the end of the list.**
  With 28 items at 200x50 it is out of sight. That was so before this item (tried with its first commit) and is not
  changed here.

## What was done, by plan step

- Steps 1 to 5: done by the session before; `handoff-20261224T034219Z.md` describes them.
- Steps 6 and 7: **The view and the strip** (`82f0d1083`), in one commit, since each asks the other what is on screen.
  Before it, a fault of step 2 that a session showed: **the size of the list** is counted as the newest version does
  (`877e423a6`).
- Step 8: **Real sessions**, below. They led to several rules in `82f0d1083`, and to `6f22aa1ce`: a long answer is shown whole.
- Step 9: **Records** (`1085f769b`): `plugin/answer-questions-from-the-list` is new, `plugin/keep-open-questions-in-view`
  and the Feature `claude-code-interface` changed, as `capabilities.yaml` declares.
- Step 10: **Documentation** (`1085f769b`): the guide `docs/guide/ai-harness.md` with its test, the description of the setting
  `questions`, and one file each for the changelog and the release notes. No other entry of `tcw work docs` fired.
- Step 11: this round. `8e1e55079` closes gaps in the tests that the breaks showed.

## Test results

On `56c3e190f`, the last commit before this round, which changes only this file:

- `python scripts/test_mod.py`: validation passed, 1179 tests passed, exit code 0.
- `python scripts/run_tests.py -j 4`: 11914 passed, 201 skipped in 380 s, exit code 0. The run before it had one failure: the guide's list
  of contents did not name two new headings (`56c3e190f`).
- `tcw validate`: 0 errors, 0 warnings, exit code 0. Prettier: no file to change, exit code 0.

**Breaks on purpose:** 118 different ones of steps 6 and 7, each in a copy of `82f0d1083`. Those whose tests or
code changed later were run again. A test noticed all but these nine:

| Break                                                                               | Why no test notices                                                                                                         |
| ----------------------------------------------------------------------------------- | --------------------------------------------------------------------------------------------------------------------------- |
| A timer for the usual order starts at each drawing without the keyboard              | It compares again and writes nothing                                                                                        |
| A message always writes the view's state                                             | It writes the same values                                                                                                   |
| The keyboard of a list is followed in every view                                     | Nothing in other views reads it                                                                                             |
| "On screen" without asking whether the pane is open                                  | Claude Code's own list of panes says the same                                                                                |
| What a person typed counts as typed for every question, or is never forgotten (two)  | Only another terminal's answer with the very same text could show it                                                        |
| 1 typed twice at once puts the answers in twice                                      | A test cannot hold up the first one. In sessions two keys at once left one copy                                             |
| Typing does not bring the question back into view                                    | A test cannot see `$.ui.scroll`. Seen in sessions                                                                           |
| Closing the view keeps nothing                                                       | A test cannot raise the event. Seen in sessions with Escape                                                                 |

## Real sessions

Simulated terminals on macOS, a local stand-in for the model, and clean settings in a temporary folder. The view was run
on the code of `6f22aa1ce` with lines for a log added. "Three sizes" and "old" are as in the spec; 112x45 beside the chat was added.

| Criterion | Result                                                                                                                                                                                                                                                                                             |
| --------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| 1, 2      | Met in the three sizes, the old versions, and 2.1.336 and 2.1.337 at 80x24 in both displays. In sessions 1.1 was changed and 1.3 emptied; Enter passed over 1.2.                                                                                                                                      |
| 3         | Met in the same set-ups. In a field, Page Down scrolls in 2.1.337 and the newest, and does nothing in 2.1.336 and before, where the row at the top does it.                                                                                                                                         |
| 4         | Met in the three sizes, the old versions, 2.1.336 and 2.1.337.                                                                                                                                                                                                                                     |
| 5         | Met; see the lists below.                                                                                                                                                                                                                                                                          |
| 6         | Met in the box at 200x50, beside the chat and in the whole window. In the old versions: Escape, `/exit`, `/clear` with `back`, and the kill.                                                                                                                                                        |
| 7         | Met in the three sizes and the old versions. In the six rows of the old fullscreen display, the closed question's field is out of sight at first.                                                                                                                                                   |
| 8         | Met beside the chat, where the view stays open. The parts in `prompt.test.ts` hold for all sizes.                                                                                                                                                                                                  |
| 9         | Met in the three sizes and the old versions.                                                                                                                                                                                                                                                       |
| 10        | Met in the three sizes. In the old versions the permission question takes the keyboard from the view, so 1 goes to that question.                                                                                                                                                                   |
| 11        | Met in the three sizes. All messages of the request were the same as for text typed by hand, but for IDs and times.                                                                                                                                                                                 |
| 12, 13    | Met in the three sizes and the old versions, with a hook that refuses a message.                                                                                                                                                                                                                   |
| 14        | The pasted answers: met in sessions, but see the limits. The rest by tests.                                                                                                                                                                                                                        |
| 15, 17    | Met in the three sizes.                                                                                                                                                                                                                                                                            |
| 16        | Met: `scripts/test_mod.py`. Nothing under `skills/` or `tcw/` changed, nor any text for Claude.                                                                                                                                                                                                    |
| 18        | Met in the box and beside the chat.                                                                                                                                                                                                                                                                |
| 19        | Met in the three sizes, with both orders of closing, sending in one, and going back. The file that cannot be written, and the 21 later closings: by tests.                                                                                                                                            |
| 20        | By tests.                                                                                                                                                                                                                                                                                          |
| 21        | By `tests/test_plugin_manifests.py`.                                                                                                                                                                                                                                                               |

- **The other places:** `/tcw-work-item`, `/tcw-progress` and `/tcw-browse` opened and followed the keyboard; an item was opened
  from the questions, and `b` came back to a field. In the three sizes.
- **The long lists,** each at 80x24 in both displays, in the newest, 2.1.299 and 2.1.325. Each was drawn whole, 40 letters
  typed at once were all kept, and the last question was reached and answered:

    | Questions                                    | Characters in all, as counted | Answered and not closed |
    | -------------------------------------------- | ----------------------------- | ----------------------- |
    | 900 short ones                               | 99,379                        | 876                     |
    | 300 of 220 letters                           | 99,367                        | 298                     |
    | 450 of 111 letters (120 pass the limit)      | 99,361                        | 434                     |
    | 160, and 8,000 characters typed in others    | 99,275                        | exactly 100             |
    | 160 long ones                                | 99,383                        | 30                      |
    | 42 with long backgrounds                     | 98,346                        | 5                       |

    The others had given up their marks to stay within 99,500.

## What the spec and the plan got wrong

The spec's notes and the plan's "What the building changed" have the details:

- The newest version counts one more for each object in what it keeps. A list with some 900 answered questions was refused
  without a word.
- A field that was drawn with its new text could lose a key. It gets its earlier text while the person types in it.
- A long answer was drawn as one row that ended in "…", also while it was typed, from 2.1.337 on.
- Claude Code does not tell the mod that it closed the view itself, so the strip stayed away.
- One wait of 30 milliseconds after a move was too short to bring the question into view.

## Limits

- When two terminals' answers together would pass 99,500 characters, a terminal leaves the other's out.
- An answer to a question that only one terminal's list has is lost when that terminal ends, if a message was sent in the
  other. The guide says to answer in one.
- A letter typed in a question and deleted again, within a second in which Claude adds a question, can take another terminal's
  answer to that question out of the file. The other terminal still has it.
- In a constructed list of 1,880 very short questions with 156 joined answers, closing all of those gave 100,886 characters,
  more than Claude Code keeps. The session before found that with the functions alone, and nothing was built for it.
- In fullscreen display mode at 80x24, the old versions show six rows. The field of a question with a long text can be
  outside them; it takes the answer all the same.
- An answer near 8,000 characters leaves rows of its text at the bottom of the list in 2.1.299 and 2.1.325, over what stands
  there. It can hide the line that says it was cut.
- A field without the keyboard shows one row of its answer.
- With a permission question on screen in the old versions, 1 answers that question and not the view.
