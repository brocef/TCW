# Implement round 1

The work is on branch `tcw-282-choices`, in the worktree `.worktrees/tcw-282-choices`. It is not merged or pushed, the item was not moved, and nothing was written to its ticket. This is the first round, so it answers no rejection. "Newest" is Claude Code 2.1.358, "old" is 2.1.299 and 2.1.325, and "the three versions" are these together.

## Open

- **Not tried:** a real model, the desktop app, VS Code, Windows, Linux, clicks of the mouse on a row, `claude` with a text that it refuses in a session, and turning the setting off in a session while the list is open. The last two are held by tests. Also not tried in a session: a plan to approve while a view is open, and more than two permission questions at once.
- **Decided since the handoff:** the handoff says "no answer yet" on commands that a `PermissionRequest` hook of the user's settings allows. The lead session decided that each may be held for up to 8 seconds. That stays, as a limit that the spec and the guide name.

## What was done, by plan step

- Steps 0 to 3: done by the session before; `handoff-20261224T104433Z.md` describes them.
- Step 4: **the view, the command, the line and the setting** (`6c0d6a1e7`). The tests were written first. 42 of 51 failed, because there was no line, no command and no list. The other nine hold that something does not happen, and passed; their rules were broken afterwards.
- Step 5: **real sessions**, below. They showed one fault, mended with its test in the commit after: beside the chat, the list did not get the keyboard when the pane showed the questions, a list or the items mentioned before.
- After reading the code again, two more faults, each with a test that failed first: the rows above the list were counted too low for a note with long words, so that the last row of the list was below the edge; and after a refusal, with all answers taken away, the page said to type a message that was empty.
- Step 6: **records**: `plugin/answer-a-choice` is new, `plugin/turn-the-interface-off` and the Feature `claude-code-interface` changed, as `capabilities.yaml` declares.
- Step 7: **documentation**: two new sections in `docs/guide/ai-harness.md`, one on the list and one on permission questions, which replaces the sentences of TCW-281 that were wrong since step 0; a sentence each in `docs/guide/configuration.md` and `README.md`; one file each for the release notes and the changelog. No other entry of `tcw work docs` fired.
- Step 8: this round.

## Test results

On `a8942a111`, the last commit before this round, which changes only this file and one number in the plan:

- `scripts/test_mod.py`: validation passed, 1404 tests passed, exit code 0. It lists both calls of the prompt box through `putInPrompt` alone.
- `python scripts/run_tests.py -j 4`: 11927 passed, 201 skipped in 367 s, exit code 0.
- `tcw validate`: 0 errors, 0 warnings, exit code 0. Prettier on every Markdown, JSON and code file that the branch changed, also those that `.prettierignore` leaves out: exit code 0.

**Breaks on purpose:** 84 rules of step 4, one at a time, each in a copy. Two more breaks showed code that nothing needed, and it is gone. Eight were noticed only after a test was added or made better. No test notices these three:

| Break                                                   | Why no test notices                                                                                                                                                   |
| ------------------------------------------------------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| A second 1 is taken while the first is still on its way | A test cannot hold up the first one: tried with a slow stand-in, Claude Code hands on the second 1 only after it. In 24 sessions, 1 twice or held filled the box once |
| A `$.ui.focus` that throws stops the command            | The stand-in can refuse the move, which is tested, but not throw                                                                                                      |
| With `interface` off, the mod registers its listeners   | They do nothing, since the mod does not start. Not a rule of this item                                                                                                |

For steps 0 to 3 the handoff names two more.

## Real sessions

Simulated terminals on macOS, a local stand-in for the model, and clean settings in a temporary folder. The whole way for 12 items was run on the final code, in 80x24 in both displays, 160x50 beside the chat, and in the newest at 160x50 in the default display; also in 2.1.337 at 80x24.

