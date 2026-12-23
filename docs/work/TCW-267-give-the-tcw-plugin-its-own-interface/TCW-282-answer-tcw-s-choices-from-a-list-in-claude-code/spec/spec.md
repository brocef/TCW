# Spec — Answer TCW's choices from a list in Claude Code

_The design was approved on 2026-12-22 as part of TCW-273's spec, and moved here the same day when the
requester split that item. Only numbers and references changed._

**Corrected 2026-12-23:** the final page takes a typed 1 instead of a row, and the pane no longer stays open to
keep a second Enter from sending (rules 2, 3 and 4, criterion 6). Tests for TCW-281 showed that filling the prompt
box gives it the keyboard, also when the pane stays.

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
  does no harm, since the mod does not read it. It notices only a choice asked about two or more items. `--json` goes
  after the items, since on Python 3.11 `tcw` refuses it between the choice and the items (tested).
- **What it can read:** plain words, text in single quotes, text in double quotes without `$` or a
  backquote, an apostrophe written `'\''`, any character after a backslash, and a command split over
  lines with a backslash at each end. Forty items with notes are written that way.
- **When it cannot tell,** because the command line also changes folder (`cd`), or an argument holds a
  shell variable or another command, the earlier choice is no longer offered. `/tcw-choices` then says
  that a newer choice was asked which cannot be shown, and to answer it in the chat.
- **A choice asked again** with the same name and the same items keeps the answers already given.
- **A new choice while the pane is open** waits. The pane says that a newer one was asked, and
  `/tcw-choices` opens that one after the pane is closed.
- **Telling the person.** At the end of that turn one dim line in the chat says "To answer from a
  list, type /tcw-choices". The model does not receive it (documented). The mod may have
  only one listener for the end of a turn, because a second one stops the whole mod from loading (tested).
  TCW-272 no longer needs one (changed 2026-12-23). Nothing opens by itself (D6), and the strip
  above the prompt stays TCW-271's.
- **Until when.** `/tcw-choices` opens the last choice asked, answered or not, until another is asked
  or the conversation is cleared. With none, it says so. The choice and the answers are kept with
  the conversation, as TCW-271's list is, under a key of their own, so they survive compaction. They
  return after resuming in the versions rule 8 of TCW-271's spec names, the first tried being 2.1.333.

**2. Answering.** The pane is TCW-270's, with its size rules. It asks about one item at a time.

- The line above the options gives the place, the item and what it is about, such as "3 of 12,
  TCW-40, Discard: done in TCW-38". That is the note, or without one the title from TCW-270's list. The
  question, title and note stand above it in full where there is room.
- Up and Down choose, and Enter answers and goes on. After the options come "No answer now", "What these
  options mean" and "Go back" to the item before. These are rows because a letter key does nothing while a list has the keyboard (tested). On an item already
  answered, the list starts at that answer.
- "What these options mean" shows each option's label and whole description, wrapped, and `b` returns.
  For an option of the project's own it also shows the whole instruction, and in the list its label is
  followed by "(this project's)". So a label such as "Leave it as it is" cannot hide an instruction
  that does something else. A person whose list shows no such mark has TCW's own options.
- Where the list has more rows than the pane, the last row that fits is "More", which shows the rest.
  Before 2.1.334 a pane at 80x24 has 6 rows, and a longer list goes on below its edge unseen (tested).
- After the last item, a final page counts the answers for each option, and the items without one. Below them is
  one line to type in, no list: "To put these answers in the prompt box, press 1. Enter goes back." So holding
  Enter down never fills the box.
- Closing the pane loses nothing. `/tcw-choices` goes on where the person was.

**3. The message.** It is added after any text in the prompt box, on a new line. Filling the
box gives it the keyboard, and a second Enter would send the message unread, so the final page takes 1 and not
Enter (tested for TCW-281). Then the pane closes, or stays beside the chat and says "In the prompt box: Enter there
sends it." The person reads the message, changes it if they like, and presses Enter:

```text
Answers to the TCW choice settle-audit:
- TCW-38: Leave it as it is (keep)
- TCW-40: Discard it (discard)
No answer: TCW-41
```

- An item is named by its ticket key when TCW-270's list has one for it, and otherwise as the agent
  named it. Titles and notes are left out: other people or the agent wrote them, and the message
  counts as the person's own words. "Do what the audit recommends" for an item whose note begins with
  "Discard:" is written "Do what the audit recommends: discard it (recommend)".
- The message never says who decided (S-1). The agent has the instructions from the command.
- If Claude Code refuses the text, as it does while a dialog is open, the pane says so, and shows the
  message to type. When it cannot say whether the text arrived, the pane says to look in the box first.
- `/tcw-choices` on a choice already put in the box says when that was.

**4. A rule of the earlier items changes.** TCW-270's criterion 15 forbids `$.prompt.fill`, and
TCW-271's criterion 14 and TCW-272's criterion 14 repeat it. D1 allows filling the box, and TCW-267's
own criterion 4 forbids only `$.prompt.submit` and `$.session.send`. TCW-281, which comes first, changes
the rule: one function of the mod may call `$.prompt.fill`, and only when the person has typed 1 for it. It is
`putInPrompt` of TCW-281, which says whether the text is in the box, was refused, or may be there.

### Alternatives considered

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
   items keeps its answers. A choice asked while the pane is open leaves the pane's rows as they were.
5. At 80x24 and at 160x50, in fullscreen display mode and with `CLAUDE_CODE_NO_FLICKER=0`, which turns
   it off, using only the keyboard: a person answers 12 items with a note each, seeing each item's key
   and the start of its note while choosing; goes back and changes the fifth; reads the whole description of every
   option, and the instruction of one that is the project's own; leaves one without an answer; closes and reopens the pane without losing an answer; and puts the message in the
   prompt box. The message is exactly as rule 3 says, and nothing was sent. The same holds in 2.1.299 and
   in one version from 2.1.314 to 2.1.333, where every row of the list can be reached and seen.
6. Pressing Enter 40 times in a row from the first of 12 items puts nothing in the prompt box. Holding it
   down on the final page, with a first pause of 0.25, 0.5 and 1 second, puts nothing there and sends nothing. Then
   1 fills the box once.
7. With "Also, thanks." in the prompt box, the message follows it on a new line. After Enter, the model
   receives one message with both, not marked as a plugin's. While a permission question is open, the box
   is unchanged, and the pane says why.
8. After `/clear`, `/tcw-choices` says that there is no choice. After `/compact`, after resuming with
   `--continue` and after `/resume`, it shows the last one with its answers. TCW-271's question list is the same before and after all of this.
9. An item whose title and note hold marker words gives a message without them.
10. `claude plugin validate` reports no error and lists no `$.prompt.submit` and no `$.session.send`. The
    mod's source calls `$.prompt.fill` in exactly one place. The tests that hold TCW-270's criterion 15 are
    changed to say this, and nothing else in that criterion changes.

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
| 7   | -    | -    | M, H | -   |
| 8   | M, H | M    | -    | -   |
| 9   | -    | -    | M    | -   |
| 10  | -    | -    | -    | P   |

TCW-267's criterion 7 is held by 1 and 5 together with TCW-273, its criterion 4 by 10, and its criterion 9
by 3.

## Risks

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

Not tried: the final page with a line to type in, a real model, the desktop app, VS Code, Windows, mouse clicks on a row, filling the box while a
dialog is open (documented as refused), "What these options mean", a command over several lines, compaction,
and resuming. That kept data survives resuming from
2.1.333 is TCW-271's finding, not repeated here.
