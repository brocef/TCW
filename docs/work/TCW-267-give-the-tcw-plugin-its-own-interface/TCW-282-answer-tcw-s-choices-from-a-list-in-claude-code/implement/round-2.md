# Implement round 2

This round answers `review/round-1.md`, which rejected round 1. The work is on branch `tcw-282-choices`, in the worktree `.worktrees/tcw-282-choices`. Nothing is merged or pushed, the item was not moved, and nothing was written to its ticket. "Newest" is Claude Code 2.1.358.

## The points of the review

1. **An answer is kept although its option says something else now: mended.** `opened` in `choices.ts` keeps an answer only when the whole option that was picked is the same: label, description, instruction, and whether it is the project's own. Spec rule 1 and criterion 4, the plan, the guide, `plugin/answer-a-choice` and the changelog say so now.
2. **Commands held in the mode "dontAsk": mended.** `holdQuestions` holds nothing there. **A limit remains:** 2.1.299 and 2.1.325 do not tell the mod the mode, so there the commands of one turn can still be held for up to 8 seconds together. The guide and the spec name it.
3. **In auto mode, a question that a setting asks for: mended.** A decision that names a `setting` is held. **`ceiling` is not counted.** The types that Claude Code 2.1.358 publishes call it "the most permissive verdict the organization lets the model's call of an MCP tool reach". They also say that an "ask" goes to "the mode's decider (the dialog, the auto-mode classifier, a headless host)", and only for a mod's or a hook's "ask" that a person answers it. So they do not say that a person is asked because of a ceiling, and rule 5 holds only what a person is surely asked. The spec names it as a limit.
4. **"You changed an answer since" although nobody did: mended.** The kept value has `isChanged`, set when an answer is changed or taken away, also by point 1 or a new note. When the text has arrived in the prompt, it is set anew by comparing the message of that moment with the text, so a change made meanwhile is not forgotten. The limit that round 1 named for this is gone.
5. **A narrow pane shows no note: mended.** Where the note or the title follows it, the short name takes at most two fifths of the line. From a pane of 72 columns on nothing changes, and a ticket key is never cut for it. At 45 columns only the first few characters of the note are seen, such as "Discard…" or "Tag: a …".
6. **A backslash at the end of a line inside double quotes: mended** in `readQuoted`.

The two limits that the review accepted, a choice in a line that fails afterwards and the rarer differences in reading a command, are in the spec's rule 1. The guide says that a choice is passed over when its command ended with an error.

## Test results

On `8e585fdbf`, the last commit before this round, which adds only this file:

- `python scripts/test_mod.py`: validation passed, 1415 tests passed, exit code 0.
- `python scripts/run_tests.py -j 4`: 11927 passed, 201 skipped in 423 s, exit code 0.
- `tcw validate`: 0 errors, 0 warnings, exit code 0.
- Prettier on each file that this round changed, apart from the Python test: no difference.

**The tests came first.** Nine of the new or changed tests of the mod failed before the change, each for the fault it names. The test for a change made while the text is on its way passed before, since any text that differed was called changed then. It fails when the mark is only taken away on arrival. The two tests of the guide failed against the guide of before.

One test was wrong when it was committed in `988c68c63`: it expected one letter less in a line with a long ticket key. The next full check showed it, and `972494e0b` corrects the test and not the code.

**Breaks on purpose:** 17, one at a time, each in a copy. 15 were noticed at once. Two were noticed only after a test was added in `8e585fdbf`: an answer that is changed back to the one in the prompt, and the last page without any answer while the keyboard is in the prompt.

## Real sessions

Simulated terminals on macOS, with a local stand-in for the model and clean settings. The code of the mod in them is that of `8e585fdbf`; the commits after the sessions changed only tests and documents.

| Point | Where                                                        | What was seen                                                                                                                                                                                                                                             |
| ----- | ------------------------------------------------------------ | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| 1     | newest and 2.1.299, 80x24                                    | Two items answered with `keep`. The project then gave `keep` another label and instruction, and Claude asked again. The list opened at the first item, with "none", and 1 put nothing in the prompt.                                                      |
| 2     | newest, 160x50, `/tcw-browse` beside the chat                | In "dontAsk", with Page Down every 0.4 seconds, three commands of one turn were refused by Claude Code with no wait between them; the review measured 8.0 seconds for each. In the mode "default" the question came, as before.                           |
| 3     | newest, 160x50, `/tcw-browse` beside the chat                | In auto mode with `permissions.blockReadsOutsideWorkingDirectories`, with Page Down every 0.3 seconds, the question on a `cat` of a file outside the folder came after 8.1 seconds, and named the setting. The review measured 0.1 seconds.               |
| 4     | newest, 80x24, with a `tcw` that prints ticket keys          | Answers put in the prompt with keys and sent, then `--continue` while the list of items could not be read. The last page said "If it is still there, Enter sends it.", and after one answer was changed "You changed an answer since."                    |
| 5     | newest and 2.1.299, 45x24 and 80x24                          | At 45 columns `4 of 4, item-numbe…, Discard…: none`, in both versions. At 80x24 the screens for the four items, the last page and the message were the same as with the code of round 1, in the newest.                                                   |
| All   | newest at 80x24, 2.1.299 at 80x24 in fullscreen display mode | The whole way of 12 items: going back, a changed answer, the explanation, closing and opening again. Enter 40 times, and Enter held with a first pause of 0.25, 0.5 and 1 second, sent nothing. 1 put the message in the prompt, and Enter sent it whole. |

Point 6 was tried in the tests only.

## What the spec and the plan got wrong

- Spec rule 1 kept an answer when an option with the same ID was there. Rule 5 did not know the mode "dontAsk" or questions of a setting. Both have a dated note.
- The plan took a text that differs for an answer that was changed. Its section "After review round 1" says how it is built now.

## Documentation

Changed: `docs/guide/ai-harness.md`, the capability `plugin/answer-a-choice`, this item's file for the changelog, the spec and the plan, and `tests/test_plugin_manifests.py`, which asks the guide for the new facts. This item's release note stays as it is: no sentence in it is wrong. No other entry of `tcw work docs` fired.

## Limits

Those of round 1 hold, apart from the one that point 4 removed, with the ones named above.

## Not tried

- A real model, the desktop app, VS Code, Windows, Linux and the mouse.
- A tool with a ceiling, since that needs an organization's settings.
- Points 2 and 3 in other versions than the newest, point 4 in others, and a subagent with a permission mode of its own.
- A change made while the text is on its way, in a session. The test puts the change in place by itself, and not by a key.
