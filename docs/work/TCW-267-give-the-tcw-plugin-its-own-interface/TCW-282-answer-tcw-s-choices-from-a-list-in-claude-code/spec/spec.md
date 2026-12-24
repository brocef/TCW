# Spec — Answer TCW's choices from a list in Claude Code

_The design was approved on 2026-12-22 as part of TCW-273's spec, and moved here the same day when the
requester split that item. Only numbers and references changed._

**Corrected 2026-12-23:** the final page takes a typed 1 instead of a row, and the pane no longer stays open to
keep a second Enter from sending (rules 2, 3 and 4, criterion 6). Tests for TCW-281 showed that filling the prompt
box gives it the keyboard, also when the pane stays.

**Corrected 2026-12-24,** agreed by the lead session the same day, against the code after TCW-272, 273, 274 and 281, and with a prototype of the whole design:

- **`/tcw-choices` waits while Claude works,** and opens when Claude has finished. While Claude works, a
  permission question can take the keyboard from the open list, and an Enter meant for the list then answered it with
  "Yes" (tested; rules 1 and 2, criterion 7).
- **Typing `/tcw-choices` again shows a newer choice at once,** without closing the pane first. Beside the chat the pane
  stays open, so closing it first was one step too many (rule 1).
- **The last page says "Put in the prompt at 14:05. If it is still there, Enter sends it."** in every size, and its line to
  type in is shorter. The longer sentence was cut off beside the chat (rules 2 and 3).
- **A choice that is too long to keep** counts as one that cannot be shown. Claude Code refuses to keep a value of more than
  100,000 characters without telling the mod in a way that the person sees (rule 1).
- **Two small additions:** the keys stand below the list where a row is free, and a final page without any answer says so
  (rule 2).
- **Only facts, no change of the design:** what of a shell command can be read (rule 1); in which versions and sizes the pane
  has few rows (rule 2); that TCW-281 has changed the rule on the prompt box already (rule 4, criterion 10).

**Corrected 2026-12-24, after review round 1:**

- **An answer stays only when the whole option that was picked is the same as before,** and not already when an option with
  the same ID is there (rule 1, criterion 4). In a session, two answers "Leave it as it is" became "Close it as not wanted".
- **In auto mode also a question that a setting of Claude Code asks for is held** (rule 5). In the permission mode "dontAsk"
  nothing was to be held any more. That was wrong for a subagent with a mode of its own, and the next correction replaces it.
- **"You changed an answer since" is said only when one was changed or taken away,** and not when only the names of the items
  differ, as after resuming (rule 3).
- **In a narrow pane the short name of an item is cut further** (rule 2), and a line break after a backslash inside double
  quotes is left out of a note, as the shell does (rule 1).
- **Named as limits:** a choice in a line that fails afterwards, and rarer differences in reading a command (rule 1); "dontAsk"
  where Claude Code does not tell the mode, and a limit that an organization sets for a tool (rule 5).

**Corrected 2026-12-24, after review round 2:**

- **What is held goes by who can answer the call, and not by the session's mode "dontAsk"** (rule 5). A subagent can have a permission
  mode of its own. In a session in "dontAsk", one in "default" does ask the person, and an Enter meant for the pane
  answered it. In a session in "default", one in "dontAsk" asks nobody, and its commands waited for nothing.
- **Named as limits:** a variable whose name follows `$`, a backslash and a line break inside double quotes (rule 1), and a
  subagent in auto mode (rule 5).

**Corrected 2026-12-24, after review round 3:** a question that another program shows, such as VS Code, is held like one in the
terminal. Its approver is "host", and only "person" had been counted (rule 5).

Terms: a **choice** is a question TCW has an agent ask a person, with **options** to pick from. TCW-273
defines both, with the command `tcw work choice` and the options a project sets. A **note** is one line
the agent adds about an item. A **mod** is plugin code that runs inside Claude Code and can draw in its
interface. A **pane** is the area a mod opens for its own content. D1 to D8 are the shared decisions in
TCW-267's spec. "Tested" means a run described under [Notes](#notes). "Documented" means read in Claude
Code's published types and not tried.

