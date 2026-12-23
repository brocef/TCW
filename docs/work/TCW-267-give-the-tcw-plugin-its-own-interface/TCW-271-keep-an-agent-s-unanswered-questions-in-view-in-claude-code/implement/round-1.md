# Implement round 1

The work is on branch `tcw-271-questions`, in the worktree `.worktrees/tcw-271-questions`. It
is not merged or pushed. This is the first round, so it answers no rejection. An early review of the
code found faults before the round was handed in; [what it found](#what-an-early-review-found) says
what was done about each.

After that review the requester approved an addition, the question file and bringing questions
back (rules 10 and 11). It is in this round too: [the question file](#the-question-file).

## Open

- **Criterion 16 is not met yet.** Nothing has been measured. `evals/prose_questions.py` is
  ready for it, and the lead session does it. The round is not to be accepted before that.
- **No review yet** has looked at the question file.
- **Not tried at all:** a real model with the final wording of the tools and the section, the
  desktop app, VS Code, Windows, and teammates in terminal windows of their own.

## What was done, by plan step

- Step 1: **What each Claude Code version does:** the table below. The spec was corrected where the
  plan found it wrong (`50f09b6f2`), and names the versions (`dca4b949c`).
- Step 2: **The list and its numbers** (`aecbe88b3`): `numbers.ts` and `questions.ts`.
- Step 3: **The two tools and the setting** (`db4940ada`): `guidance.ts` and `asking.ts`. A fault
  found by breaking the code on purpose: two agents asking at once could save the lower
  count last (`711c9838d`).
- Step 4 and 5: **The note, and the message after compaction** (`35abb005e`): `notes.ts`. One commit
  for both steps, not two as planned, since they share a file and its tests.
- Step 6: **The strip** (`bbe6f1f48`): `strip.tsx`.
- Step 7: **The command and the pane** (`08db0450c`).
- Step 8: **The script for the measurement** (`6213b91d5`, `9780546c5`).
- Step 9: **Real sessions:** below. They led to two fixes: at 40 columns the first row cut the last
  letters of the command (`d7de91d1d`), and TCW-270's pane said that Ctrl+X then X closes it
  when the keyboard is elsewhere, which it does not (`15d911c2f`).
- Step 10: **Records** (`3d6cd1de2`): the term `open-question`, the capability
  `plugin/keep-open-questions-in-view`, Supported, and changes to `claude-code-interface` and
  `plugin/turn-the-interface-off`.
- Step 11: **Documentation** (`b8f68ad65`): below.
- Steps 13 to 16: **The question file, the row and the command** (`82ed5a6e0`, `03905c045`):
  `saved.ts`, and `kept.ts` taken out of `asking.ts`. One commit for steps 13 to 15, not three, since
  the parts cannot be tried in a session without each other.
- Step 17: **Its records and documentation** (`ad8013e85`).

## Test results

On the final code:

- `python scripts/run_tests.py -j 8`: 11719 passed, 201 skipped in 420 s, before the last changes to documents.
- `python3 scripts/test_mod.py`: validation passed, 418 passed, 0 failed.
- `tcw validate`: 0 errors. Prettier: no file to change.

Tests were written first and seen to fail, except the strip's, which were written with its code.
About 30 breaks were made on purpose. Three were not noticed at first and got tests. Two more are
not noticed because another line does the same. After the review another 56 were made, the review's
own among them. Two are still not noticed, because the mod's tests cannot raise or see what they
touch: what happens when the pane closes, and removing a tool at `/clear`. Both were seen in real
sessions.

**For the question file** the tests were written before the code, and seen to fail because it was not
there. Then 65 breaks were made on purpose. At first 20 were not noticed. Those showed code that was
not needed, which was removed, or a test that was missing, which was added. One is still not noticed,
because the mod's tests cannot change a setting in a running session: writing to the file when the
session ends after the list was turned off in it. That was seen in real sessions.

## What each Claude Code version does

Seen with a throwaway mod and a stand-in for the model.

| What                                                     | 2.1.299          | 2.1.325          | 2.1.356 |
| -------------------------------------------------------- | ---------------- | ---------------- | ------- |
| Tools registered, answered at `tool.call`, agents named  | yes              | yes              | yes     |
| The section, and telling a teammate apart                | yes              | yes              | yes     |
| The note, idle and during a turn                         | yes              | yes              | yes     |
| `$.store`, the strip's limits, hearing the pane close    | yes              | yes              | yes     |
| Claude Code's copy after `--continue` and `/resume`      | **no**           | **no**           | yes     |
| The list as it was, after going back in the conversation | **no**           | **no**           | yes     |
| The message after `/compact`                             | **no**           | **no**           | yes     |
| The message after a compaction in the middle of a turn   | one request late | one request late | yes     |

- **Claude Code's copy of the list on resuming** was also lost in 2.1.314, 2.1.328, 2.1.330 and 2.1.332, and kept in
  2.1.333, 2.1.334, 2.1.336 and 2.1.337. The question file now gives the list back in all of them.
- **Deleting a file** works from 2.1.333 on, and not in 2.1.332 or the six older versions tried.
- **A mod's new files** are the person's alone from 2.1.325 on. In 2.1.299, 2.1.306 and 2.1.314
  others can read them (644, in a folder with 755).
- **The message after `/compact`** was also lost in 2.1.314, and arrived in 2.1.328, 2.1.333
  and 2.1.337.
- **A delay would work, and was left out by decision.** Added 0.3 seconds after the compaction,
  the message arrived in all seven versions tried, 2.1.299 included. It was not built because
  those versions are superseded, the list stays on screen, and the note and both tools still
  give the agent the numbers.

## Criteria

"Real" is a session of the finished mod in a simulated terminal, with a stand-in for the model
and for `tcw`: in all three versions, or in 2.1.356 where marked "newest". The sessions for 1, 2,
5, 8 and 13 ran before the two small fixes of step 9, which touch only a row's text and a hint.
After the review, those for 1, 7, 8 and 11 were run again on the final code.

| #   | Holds | How it was seen                                                                                           |
| --- | ----- | --------------------------------------------------------------------------------------------------------- |
| 1   | yes   | Real, newest, each of the four cases; and tests                                                           |
| 2   | yes   | Real, newest: three modes, "ask" rules, a deny rule for each tool                                         |
| 3   | yes   | Real: compaction, going back, and going back then restarting. Tests for the rest                          |
| 4   | yes   | Real: six numbers, names, `asked_by`, an agent without the tools, a teammate                              |
| 5   | yes   | Real: one note, idle and during a turn. Tests for each example text                                       |
| 6   | yes   | Tests                                                                                                     |
| 7   | yes   | Real: every size, in and out of fullscreen display mode, and 2 open with 5 assumed                        |
| 8   | yes   | Real: all twelve questions read to the end by keyboard at both sizes, then typing in the prompt           |
| 9   | yes   | Real, newest for resuming both ways; `/clear` in all three                                                |
| 10  | yes   | Real, newest: one message, both questions in it, nothing on screen                                        |
| 11  | yes   | Real in 2.1.299 and 2.1.325; a test that the guide names 2.1.333 and 2.1.328                              |
| 12  | yes   | Tests                                                                                                     |
| 13  | yes   | Real, newest: one write for a turn with two calls of each tool, none for a turn without a change          |
| 14  | yes   | `scripts/test_mod.py` and `tests/test_plugin_manifests.py`                                                |
| 15  | yes   | `guidance.test.ts`: 3,381 characters. `tests/test_plugin_manifests.py` for the setting and guide          |
| 16  | no    | Open, see above                                                                                           |
| 17  | yes   | Real, all three; also 2.1.314, 2.1.332, 2.1.333 and 2.1.337. Before a message, strip and pane             |
| 18  | yes   | Real, the same seven, and outside fullscreen display mode in the three                                    |
| 19  | yes   | Real, all three, also in 40 columns, outside fullscreen display mode, and after closing the window. Tests |
| 20  | yes   | Real, all three: numbers kept, a new group, and one note after closing and resuming. Tests for the rest   |
| 21  | yes   | Real, newest: closed and killed, each with and without another message                                    |
| 22  | yes   | Real, newest: a copy, and two terminals                                                                   |
| 23  | yes   | Real, all three: a file in the folder's place, and a folder that cannot be written. Tests for the rest    |
| 24  | yes   | Real, all three: 31 and 29 days, also with `questions` off; mode 700. `interface` off: a test             |
| 25  | yes   | `tests/test_plugin_manifests.py`                                                                          |

**`/clear` and `/resume` inside a running session,** in all three versions, each with the pane open
and followed by a question, a note and the strip: no count, list or note carried over. A new
conversation started at 1.1. The resumed one never gave a number again, also where its list was
lost.

**Two copies of Claude Code on one resumed session** (newest) read and write the same stored counts.
Asking one after the other, they gave 2.1 and 3.1. Asking at the same moment, both gave 4.1, each
in its own conversation. Within one conversation no number was given twice, so nothing was
changed. When the session was resumed afterwards, it had the list of the copy that wrote last,
without the other's questions, and the next number was one that neither had used.

## The question file

What was settled while building it, and why:

- **Which list counts on resuming.** The prototype always took the file. Now each change notes its
  time, and the later list is used, the file if both are the same. Otherwise a write that failed
  would bring settled questions back.
- **Going back and then closing without a message** resumes the whole conversation in 2.1.356. The
  prototype wrote the shortened list at that moment. Now the file changes with the next message.
- **`/resume` inside a running Claude Code** gives a mod no event. The prototype read the file at the
  next message, so older versions showed no list until then. Now the strip's drawing notices it.
- **Two terminals.** Each running copy of the mod marks the files it writes. One that did not write
  last does not touch the file when it is closed.
- **What a new group looks like.** The old groups, titles and askers are kept under it, so 1.2
  becomes 4.1.2. The prototype put all in one flat group and lost who had asked.
- **A conversation that went back over its own numbers** counts as having given them, so brought
  questions get new ones.
- **The last session** is the last one that had questions. One with none leaves no file, and is not
  noticed. When the last one's questions were all settled, an older one is not looked for.
- **What Claude has not been told yet** is kept with the list, so closing Claude Code between the
  command and the next message does not lose it.
- **With `questions` off** old files are still removed. Otherwise turning it off would keep them
  for good. With `interface` off nothing of the mod runs, and the guide says to delete the folder.
- **Failures are silent,** because what a mod logs is shown in the chat.

**Real sessions** ran 18 scenarios with a stand-in for the model, most of them in 2.1.299, 2.1.325 and
2.1.356. Also seen: loading the mod again keeps the list and does not show the row again; turning the
list off in a running session and on again; going back to before questions were brought back, and
bringing them back once more; `claude -p` writes nothing. Criteria 3, 7, 9, 10 (after `/compact`) and 13 were tried again
and hold.

**Not tried:** Windows, where only tests cover the choice of folder; a real model reading the note
with the questions brought back; the desktop app and VS Code; and a file deleted while its session is
resumed at that moment.

## What an early review found

Each finding was reproduced before anything was changed. All were right.

1. **Turning the list off in a running session** left the agent at a permission question. Fixed: both
   tools still answer, and say that the list is off and to ask in the reply. An open list is closed.
   The tools are removed at `/clear`. Removing them at once was tried and not kept: in 2.1.356
   Claude then reads only "No such tool available", while its instructions still tell it to use the
   list. Claude Code keeps the section until `/clear` or a compaction, and 2.1.299 keeps the
   tools until a restart. Off from the start is as before: nothing offered, sent or drawn. A
   conversation that began with the list and is resumed with it off still has the section; a call
   then fails at once, without a question.
2. **Changes in a turn that is cut off are lost.** Stated in the guide, the capability, the release
   note and the spec, and not remedied then. The question file has settled it since. It happens in 2.1.356, and did not in 2.1.333,
   2.1.334, 2.1.335, 2.1.336 and 2.1.337.
3. **`evals/prose_questions.py` left things out.** Fixed. Words typed when refusing a permission
   question were lost too, as suspected, and so were words typed when approving a plan or a call.
   All are printed now, with plans, the whole of a tool's answer, a question's background and item,
   and commands without arguments. A picture and a code block leave a mark. What the person went
   back over is marked "taken out". Its first lines say what it leaves out without a mark.
4. **The list in a window made narrow** showed no question. Fixed: the strip looks at where the pane
   was last drawn, and the pane shows the questions first when it is a few rows high. At 90x30 Claude
   Code leaves the strip no row, so only the pane can show them there, and it has room for one or a
   few.
5. **Markdown in a question's text.** Fixed: each question is drawn by itself, and only its background
   is Markdown, so a mark left open there changes nothing after it.
6. **Numbers in a copy of a session** (`--fork-session`) in 2.1.299 and 2.1.325. The guide says so.
   2.1.333 and 2.1.356 are right.
7. **`group` as the JSON number 1.3** is refused with a message, as `close_questions` does. It is not
   accepted, since 1.10 would arrive as 1.1. Whole numbers are accepted as before.
8. **Tests for the breaks that went unnoticed** were added, those for "not in a project" included.
   Left out: what happens when the pane closes, for the reason under "Test results".

Also found while checking:

- **A resumed session outside fullscreen display mode** showed no strip before the first message.
  Claude Code uses that mode once after it was killed within its first seconds, and always with
  `CLAUDE_CODE_NO_FLICKER=0`. It draws before the mod has started, and then not again until
  something changes. Fixed: the mod asks for a redraw when it starts.
- **Going back in the conversation** leaves the list as it was in 2.1.299 and 2.1.325. The guide says so.

## What the spec and plan got wrong

- **Before 2.1.333** the list is lost on resuming, not only in 2.1.299. The spec is corrected.
- **Rule 8** said nothing of closing as assumed at the size limit. Corrected.
- **The plan's order for the strip's first row** was not enough at 40 columns: the cut took the end of
  the command. The count of those not shown is now left out when the row does not fit.
- **The strip coming back when the pane closes** cannot be tested in the mod's own tests, which
  cannot raise that event. It was seen in real sessions in 2.1.325 and the newest.
- **A write that lasts with the conversation** must spell `lasts: "transcript"` at the call. Claude
  Code refuses one that passes it by a name.
- **Confirmed in a real session:** the message after `/compact` is lost when Claude Code is closed
  before the next message.
- **The spec said nothing** of a setting turned off in a running session, of a window made narrow, or
  of a turn that is cut off, and that all of a question may be read as Markdown was not noticed.
  Corrected.

- **For the question file, the plan** had a listener for each row of the conversation. It was not
  needed. The plan is corrected.

## Documentation entries

- **Updated:** `docs/guide/ai-harness.md`, `README.md`, `CONTRIBUTING.md`, and this item's release
  notes and changelog. The entries were gone through again after the review, and again after the question file. `README.md` needed no
  change for that.
- **Not needed:** the skills (criterion 14), `skills/configure/` (no TCW key), `docs/guide/jira.md`,
  `docs/development/documentation.md`, `docs/development/use-cases.md` and `examples/`.
