---
verdict: rejected
judges: 1
---

# Review round 1

A separate reviewer, who did not write the code and changed nothing, checked implement round 1 at `e962b4cc4`, with sessions
of their own in simulated terminals and a stand-in for the model (Claude Code 2.1.358), and ended with NOT DONE. The lead
session then read the code at each place that the findings name and decided on each one.

## What implement must do

1. **An answer is kept although its option now says something else.** Must change; it stops the merge. `opened`
   (`hooks/mod/choices.ts`) compares the option's ID only. In a session, `keep`, "Leave it as it is", was picked for two items.
   The project's configuration then gave `keep` the label "Close it as not wanted" with another instruction, Claude asked again, and 1
   wrote that new answer for both. Keep an answer only when the whole option is the same as the one that was picked. Correct
   spec rule 1, the guide, the capability `plugin/answer-a-choice` and the changelog, where they name only the note and
   whether the option is there.
2. **In the permission mode "dontAsk" commands are held for up to 8 seconds each, and nobody is ever asked.** Must change.
   `holdQuestions` (`hooks/mod/holding.ts`) treats only "auto" apart. Hold nothing in that mode, and name it in rule 5 and the guide.
3. **In auto mode a question that a setting of Claude Code asks for is not held.** Must change. `isForPerson` knows `rule`,
   `hook` and `plugin`, but not `setting`, which Claude Code gives with `permissions.blockReadsOutsideWorkingDirectories`.
   Add it, with a test and a session, since the reviewer did not try this fix. Look in Claude Code's published types whether
   `ceiling` is such a case too, and say what was found. Correct rule 5, the guide and the changelog.
4. **"You changed an answer since" although nobody did,** when only the names of the items changed, as after resuming. Must
   change. Keep whether an answer was changed since the text was put in the prompt. An answer dropped by point 1 or by a
   new note counts as changed. One care that the reviewer's trial does not take: a change made while the text is still on its way
   to the prompt must not be forgotten when it arrives. The limit in implement round 1 then goes.
5. **In a narrow pane an item without a ticket key shows neither its note nor its title.** Should change, if it stays a small
   change: at 45 columns the short name fills the line. Cut the name further there, so that the start of the note is seen. At
   80 columns the line must stay as it is. If it takes more than a few lines of code, name it as a limit instead.
6. **A backslash at the end of a line inside double quotes stays in the note,** where the shell removes both
   (`readQuoted` in `hooks/mod/commands.ts`). Should change; it is one case more in that function.

## Accepted as limits, to be named in the spec and the round

- **A choice in a line that fails afterwards is passed over,** as in `tcw work choice … ; ls nothing`, and the choice before it stays on
  offer. The proposed mend, to read the choice again after a failed line too, is rejected: in `pytest && tcw work choice …` with
  a failing `pytest` no choice was asked, and the person would be told of one. The list shows its own question, so the
  person can see which choice it is.
- **Rarer differences in reading a command:** `\n` outside quotes stays `\n` (on purpose, for folders on Windows), `A=~/x` is not
  marked as changed by the shell, a space that does not break splits a word outside quotes, and a choice inside a function or a loop that never runs is
  noticed. In no case that the reviewer tried does another existing item get named.

## Criteria

| Criterion       | Result  | Evidence                                                                                |
| --------------- | ------- | --------------------------------------------------------------------------------------- |
| 1 to 3, 5 to 10 | met     | The reviewer, by reading code and tests and by the recorded output of implement round 1 |
| 4               | met     | As written. Point 1 is a case that it does not name: add it                             |
| 11              | not met | Point 3                                                                                 |

The records in `capabilities.yaml` are there. `plugin/answer-a-choice` says more than the code does, by point 1.

## Checks

On `e962b4cc4`, by the lead session: the whole suite, 11927 passed and 201 skipped; `scripts/test_mod.py`, 1404 passed;
`tcw validate`, 0 errors and 0 warnings; each with exit code 0. The next review needs all of them on the final code.

## Not tried

A real model, the desktop app, VS Code, Windows, Linux and the mouse. By the reviewer also not: `/clear`, `/compact` and
resuming in sessions, versions other than 2.1.358, and the mode "bypassPermissions".