## Capability changes

- **New:** `plugin/answer-a-choice`.
- **Changed:** `plugin/turn-the-interface-off`, which gains a setting.
- **Changed taxonomy:** the Feature `claude-code-interface` covers this list too.

## Problem

- TCW-273 prints a choice as text. Answering one about many items still means typing a reply that names
  each item.
- The mod draws panes for work items and questions, and does not know that a choice was asked.

## Goals

1. In Claude Code a person answers for two items or forty with the arrow keys, Enter and a 1, and sends one
   message.
2. A person can read what an option will have the agent do before picking it.

## Non-goals

- Submitting an answer, or acting on it, without the person pressing Enter.
- Recording who decided something. An answer to a choice is never a qa verdict.

**Left for later,** so that the first version stays small:

- reordering items in the list. The person can type an order;
- one answer for all remaining items at once;
- a list for a choice with one answer, such as `run-stages`. Typing "here" is shorter than opening a list;
- opening an item from the list. `/tcw-work-item` does it.

## Design

**1. The list in Claude Code.** It is part of TCW-270's mod and starts under the same conditions. A
new setting, `choices`, on by default, turns off this part alone. The mod names only events that
Claude Code 2.1.299 knows.

- **Noticing a choice.** When `tcw work choice` succeeds in the main conversation, the mod runs the
  same command with `--json`, in the folder the session was in before the call and with the same
  `-C`. The name `tcw` must stand where a command starts, as in TCW-272. Output shortened by a pipe
  does no harm, since the mod does not read it. It notices only a choice asked about two or more items that has
  options. When a line asks several, the last counts. `--json` goes
  after the items, since on Python 3.11 `tcw` refuses it between the choice and the items (tested). When that
  second run says that the command is wrong, the last choice stays as it was.
- **What it can read:** plain words, text in single quotes, text in double quotes without `$` or a
  backquote, an apostrophe written `'\''`, a mark or a space after a backslash, and a command split over
  lines with a backslash at each end, also inside double quotes. Forty items with notes are written that way.
- **Limits of noticing and reading.** A choice in a line that fails afterwards, as in `tcw work choice … ; ls nothing`, is passed
  over, and the choice before it stays on offer. Reading it all the same would tell of a choice that nobody asked, as in
  `pytest && tcw work choice …` when `pytest` fails. The list shows its own question, so the person can see which one it is.
  Rarer: `\n` outside quotes stays `\n`, on purpose, for folders on Windows; `A=~/x` is not taken for something that the shell
  changes; a variable's name that follows `$`, a backslash and a line break inside double quotes is read as text, although the
  shell puts the variable's value there; a space that does not break splits a word outside quotes; and a choice inside a function or a loop that never
  runs is noticed. In no case tried was another existing item named.
- **When it cannot tell,** the earlier choice is no longer offered. `/tcw-choices` then says "Claude asked a newer
  choice that cannot be shown here. Answer it in the chat." That is so when the command line also changes folder (`cd`),
  when an argument holds, outside single quotes, a shell variable, another command or an unquoted pattern such as `*`, unless
  it is certain all the same that only one item is named, as in `run-stages "$ITEM"`, when
  `tcw` could not be run a second time, and when the choice has more than 200 items or 25,000 characters.
- **A choice asked again** with the same name and the same items keeps an answer only when its item has the same note as
  before and the option that was picked is the same as a whole: its label, its description, its instruction and whether it is
  the project's own. "Do what the audit recommends" means what the note says, so with another note it
  would be an answer the person never gave, and so would `keep` once the project has it do something else. The list then opens at the first item without an answer.
- **A new choice while the pane is open** waits. The pane says "Claude asked a newer choice. To see it, type
  /tcw-choices again." For one that cannot be shown it says the sentence above instead.
