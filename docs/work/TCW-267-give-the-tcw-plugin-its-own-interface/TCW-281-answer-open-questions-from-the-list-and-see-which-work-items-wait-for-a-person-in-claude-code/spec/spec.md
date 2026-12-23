# Spec — Answer open questions from the list in Claude Code

Terms: a **mod** is plugin code that runs inside Claude Code and can draw in its interface. The **view** is what
`/tcw-questions` opens: the list of an agent's open questions, from TCW-271. A **field** is a place to type in. The
**box** is the view drawn above the prompt, in Claude Code's ordinary display (its setting `"tui": "default"`). In
fullscreen display mode the view is beside the chat from 110 columns on, and takes the whole window below that. The
**strip** is the few rows above the prompt that count the questions. D1 to D8 are the shared decisions in TCW-267's
spec. "Tested" means a run described under [Notes](#notes).

**This spec leaves out one part of the request:** the list of work items that wait for a person. The requester
decides on that. See [Work items that wait](#work-items-that-wait).

## Capability changes

- **New:** `plugin/answer-questions-from-the-list`.
- **Changed:** `plugin/keep-open-questions-in-view`, which says that the list is for reading.
- **Changed taxonomy:** the Feature `claude-code-interface` covers answering too.

## Problem

The requester used the list for the first time on 2026-12-23, in a terminal about 200 columns wide:

- "It shows the questions, but instructions are unclear. [...] Do I select a question with the arrow keys and type
  an answer? Or do I just talk to the agent like normal and refer to them with the number?"
- "Up, Down, PgUp all don't seem to do anything?" The view named keys for scrolling, and everything fitted.
- "I think it would be cool if I could use the arrow keys to select a question that I want to write an answer to.
  Even better, I might want to 'batch' up my answers all at once so that they aren't sent one at a time."

TCW-271 since reworded the two lines (`hooks/mod/pane.tsx:335` and `:423` in TCW-272's branch at `f1650fdb5`). The
view still only shows: the person has to remember each number, leave the view, and type number and answer in the
prompt.

## Goals

1. A person who has read nothing sees from the view alone how to answer.
2. Up and Down choose a question, and typing answers it.
3. Several answers go out as one message, which the person reads and sends.
4. Nothing the person typed is lost, or goes to another question, without the view saying so.

## Non-goals

- Sending the message (D1), or opening the view by itself (D6).
- Closing a question. The agent does that, as in TCW-271.
- Buttons for a question's options, and lists for TCW's choices (TCW-282).
- Changing what Claude is told. TCW-271's tools, section and notes stay as they are, since its measurement runs. An
  answer from the view reaches Claude as if it had been typed (tested).
- Codex and Pi.

## Design

**1. The view.** The same content in every size. In the box, with two answers written:

```text
│ Questions for you: 4 open, 1 assumed
│ [ Put my answers in the prompt ]  2 written, nothing sent yet
│ 1 Export of prices
│   1.1 Should the export show prices in euros only?
│     Your answer: Yes
│   1.2 Who may download the file?
│     Your answer: Only the finance team
│ ❯ 1.3 May I remove the old CSV button?
│     Your answer:   ⏎ next question
│     Up, Down: another question · Esc: close, answers are kept
│ 2 Release
│   2.1 Is Friday early enough?
│     Your answer:
│   2.2 Which name should the new page have?
│     Claude goes ahead with this: I call it "Price export" for now.
│     To overrule it, type here:
```

- Every question has a field directly under its text. The view opens with the keyboard in the field of the first
  question without an answer.
- The question whose field has the keyboard is the **chosen** one. It has the mark "❯" and bold text. Under its
  field stand the line that names the keys, and then who asked, the work item and the background.
- The other questions show no background, so that twelve questions fit where one long background would fill the box
  (both ways tested). All backgrounds are shown outside the terminal, where nobody has tested how a question gets
  chosen, and in the versions rule 2 names.
- The line of keys names only what works: "Esc: the prompt" beside the chat, where Escape leaves the view open, and
  "PgDn, PgUp: scroll" only when the chosen question does not fit. The lines that said to type a number in the
  prompt and named keys for scrolling go. Answering by number in the chat works as before.
- The button is always there, dim and with "none written yet" when there is nothing to put. Where the top of the
  view can scroll away, a line at the chosen question says "2 written, nothing sent yet: the button is above the
  first question".
- Work items that questions are about are listed after the questions, and open as today.
- The strip is not drawn while the view is on screen, in any size. Today it repeats the questions under the box.

**2. The keys.**

| Key                 | What it does                                                                                                                               |
| ------------------- | ------------------------------------------------------------------------------------------------------------------------------------------ |
| Up, Down, Tab       | Go to the question before or after. From the first question, Up goes to the button. In an answer of several rows they first walk the rows. |
| Enter in a field    | Keeps the answer and goes to the next question, and from the last one to the button. An empty field is passed over.                        |
| Enter on the button | Puts the answers in the prompt (rule 4).                                                                                                   |
| Escape              | Closes the box or the whole window. Beside the chat it gives the keyboard back to the prompt.                                              |
| Page Down, Page Up  | Scroll. Typing brings the chosen question back into view.                                                                                  |

- All of these are Claude Code's own keys for fields and buttons. The mod names no event that 2.1.299 does not know.
  It hears `ui.focus`, which 2.1.299 knows and which says that the person went to another field (tested).
- After each move the whole chosen question is brought into view, or its top when it is longer than the window.
- Before 2.1.337 Page Down does nothing in a field. There all backgrounds are shown, and Page Down scrolls while the
  button has the keyboard (tested in the box of 2.1.299 and the whole window of 2.1.334).
- The view asks Claude Code for as many rows as the window has. In 2.1.299 and 2.1.325 the box then has 11 rows at
  80x24, and not 6. In fullscreen display mode those versions keep 6 rows, which hold the chosen question, its field
  and the two lines under it (tested).

**3. The answers.**

- An answer is kept with its question in TCW-271's list, and so in its question file and in the conversation. No
  agent is shown it: not in a tool's answer, a note or after a compaction.
- **Changing** one is going back to its field. **Removing** one is emptying the field. Blanks alone are no answer.
- **When it is kept:** on leaving the field, on Enter, when the view closes, and when no key was pressed for a
  second. While the person types, the text is kept apart and nothing is drawn again: with a list near its longest,
  drawing at each letter lost letters in 2.1.299 (tested).
- **Rows keep their place while the view has the keyboard.** Claude Code remembers the field by its place in the drawing, not by its name. When an agent closed question 1.1 while someone typed an
  answer to 2.1, the rest of the answer went to 2.2. When a button appeared above the fields, the rest of the typing
  went to the prompt (both tested). So:
    - a new question comes after all others, whatever its number;
    - a question the agent closes stays where it is, with "Claude closed this question as answered.";
    - nothing that can be chosen appears or goes away above a field;
    - the usual order returns once the view no longer has the keyboard.
- **A question closed with an answer that was not sent** stays in the view, after the others, with "Claude closed
  this question as withdrawn. Your answer below was not sent." It goes when the answer is sent or removed.
- **Closing the view, `/exit`, `/resume`, and loading the mod again** keep all answers (tested). After `/clear` they
  come back with `/tcw-questions back` (tested), under the questions' new numbers if those change. The strip's first
  row ends with "2 answers not sent", so a person who closed the view knows of them.
- **When Claude Code is killed,** what was typed since the last keeping is lost.
- **Going back in the conversation** brings the answers back as they were then, like the questions (tested). The
  guide says so.
- **Length.** The answers together may have 8,000 characters, as they are stored, so that the list stays within the
  100,000 that TCW-271 can read back. They do not count towards its limit of 90,000 for new questions. What goes
  beyond is cut, and a line under the field says so, and to type a longer text in the prompt.

**4. Putting them in the prompt.** All answers go as one text, each on its own line, in the order shown:

```text
1.1. Yes
1.2. Only the finance team
```

- Line breaks inside an answer stay, and blanks around it go. A pasted text of several lines works in a field
  (tested).
- An overruled assumption has the same form, such as "2.2. No, call it Prices". Claude's note already tells it that
  the question was assumed.
- **Text already in the prompt** is kept, and the answers follow on a new line. If the text put there before is
  still in it unchanged, the new text takes its place, so that putting twice, or changing an answer in between,
  gives no second copy. What the person typed around it stays, and so does a long pasted text that Claude Code shows
  as `[Pasted text #1 +39 lines]` (all tested). To do this the mod reads the prompt box, only when the button is
  pressed. The guide says so.
- **Enter pressed twice or held down sends nothing.** Filling the prompt gives it the keyboard (tested), so another
  Enter would send the message unread. The mod therefore waits until the button was not pressed for 0.4 seconds.
  Holding Enter for about two seconds, from the first field on, put the text in once and sent nothing (tested in
  four set-ups).
- Then the box or the whole window closes, and the person sees the prompt with their text. Beside the chat the view
  stays, and says "2 put in the prompt. Enter there sends them."
- **When Claude Code refuses the text,** as it does while a permission question waits (tested), the view stays, and
  says "Claude Code did not take them. They are kept here."

**5. After sending.** An answer that was put in the prompt counts as sent when a message of the person's names its
question's number. Its field is then empty, and the question says "Your answer went out at 14:05. Claude has not
closed the question yet." until the agent closes it. If the agent leaves it open, because the answer was unclear,
the person can answer again. An answer whose line the person took out of the prompt before sending stays, as not
sent. A message that names a question whose answer was not put in the prompt changes nothing in the view.

**6. One function writes the prompt box.** `putInPrompt` in a file of its own, `hooks/mod/prompt.ts`, is the only
code that calls `$.prompt.fill` and `$.prompt.read`. It takes a text and the text it put there before, and says
whether Claude Code took it. It holds the wait of rule 4 too. TCW-282 uses it for its message. Its rule 3 leaves the
view open so that a second Enter sends nothing. With the wait that reason is gone, so TCW-282's plan can close the
view in the same way.

TCW-270's criterion 15 forbids `$.prompt.fill`, and TCW-271's and TCW-272's criterion 14 repeat it. It changes to:
`claude plugin validate` lists no `$.prompt.submit` and no `$.session.send`, and lists `$.prompt.fill`, with
`putInPrompt` as the only function that makes it. That command prints the names of the functions that make a call (tested). `REFUSED`
in `scripts/test_mod.py:32` loses `$.prompt.fill`, and `problem_with` gains the check. `tests/test_test_mod.py:20`
keeps the two other calls, and gains three cases: through `putInPrompt` passes; through another name, or that one
and another, is refused; with no name is refused.

### Work items that wait

The request also asks for up to 20 work items that wait for a person, below the questions. **Recommended: leave them
out.**

- TCW-274, whose spec the requester approved on 2026-12-23, adds `/tcw-browse`. It shows all unfinished items under
  their stages, so also those at inbox, request and qa, with a search. A second list of the same items would have to
  be kept the same.
- They are no questions and take no answer. In this project there were 13 on 2026-12-22. That many rows under the
  questions would fill the box.
- The requester's remarks of 2026-12-23 are all about answering.

If the requester wants them all the same, they fit in an item of their own after TCW-274, as a filter of that list.
This item's title then loses its second half either way.

### Alternatives considered

- **First choose from a list, then type in one field.** Going from the list to the field is a step of its own, in
  which letters typed quickly could be lost (not tried), and Claude Code's own list cannot show a background or an
  answer beside a row.
- **Showing every background.** Simplest, but in the box the chosen question stood in the last rows, with its
  background out of sight.
- **Enter in an empty field puts the answers in the prompt,** as the request has it. Someone passing over a question
  would do it by accident.
- **Keys taken from Claude Code with `ui.key`.** 2.1.299 and 2.1.325 do not know it and would not load the mod
  (tested).
- **Answers on one line,** as in "1.4. Yes 1.5. No". Claude reads both the same, but longer answers are easier to
  check on lines of their own.
- **Answers in a store of their own.** It would keep them when going back in the conversation, but resuming,
  `/clear`, crashes and bringing back would each need code that the list already has.

## Abstraction litmus test

No new operation. Answers are session data in one harness, kept in Claude Code's folder with the questions. No TCW
store holds or reads them.

## Use cases

- **UC-1 to UC-8:** no change. Nothing is configured, no `tcw` command is added, and one list serves the session
  whichever project a question is about.
- **S-1:** the message holds the person's own words and never says who decided.
- **S-2:** Codex and Pi have no such view, and no shared text relies on it.
- **S-3, S-8, S-13:** no difference between the backends, and it works offline and without work items.
- **S-4, S-7:** answers belong to a session's list. With one conversation open in two terminals, TCW-271's rule 10
  holds for the answers too.
- **S-5, S-6:** the setting `questions` turns this off with the list. Without a screen there is no view.
- **S-9:** the question file gets optional fields and keeps its shape number. TCW-271's code ignores them.
- **S-10, S-11, S-12:** no file in a project, no git and no program is used.

This answers the checklist and adds no setup.

## Acceptance criteria

"Newest" is the newest Claude Code when the round is written, and is meant where no version is named. "Three sizes"
means the box at 200x50, the whole window at 80x24, and beside the chat at 160x50. "Old" means 2.1.299 and 2.1.325,
at 80x24, in the box and in fullscreen display mode.

1. In the three sizes and in the old versions, `/tcw-questions` with five questions opens with the keyboard in the
   first field. On screen are the chosen question, its field, and the line that names Up, Down and Esc. In the three
   sizes the button is too. Every key the view names does what it says.
2. In the same set-ups, with the keyboard alone: 1.1 is answered, 1.2 passed over with Down, 1.3 answered, 1.1
   changed and 1.3 emptied. The button puts exactly the changed 1.1 in the prompt. Nothing was sent.
3. With 12 questions, each with 20 lines of background, Down and Enter go through all of them. Each time the chosen
   question's text and field are on screen, and no other question shows its background. The last line of the first
   and twelfth background can be read with the keyboard, in the old versions too.
4. While a person types 36 letters into 2.1, one every 0.2 seconds, the agent in turn closes 1.1, closes 2.1, and
   adds 1.4 and 3.1. All letters are in 2.1 each time, and none is in the prompt. The same holds in 2.1.299.
5. In a list of at least 85,000 characters, 40 letters typed at once are all in the field, in 2.1.299 and the
   newest.
6. Two answers are there after each of: Escape and opening again; `/exit` and `--continue`; `/clear` and
   `/tcw-questions back`; `/clear` and `/resume`; `/reload-plugins`; and a kill two seconds after the last key. In
   all but the last, the second one was still being typed. After Escape the strip's first row says "2 answers not
   sent".
7. A question with an answer that the agent closes stays in the view with the sentence of rule 3, also after opening
   it again, until the answer is sent or removed.
8. With "Also, thanks." in the prompt, the answers follow on a new line. After an answer was changed and put again
   there is one copy, and text typed after it is still there. A pasted text of 40 lines in the prompt reaches the
   model whole.
9. Enter pressed twice 0.05, 0.15 and 0.3 seconds apart on the button, and held for two seconds from the first field
   on, puts the text in once and sends nothing. One more Enter, a second later, sends it.
10. While a permission question waits, the button leaves the prompt as it was, the answers stay, and the view says
    so.
11. The request to the model after sending is the same as when the same text was typed by hand. No request holds an
    answer that was not sent, also after `/compact` and after a tool of TCW-271 was called.
12. After sending 1.1 and 1.2, with the line of 1.3 taken out by hand: 1.1 and 1.2 say when the answer went out,
    with an empty field, until they are closed. 1.3 still has its answer, as not sent.
13. An answer to an assumed question is put in the prompt in the same form.
14. A pasted answer of three lines keeps its lines. One of 9,000 characters is cut to 8,000, the view says so, and
    the question file can still be read.
15. While the view is on screen in any size there is no strip, and it is back when the view closes.
16. TCW-270's criterion 15 holds as rule 6 words it, and nothing under `skills/` or `tcw/` changes. The texts
    TCW-271 gives Claude are unchanged.
17. The guide says how to answer in the view, that answers are kept in the question file as plain text, that the mod
    reads the prompt box when the button is pressed, what going back does, and what older versions lack.

### Coverage

"M" is a test of the mod's own, "P" a pytest test, "H" a check by hand in a simulated terminal, recorded in the
implement round. "-": the criterion does not reach the rule. Nothing is built, so no line is cited.

| #   | 1    | 2   | 3    | 4    | 5    | 6   |
| --- | ---- | --- | ---- | ---- | ---- | --- |
| 1   | M, H | H   | -    | -    | -    | -   |
| 2   | -    | H   | M, H | M, H | -    | -   |
| 3   | M, H | H   | -    | -    | -    | -   |
| 4   | -    | -   | M, H | -    | -    | -   |
| 5   | -    | -   | H    | -    | -    | -   |
| 6   | M    | -   | M, H | -    | -    | -   |
| 7   | -    | -   | M, H | -    | M    | -   |
| 8   | -    | -   | -    | M, H | -    | M   |
| 9   | -    | H   | -    | M, H | -    | M   |
| 10  | -    | -   | M    | M, H | -    | M   |
| 11  | -    | -   | M    | -    | H    | -   |
| 12  | -    | -   | M    | -    | M, H | -   |
| 13  | M    | -   | -    | M, H | -    | -   |
| 14  | -    | -   | M    | M, H | -    | -   |
| 15  | M, H | -   | -    | -    | -    | -   |
| 16  | -    | -   | -    | -    | -    | P   |
| 17  | P    | P   | P    | P    | -    | -   |

## Risks

- **A field is remembered by its place.** Any later change to this view that adds something to choose above a field
  brings the fault back. Criterion 4 and a test of the order guard it.
- **A dialog takes the keyboard.** Beside the chat and in the box, a permission question that comes up while someone
  types waited until they left the view (tested). In the whole window this was not tried.
- **An answer counts as sent when its number is in the message,** also when the person rewrote the line. The view
  says that an answer went out, and not which.
- **TCW-272's shared entry** is written when the list of questions changes. Answers must not count as a change for
  it.
- **The mod interface may change.** All calls stay in `hooks/mod/`.

## Notes

Tested on 2026-12-23 with a throwaway copy of TCW-272's mod, in simulated terminals on macOS, with clean settings
and a local stand-in for the model. Unless said here, the runs were in 2.1.357.

- **Sizes and versions.** The whole way from opening to sending was run in the box at 200x50 and 80x24 and in the
  whole window at 80x24, in the box at 80x24 in 2.1.325, in fullscreen display mode at 80x24 in 2.1.299, and beside
  the chat at 160x50 in 2.1.325. Beside the chat in 2.1.357, answers were put after text already in the prompt.
- **`ui.focus` and `ui.input`** pass `claude plugin validate` in 2.1.299 and 2.1.325. `ui.key` fails there. The mod
  does not hear `ui.focus` for moves that it makes itself.
- **Enter empties a field** that keeps its name, also when the answer is drawn again. A field that gets a new name
  after each Enter shows its answer.
- **Typing with a drawing made slower by 0.25 seconds** lost nothing in 2.1.357. In 2.1.299, with 92,000 characters
  of list written at each letter, 43 letters became "The quiow ovdog". Kept apart from the drawing, all 43 were
  there, in 2.1.325 too.
- **Escape while a permission question waits** first leaves the view, and then the question has the keyboard.
- **Kept answers** were checked in 2.1.357 and, but for loading again, `/resume` and going back, in 2.1.299.

Not tried: a real model, the desktop app, VS Code, Windows, Linux, the limit of 8,000 characters, a message sent
while Claude works, an answer after `/compact`, and an answer whose question gets a new number when it is brought
back.
