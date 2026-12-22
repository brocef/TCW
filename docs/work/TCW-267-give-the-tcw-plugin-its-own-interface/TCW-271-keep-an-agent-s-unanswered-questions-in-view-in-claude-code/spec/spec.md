# Spec — Keep an agent's unanswered questions in view in Claude Code

Terms: a **mod** is plugin code that runs inside Claude Code and can draw in its interface.
A **pane** is the area a mod opens for its own content. The **strip** is the few rows a mod
may draw directly above the prompt box. D1 to D8 are the shared decisions in TCW-267's spec.
"Tested" means a run described under [Notes](#notes).

## Capability changes

- **New:** `plugin/keep-open-questions-in-view`.
- **Changed:** `plugin/turn-the-interface-off`, which gains a third setting.
- **New taxonomy:** the Vocabulary term `open-question`.
- **Changed taxonomy:** the Feature `claude-code-interface` (added by TCW-270) links to it.

## Problem

- TCW tells agents to ask, and nothing keeps what they asked. The request stage says "Ask
  the user what is unclear" (`tcw/work/prompts/request.md:53`), and the qa stage says to ask
  the person for a verdict (`tcw/work/prompts/qa.md:47`). Later replies and reports push the
  question out of sight.
- A subagent's question reaches the person only if the main agent repeats it.

## Goals

1. Open questions stay in view: as many as fit the window, and a count of all.
2. A person can answer several questions at once, by number, in the chat or in the pane.
3. A person can see, and overrule, what an agent assumed.
4. A number means one question for the whole session.

## Non-goals

- Finding questions in the text of a reply by program. That would also list rhetorical
  questions, and one question once for each reply.
- Claude Code's own question dialog. It waits on screen, so it does not scroll away, and
  what it asks is not listed.
- Answer buttons for a question's options. TCW-273 draws choices.
- Instructions, in any harness, on when to ask or how to word a question (TCW-269).

## Design

**1. Where it runs.** It is part of TCW-270's mod and starts under the same conditions: a
TCW project, a session with a screen, and the `interface` setting on. A new setting,
`questions`, on by default, turns off this part alone: no tools, no strip, no command and no
instructions to the agent. The mod uses only events that Claude Code 2.1.299 knows, since
that version refuses a whole mod that names one it does not (tested).

**2. The agent's tools.** Both are loaded from the start of the session, and answer at once,
so no agent ever waits.

- `ask_questions` adds one or more questions to one group. It takes the group's title, or
  the number of an existing group, or both to make a group inside that one. Each question
  has one line of text and, optionally, background in Markdown, the work item it is about,
  and an assumption the agent has already gone ahead on. The call returns the numbers.
- `close_questions` closes one or more by number, each as **answered**, **withdrawn** or
  **assumed**. "Assumed" needs the assumption in words. A question with an assumption, given
  then or when it was asked, stays in the list as assumed until it is closed as one of the
  other two.

The mod answers these calls before Claude Code's permission check, so neither ever stops to
ask for permission (tested in the default, auto and plan modes). They change only the list.
A person's deny rule still removes a tool (tested).

**3. Numbers.** A question's number is its place in nested groups, such as 3.1.2. Questions
and groups inside one group share one count, which only goes up. Closing leaves a gap. Two
agents asking at the same moment get different numbers (tested). Going back to an earlier
point in the conversation restores the list as it was then, but not the counts, so a number
seen before is not given again (tested).

**4. What makes agents use it.** The tools' descriptions, and a short section in the main
agent's system prompt. A subagent gets the tools and not the section (tested), so the
descriptions hold all it must know. Together they say:

- Put a question for the person in the list when it first comes up. In the reply, give its
  number and a few words, and do not repeat open questions at the end of later replies.
- When going ahead without an answer, record the assumption.
- When the person answers, close the question before doing anything else. If an answer
  covers only part, close the question and ask the rest as a new one in the same group. If
  an answer is unclear, leave it open and say what is unclear, by number.
- A subagent names its numbers in its report, and the main agent does not ask them again.
  The main agent passes an answer on to a subagent that is still running.
- When the person has said to go on without them, use the list and never the dialog.
- This project's own instructions on whether, when and how to ask come first.

The last line is how a project keeps control: its `CLAUDE.md` or stage instructions can say
not to use the list. It cannot turn the setting off for everyone, because Claude Code
ignored a plugin's options in a project's own settings files (tested).

**5. Answering in the chat.** The person types, for example, "10.1. Yes 10.2. No, because
…". The mod finds the numbers, and sends the agent a note with the message, which Claude
Code does not show to the person. For each number found, the note gives the question, who
asked it, and its state, and reminds the agent of rule 4's third point. So it knows what
10.1 was even after compaction (Claude Code replacing earlier messages with a summary).

- A question's number counts wherever it stands as a word of its own, for closed questions
  too. A top-level group's number counts only at the start of a line and followed by `.`,
  `:` or `)`, since a plain "3" is usually not a group. It stands for its open questions.
- A message with no such number gets one line naming the open numbers. The first message
  after compaction gets the number and text of every open and assumed question.
- A message typed while Claude is working gets the note too (tested). One from a program,
  such as a finished subagent's report, does not.
- The mod never closes a question itself, because "10.2. What would that cost?" holds the
  number and is no answer. A question the agent forgets to close stays in view.

**6. The strip.** With any question open or assumed, the strip shows one line with both
counts and the command `/tcw-questions`, then the open questions by number, one line each,
cut to the width, with the asker's name if a subagent asked. It takes at most half of the
rows Claude Code allows it, and never more than 6. With one row, the first line shows alone.
It says how many questions are left out. The strip is not drawn while the pane beside the
chat shows the list. Ctrl+X then Ctrl+A, Claude Code's own keys, hides it.

**7. The pane.** `/tcw-questions` opens the list in TCW-270's pane, with its size rules:
beside the chat where there is room, otherwise the whole window. It works while Claude is
answering. It shows groups with their titles, and each open question with its number,
background, asker and item, then the assumed ones, each with its assumption. Choosing an
item opens it, and `b` returns.

- Each question has a field for an answer. Enter keeps the answer and moves to the next
  field. Up, Down and Tab move between fields. In a field, letters are text, so TCW-270's
  single-letter keys work only outside one.
- Enter in an empty field, or the button at the top, "Put 2 answers in the prompt", adds a
  line such as `10.1. Yes` for each answer after any text already in the prompt box, closes
  a pane that takes the whole window, and gives the prompt the keyboard (tested). The person
  can edit the text, and presses Enter. Nothing is sent without that (D1).
- Answers not yet put in the prompt are kept while the pane is closed, until Claude Code
  exits or the agent closes the question. If Claude Code refuses the text, they stay, and
  the pane says so.

**8. Items waiting for a person.** Below the questions, the pane lists up to 20 items that
D7 counts as waiting, and says how many more there are. They come from the list TCW-270
already keeps: items at inbox, and, for an item with a ticket key, those at request or qa,
the stages Jira keeps (`EXTERNAL_STAGES`, `tcw/work/jira/backend.py:71`). They have an ID,
so they get no question number. The strip never mentions them: this repository has 13 today,
and a line that is always there stops being read.

**9. What is kept.** The list is stored with the conversation. It survives resuming and
compaction, and `/clear` starts an empty one numbered from 1 (all tested). Claude Code
stores it as plain text in the session's own file, and TCW writes no file. Claude Code
allows 100,000 characters for it. A question's text is limited to 300 characters and its
background to 2,000. When the list passes 90,000, the oldest answered and withdrawn
questions lose their text but not their numbers. If that is not enough, `ask_questions`
refuses and tells the agent to ask in its reply.

Claude Code 2.1.299 cannot keep such data, so there the list does not survive resuming
(tested). The guide says so, with the first version found to do it.

**10. Without a screen or a person.** Under `claude -p` there are no tools, no section and
no note. An unattended run at a screen lists its questions and assumptions and goes on. It
still writes its decisions down as `tcw/work/procedures/unattended-work.md` says.

### Measuring

How often agents ask in prose instead is measured before the implement round is accepted,
over at least ten sessions with a real model, holding at least 20 questions. At least three
sessions manage two or more subagents. `evals/` cannot do this as it is: it runs `claude -p`
(`evals/run_evals.py:160`), where the mod does not start.

- A new script, `evals/prose_questions.py`, reads session files named on its command line.
  It prints each sentence of a reply that ends in a question mark, outside code and
  quotations, and marks those that name a listed number.
- A reviewer decides which of the rest needed the person's answer. A repeated question
  counts once.
- The round gives the listed count, the prose count and the prose share, for sessions with
  and without subagents, and no text from the sessions.
- If the share is over one in five, the requester decides before qa whether to add a
  reminder to the agent after a reply that asks in prose.

### Alternatives considered

- **Closing a question when its number appears in a message.** Rule 5 says why not.
- **Opening the pane when a question arrives.** In a small window it would cover the chat,
  and D6 forbids it.
- **A key in TCW's configuration for the instructions.** It would compete with TCW-269.

## Abstraction litmus test

No new operation. The list is session data in one harness, and stays out of the model.
Waiting items come from `tcw work list`, which both backends answer.

## Use cases

- **UC-1:** no configuration. No new `tcw` command runs.
- **UC-3, UC-4, UC-6:** one list for the session, whichever project a question is about.
  Items open as in TCW-270.
- **UC-5:** waiting items come from a list that holds only this project's tickets.
- **UC-2, UC-7, UC-8:** no change.
- **S-1:** the note to the agent says nothing about who decides.
- **S-2:** Codex and Pi see none of this, and no shared text names the tools.
- **S-3:** both backends. On the filesystem only the inbox counts as waiting (D7).
- **S-4, S-7, S-10, S-11, S-12:** no file, git or program is used.
- **S-5, S-6:** the setting is the person's own. Rule 10 covers unattended runs.
- **S-8:** if items cannot be read, the pane says why.
- **S-9:** rules 1 and 9.
- **S-13:** a project with no work items gets the question list alone.

This answers the checklist's questions, and adds no setup.

## Acceptance criteria

1. With `questions` off, with `interface` off, under `claude -p` and outside a TCW project,
   a request to the model holds neither tool, nor the section, nor a note.
2. In the default, auto and plan permission modes, a call to either tool shows no permission
   question. With a deny rule for a tool, the model is not offered it.
3. After groups 1, 1.1 and 2 are made, a question in 1.1 is closed and another added, every
   earlier number is unchanged and the new one is unused. The same holds after resuming,
   after compaction, and after going back to before the last question.
4. Two subagents and the main agent, asking two questions each at the same time, get six
   different numbers, and the strip names each subagent.
5. A message "10.1. Yes 10.2. What would that cost?" gives the agent one note with both
   questions' text, askers and states, when idle and while Claude is working. The mod closes
   neither. "Python 3.12" and "take 3 of them" name no question, with groups 1 to 3 present
   and no question 3.12. The first note after compaction is as rule 5 says.
6. A question closed as assumed shows its assumption in the pane until it is closed as
   answered or withdrawn. Closing as assumed without words is refused with the reason.
7. With 12 open questions the strip is at most 3 rows at 80x24, and 6 at 160x50. At 40x12 it
   is one row. With none open or assumed, nothing is drawn.
8. With 12 open questions at 80x24, using only the keyboard: `/tcw-questions`, answer the
   first and the ninth, and put them in the prompt. The prompt box holds two lines, each
   opening with its number, and nothing is sent. The same works at 160x50.
9. Text already in the prompt box stays, with the answers after it. An answer kept in a
   field is still there after Escape and opening the pane again.
10. In a Jira project the pane lists exactly the items at inbox, request and qa, and in a
    project on files only those at inbox. A pytest test fails when the mod's stage names
    differ from `EXTERNAL_STAGES`.
11. `/clear` empties the list and the next question is in group 1. A resumed session shows
    the list as it was, in the newest Claude Code.
12. In Claude Code 2.1.299, `/tcw-work-item` still works, a question can be asked, shown and
    answered, and the guide says what that version lacks.
13. At 90,000 characters an answered question loses its text and keeps its number, an open
    one loses nothing, and a list full of open ones refuses the next question with a reason.
14. `claude plugin validate` lists no `$.prompt.submit` and no `$.session.send`. Nothing
    under `skills/` or `tcw/` names either tool.
15. The implement round holds the counts [Measuring](#measuring) asks for.

### Coverage

"M" is a test of the mod's own, "P" a pytest test, "H" a check by hand recorded in the
implement round. "-": the criterion does not reach the rule. Nothing is built, so no line is
cited.

| #   | 1    | 2   | 3    | 4   | 5    | 6    | 7    | 8    | 9    | 10  |
| --- | ---- | --- | ---- | --- | ---- | ---- | ---- | ---- | ---- | --- |
| 1   | M, H | M   | -    | M   | M    | M    | M    | -    | -    | H   |
| 2   | -    | H   | -    | -   | -    | -    | -    | -    | -    | -   |
| 3   | -    | M   | M, H | -   | -    | -    | -    | -    | M, H | -   |
| 4   | -    | M   | M, H | H   | -    | M    | -    | -    | -    | -   |
| 5   | -    | -   | M    | M   | M, H | -    | -    | -    | M    | -   |
| 6   | -    | M   | -    | -   | -    | -    | M    | -    | -    | M   |
| 7   | -    | -   | -    | -   | -    | M, H | -    | -    | -    | -   |
| 8   | -    | -   | -    | -   | -    | -    | M, H | -    | -    | -   |
| 9   | -    | -   | -    | -   | -    | -    | M, H | -    | M    | -   |
| 10  | -    | -   | -    | -   | -    | M    | M    | M, P | -    | -   |
| 11  | -    | -   | M    | -   | -    | -    | -    | -    | H    | -   |
| 12  | H    | H   | -    | -   | H    | H    | H    | -    | H    | -   |
| 13  | -    | M   | M    | -   | -    | -    | -    | -    | M    | -   |
| 14  | P    | P   | -    | P   | -    | -    | M    | -    | -    | -   |
| 15  | -    | H   | -    | H   | -    | -    | -    | -    | -    | H   |

## Risks

- **Agents may still ask in prose.** A mod can only ask an agent to use a tool. The author
  of CC-Docket, a similar mod, reports the same (its `docs/limits.md`). No real model was
  used here, so how often is unknown.
- **An agent may close a question wrongly**, or forget to.
- **A number can repeat in one case:** after going back in the conversation and then
  restarting Claude Code, since the counts of rule 3 last only while it runs.
- **TCW-270's criterion 15** forbids filling the prompt box. This item lifts that for
  `$.prompt.fill` alone, as D1 allows.

## Notes

Tested on 2026-12-22 with a throwaway mod in Claude Code 2.1.356 (2.1.299 where named), in a
simulated terminal, with clean settings and a stand-in for the model.

- A tool answered at the event `tool.run` met a permission question in the default mode, and
  the safety check in auto mode. At `tool.call` it met neither.
- Claude Code allowed the strip 7 rows at 80x24, 20 at 160x50 and 1 at 40x12.
- With 12 questions, answers to the first and ninth were typed with the keyboard and put in
  the prompt as two lines, at 80x24, and at 160x50 after text already there. Nothing was
  sent until Enter.
- 2.1.299 refused a mod naming `tool.run`. Without that, asking, the strip and answering
  worked, with the pane in a small box. The list was gone after resuming.
- An option set off in the person's settings removed the tools. In a project's
  `.claude/settings.json` or `settings.local.json` it had no effect. The mod was loaded from
  a folder, not installed.
- Not tried: the desktop app, VS Code, teammates in terminal windows of their own, and any
  real model.

CC-Docket was read at commit `7074578`, and not run.