- **Telling the person.** At the end of that turn one dim line in the chat says "To answer from a
  list, type /tcw-choices in an empty prompt", since a command typed after other text is sent as part of it. The model does not receive it (tested). The mod may have
  only one listener for the end of a turn, because a second one stops the whole mod from loading (tested).
  No other part of the mod has one. Nothing opens by itself (D6), and the strip
  above the prompt stays TCW-271's.
- **While Claude works,** `/tcw-choices` waits in Claude Code's own queue, and the list opens when the turn is over. The
  reason: a key meant for the list must not answer a permission question, and during a turn one can come at any moment.
  **The limit that remains:** a subagent in the background can ask for a permission while the list is open. The question
  takes the keyboard, and an Enter or a 1 meant for the list then answers it with "Yes" (tested). Rule 5 makes that rare.
- **Until when.** `/tcw-choices` opens the last choice asked, answered or not, until another is asked
  or the conversation is cleared. With none, it says so. The choice and the answers are kept with
  the conversation, as TCW-271's list is, under a key of their own, so they survive compaction. From 2.1.333 on they
  also return after resuming, answers given after the last turn too, and after Claude Code was killed (tested in 2.1.333, 2.1.337
  and 2.1.358). Before that they do not (2.1.299 and 2.1.325). No file is written for it: the agent can ask again.

**2. Answering.** The pane is TCW-270's, with its size rules. It asks about one item at a time.

- The line above the options gives the place, the item and what it is about, such as "3 of 12,
  TCW-40, Discard: done in TCW-38". That is the note, or without one the title from TCW-270's list. An item without a ticket key
  has here the short name that the mod uses elsewhere: its folder name without the date, cut to 24 characters. Agents name
  items by their full identifier, which would fill the line. Where the note or the title follows it, the name takes at most two
  fifths of the line, so in a pane of fewer than 72 columns it is cut further, and the start of the note is seen. Claude Code adds the
  answer given so far, or "none", and the line leaves room for it. Where there is room, the question, the title and the note stand above it in full, and
  the line itself is only "3 of 12, TCW-40". With one more row free, the keys stand below the list.
- Up and Down choose, and Enter answers and goes on. After the options come "No answer now", "What these
  options mean" and, but for the first item, "Go back" to the item before. These are rows because a letter key does nothing
  while a list has the keyboard (tested). On an item already answered, the list starts at that answer.
- "What these options mean" shows each option's label and whole description, wrapped, and `b` or Enter returns.
  For an option of the project's own it also shows the whole instruction, and in the list its label is
  followed by "(this project's)". So a label such as "Leave it as it is" cannot hide an instruction
  that does something else. A person whose list shows no such mark has TCW's own options.
- Where the list has more rows than the pane, the last row that fits is "More", which shows the rest, and after the
  last of them the first again. At 80x24 the pane has 6 rows in fullscreen display mode before 2.1.334, and 11 above the
  prompt in the versions tried. A longer list goes on below its edge unseen (tested).
- After the last item, a final page counts the answers for each option, and the items without one. Below them is
  one line to type in, no list: "To put these answers in the prompt box, press 1", after which Claude Code writes what Enter
  does: "⏎ back". So holding Enter down never fills the box. Without any answer the line is "No answer yet", and 1 does nothing.
  Where not all of the page fits, the line to type in comes first, since Claude Code does not bring one below the edge into view.
- Closing the pane loses nothing. `/tcw-choices` goes on where the person was.

**3. The message.** It is added after any text in the prompt box, on a new line. Filling the
box gives it the keyboard, and a second Enter would send the message unread, so the final page takes 1 and not
Enter (tested for TCW-281, and again here). Then the pane closes, or stays beside the chat and says "Put in the prompt at
14:05. If it is still there, Enter sends it.", and how to come back by Ctrl+X, then Tab (added 2026-12-24). The person reads the message, changes it if they like, and presses Enter:

```text
Answers to the TCW choice settle-audit:
- TCW-38: Leave it as it is (keep)
- TCW-40: Discard it (discard)
No answer: TCW-41
```