| Criterion | How it was seen                                                                                                                                                                                                                                                                                                                                                                                           |
| --------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| 1         | Met. A project with its own `keep`: four options in TCW's order, only `keep` marked, in all sizes. Also by a test.                                                                                                                                                                                                                                                                                        |
| 2         | By tests: no line, and nothing kept.                                                                                                                                                                                                                                                                                                                                                                      |
| 3         | Met in the newest and 2.1.299, by a `tcw` that writes down its runs. With `choices` or `interface` off, and under `claude -p`, `tcw work choice` ran once, which was Claude's own; with all on, twice. No line and no command then, and `/tcw-work-item` worked with `choices` off. A folder outside TCW: in the newest.                                                                                  |
| 4         | Met in the three versions, for each command of the criterion and four more. The command of a subagent left the last choice as it was. A choice asked while the pane was open left its rows.                                                                                                                                                                                                               |
| 5         | Met in the sizes named above, with the keyboard alone: 12 items, going back, a changed answer, the explanation, closing and opening again, the message, and nothing sent. One item without an answer, and an answer taken away: in the newest and 2.1.299. Twelve options at 80x24: each row reached with "More", and the end of the last instruction with Page Down.                                     |
| 6         | Met. Enter 40 times from the first of 12 items, and held for 4 seconds, in six set-ups: nothing in the prompt, nothing sent. Held on the last page with a first pause of 0.25, 0.5 and 1 second: the same, in eleven. 1 twice, 0.05, 0.15 and 0.3 seconds apart, and held for a second, in the box and beside the chat in the three versions: one copy, whole, and the further 1s on a line of their own. |
| 7         | Met beside the chat in the three versions: "Also, thanks." stayed, and the model got one message with both, without the plugin's name. `/tcw-choices` typed while Claude worked opened the list only after the turn, and a permission question of that turn came first, in the box and beside the chat, in the three versions. The refused text: by tests. The limit is below.                            |
| 8         | Met in the newest and 2.1.333, after `/exit` and `--continue`, a kill, `/compact`, and `/clear` with `/resume`. In 2.1.299 and 2.1.325 nothing is there after resuming, as the spec says. A question list of 89,591 characters was whole beside a choice of 14,691, also after a kill.                                                                                                                    |
| 9         | By a test, with marker words in titles and notes. With ticket keys, from a `tcw` that adds them, the line, the text above it and the message named the keys.                                                                                                                                                                                                                                              |
| 10        | Met: `scripts/test_mod.py` and `tests/test_test_mod.py`, which this item did not change.                                                                                                                                                                                                                                                                                                                  |
| 11        | For the three views of before: the handoff. In `/tcw-choices`, with a background subagent's question, in the box and beside the chat in the three versions: with Enter every 0.5 seconds the question came 1.6 to 1.7 seconds after the last key, and with keys that did not stop 8.0 to 8.1 seconds after it was due. The command did not run.                                                           |

- **Which item is asked about at 80x24:** three items with names of 69 to 71 characters that differ only at the end. In six rows (old, fullscreen display mode) the line is `2 of 3, show-the-prices-of-ever…, Tag: second note: none`. In eleven rows the title and the note stand above it in full.
- **A choice asked again with one note changed:** the list opened at that item, without an answer; the others kept theirs. Newest and 2.1.299.
- **After a pause of more than 1.5 seconds,** Enter in the list and 1 on the last page answered a subagent's permission question with "Yes" and the command ran, in the three versions. That is the limit of rule 1. The answers given before were still there.
- **With Up and Down alone** the question came 1.6 seconds after it was due, as rule 5 says.
- **The dim line** did not reach the model, in the newest and 2.1.299.
- **The other commands:** `/tcw-questions`, `/tcw-work-item`, `/tcw-browse` and `/tcw-progress` opened and took keys, in the newest in the box and beside the chat, in 2.1.299 in the box, and in 2.1.325 in six rows.

## What the spec and the plan got wrong

The plan's "What the building changed" has the details:

- `autoFocus` alone does not give the list the keyboard in every case; see step 5 above.
- On the last page, the line to type in was planned below the counts. In six rows it could be below the edge, out of sight. It comes first where not all fits.
- The table of sentences had none for the case that all answers were taken away after they were put in the prompt.
- The plan's way to count rows was too low for long words.
- Two quick keys could have answered an item that was not on screen yet. A key now counts only for what was drawn.

## Limits

Those that the plan lists under "Limits to name in the round" and the spec's rule 5 all hold. Besides:

- In six rows, the line on a newer choice stands below the list and can be out of sight. The line in the chat at the end of the turn still tells of it.
- After resuming, until TCW's list of items is read, items have no ticket keys. If the answers were put in the prompt with keys, the last page then says for that time that an answer was changed. Where Jira cannot be reached it stays so.
- Beside the chat, `/tcw-work-item` typed while the list for choices is there opens its list of items with the keyboard on "read again". Tab goes on to the list. From `/tcw-questions` the keyboard is not in it either in 2.1.299, with the code of before this item too.
- Claude Code seems to leave out a `cd` into the folder that the session is in already: such a command was read as one without it, and its choice was right.
