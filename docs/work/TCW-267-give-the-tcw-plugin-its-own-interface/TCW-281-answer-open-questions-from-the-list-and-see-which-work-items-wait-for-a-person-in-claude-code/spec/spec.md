# Spec — Answer open questions from the list in Claude Code

Terms: a **mod** is plugin code that runs inside Claude Code and can draw in its interface. The **view** is what
`/tcw-questions` opens: the list of an agent's open questions, from TCW-271. A **field** is a place to type in. The
**box** is the view drawn above the prompt, in Claude Code's ordinary display (its setting `"tui": "default"`). In
fullscreen display mode the view is beside the chat from 110 columns on, and takes the whole window below that. The
**strip** is the few rows above the prompt that count the questions. D1 to D8 are the shared decisions in TCW-267's
spec. "Tested" means a run described under [Notes](#notes).

**Changed 2026-12-23,** after a review: a field in which the person types 1 takes the place of the button, so that no
Enter can send the message unread (rules 1, 2 and 4); what counts as sent (rule 5); putting answers twice (rule 4);
closed questions with an answer, two terminals and long lists (rule 3); and the strip after putting (rule 1).

**Changed again 2026-12-23,** after a second review: answers are saved question by question, so that two terminals
do not overwrite each other's (rule 3); the strip after putting is also true for a prompt that was emptied (rule 1);
the order of the questions and where the keyboard starts are settled (rule 1); a message that Claude Code drops
sends nothing (rule 5). These changes were not tried in the trial.

**Changed a third time 2026-12-23,** after a review of the plan: the time of an answer stays when it was sent or
removed, also with a question closed long ago; what counts towards the 8,000 characters; that joining never cuts;
what `/tcw-questions back` brings (all rule 3); and a question answered by hand (rule 5). The rules for joining and
for the limits were tried in a throwaway copy of TCW-274's mod, with its own tests, and not in a live session.

**Changed 2026-12-24,** after the review of the code: a field whose text was cut shows what was kept once it is left
(rule 3), a queued message that the person takes back is named as a limit (rule 5), the text put in the prompt ends with
a line break (rule 4), and the risk of a permission question is worded as it was found.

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
│ 2 written, not sent. Go up here: 1 puts them in the prompt:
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

- **The order** is that of TCW-271's view and strip: the open questions, then the assumed ones, each by number,
  and last the closed ones that rule 3 keeps.
- Every question has a field directly under its text. The view opens with the keyboard in the field of the first
  question that has no answer and was not answered by a message (rule 5). When there is none, it starts in the top
  line if an answer is not sent, and otherwise in the first question.
- The question whose field has the keyboard is the **chosen** one. It has the mark "❯" and bold text. Under its
  field stand the line that names the keys, and then who asked, the work item and the background.
- The other questions show no background, so that twelve questions fit where one long background would fill the box
  (both ways tested). All backgrounds are shown outside the terminal, where nobody has tested how a question gets
  chosen, and in the versions rule 2 names.
- The line of keys names only what works: "Esc: the prompt" beside the chat, where Escape leaves the view open, and
  "PgDn, PgUp: scroll" only when the chosen question does not fit. The lines that said to type a number in the
  prompt and named keys for scrolling go. Answering by number in the chat works as before.
- The **top line** is a field too, for one key: typing 1 there puts the answers in the prompt (rule 4). It is always
  there, and says "No answer written yet" when there is nothing to put. Where its words do not fit on one row, the
  first sentence stands on a row above it.
- Where the top can scroll away, as in a box of six rows, a line at the chosen question says from the start "After
  the last question: Enter, then 1 puts all in the prompt", with "2 written." before it once there are any.
- Work items that questions are about are listed after the questions, and open as today.
- The strip is not drawn while the view is on screen, in any size. Today it repeats the questions under the box.
  Its first row ends with "2 answers not sent". Once they are in the prompt it says instead "2 answers put in the
  prompt, not sent yet. Prompt empty? /tcw-questions". It names the command only for an empty prompt: typed after
  the answers, it would be sent with them. The mod does not know whether the person emptied the prompt, and this is
  true either way. This row leaves out how many questions are open, so that it fits in 80 columns. In a narrower
  window it is "2 answers not sent: look in the prompt". It says so until the
  person's next message, until an answer changes, or until the view opens again. The strip is also drawn when no
  question waits and an answer was not sent. A closed question then has a row that says "closed", and does not count
  as open.
- The letters that TCW-271's view has, "w" for the whole window and "n" and "p" for parts, go here: in a field
  they are text. The list is not cut into parts. One of 160 long questions, near the longest that is kept, and one
  of 900 short ones were drawn, typed in and gone through to the end in the newest version and 2.1.325, and in
  2.1.299, where only the first was gone through (tested).

**2. The keys.**

| Key                   | What it does                                                                                                                             |
| --------------------- | ---------------------------------------------------------------------------------------------------------------------------------------- |
| Up, Down              | Go to the question before or after. The top line comes before the first question. In an answer of several rows they first walk the rows. |
| Enter in an answer    | Keeps the answer and goes to the next question, and from the last one to the top line. An empty field is passed over.                    |
| 1 in the top line     | Puts the answers in the prompt (rule 4).                                                                                                 |
| Enter in the top line | Goes back to the first question.                                                                                                         |
| Escape                | Closes the box or the whole window. Beside the chat it gives the keyboard back to the prompt.                                            |
| Page Down, Page Up    | Scroll. Typing brings the chosen question back into view.                                                                                |

- The view names Escape only while it has the keyboard: in the prompt, Escape stops Claude.
- Anything typed in the top line but 1 does nothing.
- Tab goes on like Down, but also to the "✕" in the frame, where Enter closes the view. So the view does not name Tab.
- All of these are Claude Code's own keys for fields and buttons. The mod names no event that 2.1.299 does not know.
  It hears `ui.focus`, which 2.1.299 knows and which says that the person went to another field (tested).
- After each move the whole chosen question is brought into view, or its top when it is longer than the window.
- In an old version Page Down does nothing in a field. It scrolls from 2.1.337 on (tested, see the notes). TCW-274's
  constant `SCROLLS_FROM_A_FIELD_SINCE` is used here too; it said 2.1.334, and is corrected. Before that version all backgrounds are shown, and only a button at the top
  lets the keyboard scroll. So above the top line stands one: "To read long texts: PgDn, PgUp here. Enter here:
  the first question". Down scrolls there too and does not go on, which is why it names Enter. The line of keys
  then ends with "top row: read on". A background of 20 lines was read to its end this way, and the first question
  answered after it, in 2.1.299 and 2.1.325 in the box and in 2.1.299 and 2.1.334 in the whole window (tested).
- The view asks Claude Code for 1,000 rows, more than any window has, since the mod does not know the window's
  height when the command runs. The box is then as high as its text needs and the window allows (tested in 2.1.299,
  2.1.325 and 2.1.357; asking for 40 gave 40 in a window of 90 rows in the two old ones). In 2.1.299 and 2.1.325
  the box then has 11 rows at
  80x24, and not 6. In fullscreen display mode those versions keep 6 rows, which hold the chosen question, its field
  and the two lines under it (tested).

**3. The answers.**

- An answer is kept with its question in TCW-271's list, and so in its question file and in the conversation. No
  agent is shown it: not in a tool's answer, a note or after a compaction.
- **Changing** one is going back to its field. **Removing** one is emptying the field. Blanks alone are no answer.
- **When it is kept:** on leaving the field, on Enter, when the view closes, and when no key was pressed for a
  second. The question file is then written too. While the person types, the text is kept apart and nothing is
  drawn again: with a list near its longest, drawing at each letter lost letters in 2.1.299 (tested).
- **A field that is being typed in is drawn with the text it had before,** also after its new text was kept. Claude
  Code leaves the typed text alone then. With the new text, a key pressed at that moment was lost: of 26 letters
  typed about a second apart, one was missing in 2.1.358 (tested). The field gets another text only when that is not what
  the person typed there: an answer that was cut, or one from another terminal. When a message answers the question in
  whose field the keyboard is, as one from a phone may, the field is emptied.
- **Rows keep their place while the view has the keyboard.** Claude Code remembers the field by its place in the
  drawing, not by its name. When an agent closed question 1.1 while someone typed an answer to 2.1, the rest of
  the answer went to 2.2. When a button appeared above the fields, the rest of the typing went to the prompt (both
  tested). So:
    - a new question comes after all others, whatever its number;
    - a question the agent closes stays where it is, with "Claude closed this question as answered.";
    - nothing that can be chosen appears or goes away above a field;
    - the usual order returns once the view no longer has the keyboard. Beside the chat the view stays open then. It
      takes the usual order at once, and keeps that one when the keyboard comes back.
- **A question closed with an answer that was not sent** still counts as one that the person has to do with. It
  stays in the view, after the others, with "Claude closed this question as withdrawn. Your answer below was not
  sent." It goes when the answer is sent or removed. Three places of TCW-271 would lose it, and exempt it:
  `withoutOldTexts` in `hooks/mod/questions.ts`, which takes the text of all but the 20 questions closed last;
  `joinQuestions` there, with `canBeBrought` in `hooks/mod/saved.ts`, which bring back only questions that wait;
  and the strip, which is drawn only when one waits. One function names the questions that wait or hold such an
  answer, and these three use it. What Claude is told still counts only those that wait. So after
  `/tcw-questions back` a closed question is not among those of which the person reads "Claude gets them with your
  next message", nor among those that the strip calls "still open".
- **Closing the view, `/exit`, `/resume`, and loading the mod again** keep all answers (tested). After `/clear` they
  come back with `/tcw-questions back` (tested), under the questions' new numbers if those change. The strip's first
  row says how many are not sent, so a person who closed the view knows of them.
- **When Claude Code is killed,** what was typed in the last second is lost.
- **Answers are saved question by question.** An answer is no change of the list: it leaves the list's time as it
  is, and does not write TCW-272's shared entry. With each question goes the time at which its answer was last
  written, changed, removed or sent.
    - **The time stays when the answer is gone,** as the mark of a sent or removed answer, also when the question was
      closed and its text dropped. Without it, an older copy of the answer in another terminal, or after going back,
      would come back as "not sent". Leaving a field as it was sets no time.
    - **Saving an answer** reads the question file first. When the file's list is the same or newer, by the list's
      time, each answer or mark of this terminal's that is later than the file's is put into the file's list, at the
      question with the same number and text, and the rest of the file's list stays as it is. When either list has no
      text for a closed question any more, the number is enough, and the text goes in with an answer that was not
      sent. When the file's list is older, this terminal's
      list is written. Either way the file then has this terminal's mark `writer`, so that the other terminal
      notices it. The file then says that the session has not ended, and has a new date, since typing an answer is
      using the session. What it says of a session that took its questions stays.
    - **When an answer could not be written,** it is in the file after the next answer, at the end of the session, or
      when the conversation comes on screen again. There too the two lists are joined and none replaces the other,
      since lists with the same time can hold different answers. At the end of a session this holds also when another
      terminal wrote the file last. What is being typed is kept first. An answer to a question that the file no
      longer has is not saved: see "What stays as TCW-271 has it" below.
    - **Two terminals on one conversation.** Whenever a list is written or an answer saved, and another terminal wrote
      the file last, which its mark `writer` tells, the answers of both are joined first: for each question with the
      same number and text the later time counts, also for a removed answer, and also in this
      terminal's own list. The field that is being typed in is left alone. So neither terminal takes away the other's answers, and an answer sent in one does not come
      back as "not sent".
    - **A person who went back** and answered before sending anything has an older list than the file. The answer goes
      into the file as above, so it is there after `/exit` and `--continue`, with the whole list. An answer that the
      file knows as sent stays sent there.
    - **What stays as TCW-271 has it:** when a message is sent in a terminal with an older list, that list replaces
      the file's, without the questions that only the other terminal has. An answer that the other terminal gives to
      such a question afterwards goes with it when that terminal ends, unless a message was sent there first. The
      guide says to answer in one terminal, and that otherwise a question can go together with its answer.
- **Going back in the conversation** brings the answers back as they were then, like the questions (tested). The
  guide says so. When another terminal wrote the file last, the next message or saved answer joins that file's
  answers and marks, so an answer that was sent before going back then counts as sent here too.
- **Length.** Two limits keep the list within the 100,000 characters that TCW-271 can read back.
    - **What the person types: 8,000 characters** together, as they are stored. Each answer that was not sent, and
      each text that rule 5 keeps, counts with 80 more for its times, so about 95 short answers can wait at once. A
      sent or removed answer counts nothing, so a long session does not use the room up. What goes beyond is cut. A line under
      the field then says so, and to type a longer text in the prompt. It stands under the answer that was cut last.
      While the keyboard is in the field, letters that were not kept can still stand there. Once it leaves, by a key, a click or Escape,
      it is drawn anew under another key and shows what was kept, which is nothing when no room was left. With its old
      key it would go on showing the letters that were not kept (tested).
    - **The whole list with its answers: 99,500.** Only a list near its longest gets there. It then gives up the marks
      of sent and removed answers, the oldest first, and after them the texts that rule 5 keeps. An answer that was
      not sent is never given up. Without its mark a question no longer says when it was answered, and an older copy
      of the answer could come back.
    - **Answers do not count towards the 90,000** that TCW-271 allows for questions: not when Claude adds one, not when
      it closes one as assumed, and not when questions are brought back.
    - **Joining never cuts.** With 5,000 characters in each of two terminals, both have 10,000 afterwards. From then on
      an answer can be changed up to the length it has, and is cut only beyond that. Only when the joined list would
      pass 99,500 does a terminal leave the other's answers out. That takes more than 8,000 characters of answers and
      a list of questions near its longest.
    - The plan's first step draws and saves the longest list before anything is built on it.
- **What `/tcw-questions back` brings** besides the questions that wait: closed ones with an answer that was not sent,
  also when no question waits. It names them apart. That an answer was sent, and the text that rule 5 keeps, stay
  behind: the new conversation did not get that message, so the question is one to answer there. When there are
  answers here that were not sent, and the brought ones would take them past 8,000, it brings nothing and says why, as
  for a list that gets too long. Nothing is lost: after sending or removing the answers here it works. Without such
  answers here, the length of the brought ones does not make it refuse, since there would be nothing to send or
  remove. Two terminals can have joined more than 8,000.

**4. Putting them in the prompt.** All answers go as one text, each on its own line, in the order shown:

```text
1.1. Yes
1.2. Only the finance team
```

- Line breaks inside an answer stay, and blanks around it go. A pasted text of several lines works in a field
  (tested).
- An overruled assumption has the same form, such as "2.2. No, call it Prices". Claude's note already tells it that
  the question was assumed.
- **Text already in the prompt** is kept, and the answers follow on a new line. If the lines put there before
  still stand whole and unchanged, the new ones take their place. So putting twice, or changing an answer in
  between, gives no second copy, and text on lines of its own stays, as does a long pasted text shown as
  `[Pasted text #1 +39 lines]`. If the person added something on one of these lines, nothing is replaced, and the new lines
  follow after what is there (all tested). To do this the mod reads the prompt box, only when 1 is typed. The
  guide says so.
- **Why 1 and not Enter.** Filling the prompt gives it the keyboard, also when the view is left open (tested in
  four set-ups). With a button, a second Enter then sent the message unread. Waiting until Enter was let go rests
  on the time a keyboard waits before it repeats a key, which people set, from 0.2 to about 2 seconds. With 1 it
  cannot happen: Enter held down in the top line for 0.25, 0.5 and 1 second and then repeated put nothing in the
  prompt and sent nothing, in six set-ups.
- **The text in the prompt ends with a line break,** also when it took the place of an earlier one. A second 1, or a held
  one, is typed in the prompt, since that has the keyboard by then. Without the break it changed the last answer: "1.3. 10"
  became "1.3. 101" and was sent so. Now it stands on a line of its own, where it is seen and changes no answer. When the
  person leaves it there, the message has a line "1", which counts as no answer. Claude Code takes a line break at the end
  away when it sends, so the model gets the same text as without it (all tested).
- Then the box or the whole window closes, and the person sees the prompt with their text. Beside the chat the view
  stays, and its top line says "2 put in the prompt, not sent yet. Prompt empty? Press 1 again." Under it stands
  how to come back, by Ctrl+X, then Tab. _Added 2026-12-24:_ that line was left out there while it said to empty the prompt.
- **When Claude Code refuses the text,** as it does while a permission question waits (tested), the view stays,
  and the top line says "Claude Code did not take them now. They are kept here. To try again, press 1". When
  Claude Code cannot say whether the text arrived, the view stays too, and says to look in the prompt first.

**5. After sending.** An answer counts as sent when a message of the person's has a line that starts with its
question's number and a point, such as "1.2. Only the finance team". "What do you mean by 1.2?" and "version 1.2" are
no such lines, and leave the answer as it is, also when the prompt was emptied before (tested).

- A question that waits counts as answered too when nothing was in its field, as after an answer by number in the
  chat. The view then says when, and does not start there. A closed question without an answer is left as it is.
- What was typed in the last second before the message is kept first, so that it counts as sent with the rest.
- The field is then empty, and the question says "You answered this at 14:05. Claude has not closed it yet." until the
  agent closes it. If the agent leaves it open, because the answer was unclear, the person can answer again.
- **When more than 100 questions are answered and not closed,** each of them says only "Sent at 14:05." Claude Code
  draws at most 100,000 characters of a view, and the longer line, which is not stored, could take a long list past that.
- **When the person changed the line in the prompt,** or typed another answer with that number by hand, it counts
  as sent too, since the question was answered. The question then also shows the text that was in its field: "Your
  message did not have what was written here: Only the finance team" (tested). So nothing goes without a word, with
  one exception: a question that Claude had closed already leaves the view then, and its text goes with it.
- An answer whose line the person took out before sending stays, as not sent (tested).
- When Claude Code drops the message, for instance because a hook refused it, nothing counts as sent. `noteAnswers` in
  `hooks/mod/notes.ts` already makes that check for its own note.
- A message sent while Claude works counts in the same way (tested).
    - **A limit:** Claude Code keeps such a message waiting, and Up brings it back to the prompt. When the person then
      empties the prompt, the question still says "You answered this at 14:05", and the view has no copy of the text.
      Keeping every sent text would take from the same 8,000 characters. The person had the text in the prompt and
      removed it there, and the question stays open and can be answered again. The guide says so.

**6. One function writes the prompt box.** `putInPrompt` in a file of its own, `hooks/mod/prompt.ts`, is the only
code that calls `$.prompt.fill` and `$.prompt.read`. It takes a text and the text it put there before, and gives
one of three results: it is in, Claude Code refused it, or Claude Code did not say. TCW-282 uses it for its
message. Its rule 3 let the view stay open so that a second Enter sends nothing. That does not hold (rule 4), so
its spec was corrected on 2026-12-23 to use 1 as well.

TCW-270's criterion 15 forbids `$.prompt.fill`, and TCW-271's and TCW-272's criterion 14 repeat it. It changes to:
`claude plugin validate` lists no `$.prompt.submit` and no `$.session.send`, and lists `$.prompt.fill`, with
`putInPrompt` as the only function that makes it. That command prints the names of the functions that make a call
(tested). `REFUSED` in `scripts/test_mod.py:32` loses `$.prompt.fill`, and `problem_with` gains the check, which
holds `$.prompt.read` to the same rule. It goes by the function's name, so a test also checks that the mod declares
`putInPrompt` once.
`tests/test_test_mod.py:20` keeps the two other calls, and gains three cases: through `putInPrompt` passes;
through another name, or that one and another, is refused; with no name is refused.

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
- **A button, with a wait until Enter is let go.** Rule 4 says why not.
- **Escape puts the answers in the prompt.** It needs no line at the top. But a person who only wants to look at
  the chat would find text in the prompt, and beside the chat no event of 2.1.299 says that the view was left.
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
- **S-4, S-7:** answers belong to a session's list. Rule 3 says what holds for one conversation in two terminals.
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
   sizes the top line is too. Every key the view names does what it says.
2. In the same set-ups, with the keyboard alone: 1.1 is answered, 1.2 passed over with Down, 1.3 answered, 1.1
   changed and 1.3 emptied. Typing 1 in the top line puts exactly the changed 1.1 in the prompt. Nothing was sent.
   In a box of six rows the chosen question says from the start how the answers get to the prompt.
3. With 12 questions, each with 20 lines of background, Down and Enter go through all of them. Each time the chosen
   question's text and field are on screen, and no other question shows its background. The last line of the first
   and twelfth background can be read with the keyboard, in the old versions too.
4. While a person types 36 letters into 2.1, one every 0.2 seconds, the agent in turn closes 1.1, closes 2.1, and
   adds 1.4 and 3.1. All letters are in 2.1 each time, and none is in the prompt. The same holds in 2.1.299.
5. In a list of 160 questions, 90,000 characters without its answers and 99,000 with them, and in one of 900 short
   questions, 40 letters typed at once are all in the field, and the last question can be answered, in the old versions and the newest.
6. Two answers are there after each of: Escape and opening again; `/exit` and `--continue`; `/clear` and
   `/tcw-questions back`; `/clear` and `/resume`; `/reload-plugins`; and a kill two seconds after the last key. In
   all but the last, the second one was still being typed. After Escape the strip's first row says "2 answers not
   sent".
7. The agent closes 1.1, which has an answer, and every other question, and then 24 later ones. 1.1 keeps its text
   and answer, the strip says "1 answer not sent", and after `/clear`, `/tcw-questions back` brings it back with
   both. It goes once the answer is sent or removed. No note, tool's answer or text after a compaction names it as
   waiting. When 1.1 is the only one left, `/tcw-questions back` says that its answer is back, and the file has it.
8. With "Also, thanks." in the prompt, the answers follow on a new line. After an answer was changed and put again
   there is one copy, and text on lines after it is still there. After " thanks" was typed behind "1.1. Yes" and
   1.1 changed to "Yes!", the prompt has "1.1. Yes thanks" and, on the next line, "1.1. Yes!". A pasted text of 40
   lines reaches the model whole.
9. In the three sizes and the old versions, Enter is held in the top line with two answers written: pressed once,
   then, after a first pause of 0.25, 0.5 and 1 second, every 0.03 seconds for a second. The prompt stays empty
   and nothing is sent. Then 1 puts the text in once, and one Enter sends it.
10. While a permission question waits, 1 leaves the prompt as it was, the answers stay, and the view says
    so.
11. The request to the model after sending is the same as when the same text was typed by hand. No request holds an
    answer that was not sent, also after `/compact` and after a tool of TCW-271 was called.
12. 1.1, 1.2 and 1.3 are put in the prompt, the line of 1.2 is changed and that of 1.3 taken out, and the message
    is sent. 1.1 says when it was answered, with an empty field. 1.2 says so too, and shows the text it had. 1.3
    has its answer, as not sent. When the prompt is emptied instead, "What do you mean by 1.2?" and "version 1.2"
    change nothing. A message that a hook refuses changes nothing either.
13. An answer to an assumed question is put in the prompt in the same form.
14. A pasted answer of three lines keeps its lines. One of 9,000 characters is cut to what the 8,000 leave, 7,920, the view says so, and
    the question file can still be read. What is typed in two more questions then is not kept, and neither shows it once
    it was left. After 120 answers were sent, one of 7,000 is not cut. With 5,000 characters
    in each of two terminals, both have both, and putting one other letter in place of another in an answer of 3,000
    cuts nothing. With the longest list and 7,900 characters of answers, a message that answers all other questions
    by hand leaves a file that can be read, with those 7,900. Claude can still close a question as assumed.
15. While the view is on screen in any size there is no strip, and it is back when the view closes.
16. TCW-270's criterion 15 holds as rule 6 words it, and nothing under `skills/` or `tcw/` changes. The texts
    TCW-271 gives Claude are unchanged.
17. After 1 is typed the box and the whole window are closed, the prompt has the keyboard, and the strip says that
    the answers are in the prompt, are not sent, and what to type if the prompt is empty. Beside the chat the view is still open, and
    its top line says it.
18. An answer sent while Claude works reaches the model with exactly one note, and counts as sent.
19. With one conversation open in two terminals, the agent in the first adds a question. An answer typed in the
    second leaves that question in the file. With the same list in both, 1.1 is answered in the first and then 1.2 in
    the second: after both are closed, `--continue` shows both answers. An answer sent in the first is not "not sent"
    in the file after the second saves one, also when 1.1 and 21 later questions were closed in between. The same
    holds in one terminal after going back to before the message. An answer whose file could not be written is there
    after the end of the session. After going back, an answer typed before any message is there after
    `/exit` and `--continue`.
20. `/tcw-questions back` that would take answers here that were not sent past 8,000 characters brings nothing back,
    says why, and works after those were removed. In a new session without answers it brings 10,000 characters of them. Near 90,000 characters of questions, answers alone do not make it refuse.
21. The guide says how to answer in the view, that answers are kept in the question file as plain text, that the
    mod reads the prompt box when 1 is typed, what going back does, and what older versions lack.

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
| 17  | M, H | -   | -    | M, H | -    | -   |
| 18  | -    | -   | -    | -    | M, H | -   |
| 19  | -    | -   | M, H | -    | -    | -   |
| 20  | -    | -   | M    | -    | -    | -   |
| 21  | P    | P   | P    | P    | -    | -   |

## Risks

- **A field is remembered by its place.** Any later change to this view that adds something to choose above a field
  brings the fault back. Criterion 4 and a test of the order guard it.
- **A dialog takes the keyboard.** Beside the chat and in the box, a permission question that comes up while someone
  types waited until they left the view (tested). That holds in 2.1.358 once a letter was typed in a field.
- **A permission question can be answered by accident.** While Claude works, or a subagent in the background does, such a
  question can take the keyboard from the view, and Enter or 1 then answers it with "Yes". In 2.1.358 that is so with
  nothing typed, or after Up and Down alone; in 2.1.299 and 2.1.325 after typing too. In `/tcw-browse` and
  `/tcw-work-item` Enter does the same (tested on 2026-12-24 in the box and beside the chat, those two in 2.1.358 only, and
  not with a subagent). The guide says so. TCW-282 holds the question back while keys are pressed in the view, for all
  views, as its first step. In the whole window this was not tried.
- **A line that starts with a number and a point may be no answer,** such as "1.2. What would that cost?". The
  field is then emptied, but the view shows its text until the agent closes the question.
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

Run again on 2026-12-23 after the review, with the design as it stands here. The output is kept with the trial's
programs, outside the repository:

- Enter and 1 held, as in criterion 9: the box at 200x50, the whole window at 80x24 and beside the chat at 160x50
  in
  2.1.357, the box and six rows at 80x24 in 2.1.299, and the box at 80x24 in 2.1.325.
- Reading a background of 20 lines, as rule 2 says.
- Escape, `/exit` and `/resume`: the box at 200x50 and the whole window, and the box in
  the old versions. A kill two
  seconds after the last key: 2.1.357, 2.1.325 and 2.1.299.
- After `/clear`, `/resume` and a kill, `--continue` opened the cleared conversation in 2.1.299 and 2.1.325.
  `/tcw-questions back` brought all three answers back there.
- 36 letters typed into 2.1 while the agent closed 1.1, added 1.4 and closed 2.1: the three sizes, 2.1.325, and
  both displays of 2.1.299.
- What counts as sent, 24 later closings and `back`: 2.1.357, and the box in 2.1.299. Two terminals, sending while Claude works, and added text: 2.1.357.
- Beside the chat in 2.1.357, Ctrl+X, Tab went into the view also with text in the prompt.

Tried on 2026-12-23 after the review of the plan: the rules for joining and the limits, as functions in a copy of
TCW-274's mod at `31ce767b3`, with 25 tests, each rule broken once; its own tests for the list, its file, the notes, the
strip and the pane passed with them. 60 rounds of random changes in two lists gave at most 98,826 characters, and
joined alike in both directions.

Tried on 2026-12-23 as the first step of the building, with the prototype, at 80x24:

- **The longest list** was drawn at once in the box and in the whole window, in 2.1.299, 2.1.325 and the newest: 160
  questions of 89,983 characters without answers and 99,356 with 7,800 characters of answers and marks. 40 letters
  typed at once were all there, the last question was reached and answered, and all of it was read back from the file
  after `/exit` and `--continue`. The same held for 42 questions with long backgrounds (98,387 characters), and for
  160 of which 159 had been answered and not closed.
- **Where Claude Code stops drawing.** It draws 100,000 characters of a view and leaves out the rest, with a line in the
  chat that says so. The line "You answered this at 14:05. Claude has not closed it yet." is drawn and not stored, so
  a list of several hundred questions that were all answered and none closed can pass that. In 2.1.299, 2.1.325 and
  the newest, 800 short ones and 250 of 270 letters were drawn whole, and 900 short ones, 300 of 220 letters and 450
  of 120 letters were not. In the two old versions the questions after that point cannot be reached.
- **Page Down in a field** did nothing in 2.1.334, 2.1.335 and 2.1.336, in the box and in the whole window, and
  scrolled in 2.1.337 and the newest. In `/tcw-browse` it did nothing in 2.1.334 and 2.1.336 either.

Found on 2026-12-24 while the view was built, in 2.1.358 unless said otherwise:

- **Claude Code 2.1.358 refuses to keep a value of more than 100,000 characters,** and counts one more for each object
  in it. The mod is not told in a way that the person sees. So `sizeOf` counts one more for each question and each
  answer. 2.1.299 and 2.1.325 have no such limit on what they keep.
- **The lists of several hundred answered questions** that were cut off before are drawn whole with the shorter line. The
  implement round has the numbers.
- **Claude Code does not tell a mod that a view was closed by the mod itself.** The strip then stayed away, so the mod
  notes it.
- **A long answer was drawn as one row that ended in "…"** from 2.1.337 on, also while it was typed, so the person did not
  see what they wrote. It happens where a field stands in a part that scrolls by itself and has a space at its right.
  The questions have no such space now, and beside the chat in a narrow window Enter is named with one word, "next".
  A field without the keyboard still shows one row.
- **An answer near 8,000 characters in 2.1.325, at 80x24,** leaves some rows of its text at the bottom of the list, over what
  stands there. It can hide the line that says it was cut.
- **When the keyboard comes back to the view** beside the chat, it is in the question it left, and `ui.focus` says so, in
  2.1.299 too.

Found on 2026-12-24 after the review, in 2.1.358 and 2.1.299, in the box at 200x50 and at 160x50 in fullscreen display
mode:

- **A field keeps the letters typed in it when it is drawn with the text it was given before,** also when none of them
  were kept. Under another key it shows what it is given. The implement round 2 has the sessions.

Before the building, not tried in a live session: an answer past 8,000 characters with `back`, Claude Code not saying whether the text arrived, a real
model, the desktop app, VS Code, Windows, Linux, the limit of 8,000 characters, an answer after `/compact`, and an
answer whose question gets a new number when it is brought back.