- **It ends with a line break,** as every text that `putInPrompt` puts there does from TCW-281 on. The first 1 gives the prompt
  the keyboard, so a 1 pressed twice or held is typed behind the text, and would make "TCW-4" into "TCW-41" (tested).
- An item is named by its ticket key when TCW-270's list has one for it, and otherwise as the agent
  named it. Titles and notes are left out: other people or the agent wrote them, and the message
  counts as the person's own words. "Do what the audit recommends" for an item whose note begins with
  "Discard:" is written "Do what the audit recommends: discard it (recommend)", unless the option is the project's own.
- The message never says who decided (S-1). The agent has the instructions from the command.
- If Claude Code refuses the text, as it does while a dialog is open, the pane says so, and shows the
  message to type. When it cannot say whether the text arrived, the pane says to look in the box first.
- `/tcw-choices` on a choice already put in the box opens the final page, with the same line saying when that was. When an answer
  was changed or taken away since, also while the text was on its way to the box, it says so. That only the names of the items
  differ, as after resuming until TCW's list was read, is no change. The mod does not follow whether the message was sent. Pressing 1 again puts a changed text in the place of the one before,
  where that still stands whole, as TCW-281 does.

**4. A rule of the earlier items changes.** TCW-270's criterion 15 forbids `$.prompt.fill`, and
TCW-271's criterion 14 and TCW-272's criterion 14 repeat it. D1 allows filling the box, and TCW-267's
own criterion 4 forbids only `$.prompt.submit` and `$.session.send`. TCW-281 has changed
the rule: one function of the mod may call `$.prompt.fill`, and only when the person has typed 1 for it. It is
`putInPrompt` in `hooks/mod/prompt.ts`, which says whether the text is in the box, was refused, or may be there.
`scripts/test_mod.py` refuses any other. This item uses that function and changes neither.

**5. A permission question waits while the person uses the pane.** _Added 2026-12-24 by the lead session, to be shown to the
requester with the final test._ A permission question takes the keyboard from the pane at once, and the next Enter or 1 answers
it with "Yes". That was tested for `/tcw-questions`, `/tcw-browse` and `/tcw-work-item`: a harmless command ran without
the person having read the question. So for every view of the mod:

- When Claude Code is about to ask and the pane has the keyboard, the mod holds the question back until no key was
  pressed in the pane for 1.5 seconds, and at least that long. After 8 seconds it comes in any case, since Claude Code gives a
  listener 10. Leaving the pane ends the wait.
- It only waits. The mod never allows, denies or changes anything: Claude Code's decision goes on as it came, also when
  the mod's own code fails. A command that needs no question is not held.
- **A call that nobody can answer is not held.** Claude Code says "ask" of it too, and then refuses it by itself. That is so in the
  permission mode "dontAsk", of the session or of a subagent. `approver` in the input of `tool.check` tells it for each
  call: "person" when the person can be asked, "host" when a program that runs Claude Code, such as VS Code, shows them the
  question, and nothing when nobody can. The mode that a mod can read is the session's,
  and a subagent can have another one, so the mode does not tell it. In 2.1.333 to 2.1.337 and 2.1.353 to 2.1.358, all that were tried of those that tell the
  mode, each question that a person got in a terminal had the approver "person", also Claude's own questions and plans, and those of a subagent.
- **In auto mode only what a person is surely asked is held** _(decided by the lead session on 2026-12-24)_: a decision to
  ask that names a rule, a hook, a plugin or a setting, such as `permissions.blockReadsOutsideWorkingDirectories`, and Claude Code's own questions. For every other command Claude Code also says
  "ask" first, and then decides by itself, so holding those would slow a turn down for no question.
- **Where Claude Code does not tell the mod the mode,** as in 2.1.299, 2.1.325 and up to 2.1.332, every "ask" is held, but all of one turn
  together for no more than 8 seconds. After that nothing is held until the next turn of the conversation. Two that wait at
  the same time count once.
- **What remains:** a key pressed just as the question appears, after a pause, still answers it. The guide says so. Also:
    - a question that auto mode leaves to the person after all, without a rule, a hook, a plugin or a setting, is not held, and
      neither is one that comes after the 8 seconds of a turn are used up;
    - `ceiling: "ask"` in a decision, a limit that an organization sets for a tool of an MCP server, does not count as a question for
      the person. Claude Code's published types say that such a call can get no further than "ask", and that auto mode may
      settle an "ask" by itself. They do not say that a person is asked then. Not tried, since it needs an organization;
    - where the mode is not told, calls that nobody can answer are held like the others, so in "dontAsk" the commands of a turn
      can be held for up to 8 seconds together. 2.1.325 to 2.1.332 do name the approver, but not the mode, and 2.1.299 neither;
    - a command of a subagent in auto mode, in a session in another mode, is held although Claude Code may settle it by itself.
      It has an approver, and a mod reads the session's mode only. The same holds for a session in the mode "plan" where
      Claude Code uses the check of auto mode;
    - Up and Down inside a list to pick from tell the mod nothing. With those keys alone, in `/tcw-work-item` and
      `/tcw-choices`, the question comes 1.5 seconds after it is due;
    - where the mode is known, commands that a `PermissionRequest` hook of the user's settings allows by itself are held too,
      each for itself, since the mod cannot tell them from a question.

### Alternatives considered

- **Holding the question back at `classic.PermissionRequest`,** which comes only when a person is to be asked. Tried on
  2026-12-24 in 2.1.299, 2.1.325 and 2.1.358: for a subagent's command the question waits, but for one of the conversation
  itself it is on screen already, has the keyboard, and Enter ran the command.
- **Opening every view only when Claude has finished,** as `/tcw-choices` does. A person could then not answer or read while
  Claude works, and a view that is open beside the chat can be entered during a turn all the same (tested).

- **Claude Code's question dialog.** It takes 2 to 4 options (documented), one set for each question,
  and a project cannot configure it.
- **Reading the options from the command's printed text.** A pipe that shortens it would lose them.
- **Opening the pane when a choice is asked.** D6 forbids it.
- **A row in the strip, or a label in the footer.** TCW-271 and TCW-272 use those.
- **The whole instruction in the message.** Forty copies of a paragraph hide what was chosen.

## Abstraction litmus test

No operation is added or changed. The list and the answers are session data in one harness, and stay out
of the model. The answer reaches TCW only as what the agent then does, under TCW's normal checks.

## Use cases

- **UC-1 to UC-8:** nothing changes. The items, their names and the options are what `tcw work choice`
  printed.
- **S-1:** rule 3. An answer picks what the agent does next. It is not a verdict.
- **S-2:** only the list is Claude Code's. The choice and the rules for the agent come from the CLI.
- **S-3, S-8:** the same in both backends, and it works with Jira unreachable.
- **S-5:** the `choices` setting is the person's own.
- **S-6:** without a screen there is no list.
- **S-7, S-10, S-11:** no item, project file or git state is changed.
- **S-12:** no shell is started. A PowerShell command is read like a Bash one.

This adds no setup to that document.

## Acceptance criteria

"Newest" is the newest Claude Code when the round is written, and is meant where no version is named.

1. With an option `keep` of the project's own under `settle-audit`, the list shows four options in TCW's order,
   with only `keep` changed, and marks exactly that one as the project's own.
2. A choice set to `[]` gives no line about `/tcw-choices`.
3. With `choices` off, with `interface` off, under `claude -p` and outside a TCW project there is no line,
   no `/tcw-choices` and no extra `tcw` process. With `choices` off, `/tcw-work-item` works.
4. Each of these in the main conversation makes `/tcw-choices` show the right items and options:
   the plain command; one with a note in single quotes and one in double quotes; one with
   `tcw -C <folder>`; one piped into `tail -1`; one run after an earlier command changed
   folder; and one with 40 items over 40 lines, with an apostrophe in a note. Each of these leaves the last
   choice as it was: the command run by a subagent; one that failed; one about a single item; and
   `echo "tcw work choice pick-items"`. After `cd <folder> && tcw work choice …` and after one with `$ITEMS`,
   `/tcw-choices` offers no list and says to answer in the chat. The same choice asked again about the same
   items keeps its answers, except for an item whose note differs, or whose picked option now has another label, description or
   instruction: that item has no answer, and the list opens at the first such one. A choice asked while the pane is open leaves the pane's rows as they were.
5. At 80x24 and at 160x50, in fullscreen display mode and in the default one, using only the keyboard: a person answers 12 items with a note each, seeing each item's key
   and the start of its note while choosing; goes back and changes the fifth; reads the whole description of every
   option, and the instruction of one that is the project's own; leaves one without an answer; closes and reopens the pane without losing an answer; and puts the message in the
   prompt box. The message is exactly as rule 3 says, and nothing was sent. The same holds in 2.1.299 and
   in one version from 2.1.314 to 2.1.333, where every row of the list can be reached and seen.
6. Pressing 1 twice on the final page, or holding it for a second, leaves the message whole, with the further 1s on a line
   of their own, and sends nothing. Pressing Enter 40 times in a row from the first of 12 items puts nothing in the prompt box. Holding it
   down on the final page, with a first pause of 0.25, 0.5 and 1 second, puts nothing there and sends nothing. Then
   1 fills the box once.
7. Beside the chat, with "Also, thanks." in the prompt box, the message follows it on a new line. After Enter, the model
   receives one message with both, not marked as a plugin's. When Claude Code refuses the text (a test with a stand-in), the box
   is unchanged, and the pane says why and shows the message to type. `/tcw-choices` typed while Claude works opens the
   list only after the turn, in 2.1.299, in one version from 2.1.314 to 2.1.333 and in the newest. What Enter and 1 do when a background
   subagent asks for a permission while the list is open is tried in the same versions, and recorded as the limit of rule 1.
8. After `/clear`, `/tcw-choices` says that there is no choice. After `/compact`, after resuming with
   `--continue`, also when Claude Code was killed, and after `/resume`, it shows the last one with its answers, in the newest and in
   2.1.333. TCW-271's question list is the same before and after all of this, also one near its limit.
9. An item whose title and note hold marker words gives a message without them.
10. `claude plugin validate` reports no error and lists no `$.prompt.submit` and no `$.session.send`. The
    mod's source calls `$.prompt.fill` in exactly one place. `scripts/test_mod.py` and its tests, changed by TCW-281, hold
    this and are not changed again.

11. In `/tcw-questions`, `/tcw-browse`, `/tcw-work-item` and `/tcw-choices`, with a permission question due while keys are
    pressed in the pane less than a second apart, no key answers it: the keys go to the pane, and the question comes when
    they stop, or after 8 seconds. The limits are those that rule 5 names. The command does not run until the person answers.
    With the keyboard in the prompt, nothing is held. An allowed and a denied command are decided as without the mod.

### Coverage

"M" is a test of the mod's own, "P" a pytest test, "H" a check by hand recorded in the implement round.
"-": the criterion does not reach the rule. Nothing is built, so no line is cited.

| #   | 1    | 2    | 3    | 4   |
| --- | ---- | ---- | ---- | --- |
| 1   | M, H | M    | -    | -   |
| 2   | M    | -    | -    | -   |
| 3   | M, H | -    | -    | -   |
| 4   | M, H | -    | -    | -   |
| 5   | H    | M, H | M, H | -   |
| 6   | -    | M, H | M, H | -   |
| 7   | M, H | -    | M, H | -   |
| 8   | M, H | M    | -    | -   |
| 9   | -    | -    | M    | -   |
| 10  | -    | -    | -    | P   |

Criterion 11 is that of rule 5, by M and H.

TCW-267's criterion 7 is held by 1 and 5 together with TCW-273, its criterion 4 by 10, and its criterion 9
by 3.

## Risks

- **A key can answer a background subagent's permission question,** as rule 1 says. A mod can learn of the question, but not
  keep the keyboard. Rule 5 makes this rare and does not rule it out.
- **An agent may ask in prose without running the command.** Then no list appears, and the person answers
  as they do without this change.
- **A question may show twice,** in TCW-271's strip and as a choice, since agents are told to list whatever
  waits for the person. Answering the choice answers the question, and the agent closes it.
- **The mod interface may change.** All calls to it stay in `hooks/mod/`.

## Notes

Tested on 2026-12-22 with a throwaway mod and a stand-in for the new command, in a simulated terminal on
macOS, with clean settings and a stand-in for the model. Claude Code 2.1.299, 2.1.325 and 2.1.356 gave the
same results unless said here.

- The mod saw the command, ran it again with `--json`, and drew the list. At the end of the turn the line in
  the chat appeared, in 2.1.356 without fullscreen display mode too.
- With arrow keys and Enter, three items were answered, one after going back, and the message was put in the
  prompt box at 80x24. One Enter sent it, and the request to the model held it without the mod's name.
- With 40 items at 160x50, in 2.1.299 and 2.1.356, the message was added after text already in the box, which
  was kept. The model received both as one message.
- `cd sub && tcw …` reported the folder from before the command, also when asked after it. The next command
  reported `sub`. This is why rule 6 leaves such a line alone.
- In 2.1.299 and 2.1.325 at 80x24 the pane had 6 rows. A heading above the list scrolled out of view, so the
  line that belongs to the list has to name the item. A list of 7 rows hid the last two. With "More", all
  were reached.
- A letter key did nothing while the list had the keyboard, in 2.1.299 and 2.1.356.
- Claude Code remembers the last row picked in a list. Returning to an item therefore started at "Go back",
  until each visit used a list of its own.
- Rows and the line above them are cut at the edge with "…", not wrapped.

Tried on 2026-12-24 with a prototype of this whole design, in a copy of TCW-281's mod at `fb6ceda40`, with the real `tcw` and 40
items kept in files. "The sizes" are 80x24 in both display modes and 160x50 in fullscreen display mode, in 2.1.299,
2.1.325 and 2.1.358, with 160x50 in the default mode in 2.1.358 and 80x24 in fullscreen display mode in 2.1.337:

- **The whole way** for 12 items, with a change after going back, the explanation, and closing and reopening: in the sizes.
  40 times Enter from the first item, and Enter held with a first pause of 0.25, 0.5 and 1 second, put nothing in the prompt
  and sent nothing. 1 filled it once, and the model got the text without the mod's name.
- **The commands of criterion 4,** all but the subagent's: 2.1.299, 2.1.325 and 2.1.358 gave the same.
- **Kept data** stood beside a question list of 89,583 characters. The choice with 40 items and notes of 200 took 14,750.
  Both were whole after a kill, in 2.1.333 and 2.1.358. So the limit counts for each value and not for all together.
- **Twelve options with long instructions** at 80x24: every row was reached with "More", and the end of the explanation with
  Page Down, in 2.1.299, 2.1.325 and both displays of 2.1.358.
- **A permission question** that came while the pane was open took the keyboard at once, and the pane went out of sight above
  the prompt. The next Enter answered it with "Yes" and the command ran, and so did a 1 from the final page, in the three
  versions. It is the same for one that a background subagent asks after the turn. The keyboard is then in the prompt, and
  Ctrl+X, Tab does not bring it back to the pane while the question waits.
- **With the command waiting for the end of the turn,** the question came first and the list after it, in the three versions.
- **A mod can know of such a question just before it:** `tool.check` gives "ask", and `classic.PermissionRequest` follows. Both
  came in the three versions for a Bash command of a subagent. `session.state`, which says it plainly, is refused by 2.1.299
  and 2.1.325. Knowing alone does not help, since the question takes the keyboard all the same.
- **A test can raise the end of a turn,** pick a row, and see the folder of a run, in 2.1.358.

Not tried: ticket keys in a session, a choice asked by a subagent, a real model, the desktop app, VS Code, Windows, Linux, mouse
clicks on a row, a refused text in a session, and turning the setting off while the list is open.
