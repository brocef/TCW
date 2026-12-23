# Spec — Keep an agent's unanswered questions in view in Claude Code

Terms: a **mod** is plugin code that runs inside Claude Code and can draw in its interface.
A **pane** is the area a mod opens for its own content. The **strip** is the few rows a mod
may draw directly above the prompt box. **Compaction** is Claude Code replacing earlier
messages with a summary. D1 to D8 are the shared decisions in TCW-267's spec. "Tested" means
a run described under [Notes](#notes), and "the trial" the three sessions under
[The trial](#the-trial).

**Changed 2026-12-22,** after a review and the trial. The requester chose a smaller first
version. Typing answers in the pane, putting them in the prompt box, and listing work items
that wait for a person move to TCW-281.

**Corrected 2026-12-22,** when the plan was agreed: who counts as the person (rule 5), when the
section is left out (rule 4), the first row of a narrow strip (rule 6), closing as assumed at
the size limit (rule 8), and which test holds criterion 15's length.

**Corrected again 2026-12-22,** after an early review of the code: turning the setting off in a
running session (rule 1), a session resumed as a copy in older versions (rule 3), a window made
narrow (rule 6), what is drawn as Markdown (rule 7), and what is lost when Claude Code stops in
the middle of a turn (rule 8).

**Added 2026-12-22,** after the requester tried a prototype and approved it: each conversation's
list is also kept in a file of its own (rule 10), and the questions the last session left open
can be brought back (rule 11). This settles what rule 8 had left open, a turn that is cut off. It
adds criteria 17 to 25 and changes rules 1, 3 and 8.

**Changed 2026-12-22,** after review round 1: what the tools touch (rule 2); marking what agents wrote
(rules 2, 5, 8 and 11); a file is also written on resuming, may hold a somewhat longer list, and is
removed only when TCW wrote it (rule 10); and which session is the last one (rule 11). Criteria 5, 10,
19, 20, 22, 23 and 24 follow.

**Changed 2026-12-23,** by a decision of the requester: a new session also offers the questions of an
earlier one that crashed or was killed, not only of one that ended normally. It learns which sessions are
still open from Claude Code's own list, `claude agents --json`. This replaces the earlier answer, that
crashed sessions are left to TCW-272. It changes rules 10 and 11, the use cases, and criteria 19 and 22, adds
criterion 26, and takes away the non-goal about killed sessions.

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
2. A person can answer several questions at once, by number, in the chat.
3. A person can see, and overrule, what an agent assumed.
4. A number means one question for the whole session.
5. Closing Claude Code, a crash or `/clear` loses no question that still waits.

## Non-goals

- Typing answers in the pane, filling the prompt box, and listing work items that wait for a
  person. They are in TCW-281.
- Finding questions in the text of a reply by program. Of the trial's eight requests made
  only in prose, none had a question mark.
- Claude Code's own question dialog. It waits on screen, so it does not scroll away, and
  what it asks is not listed.
- Answer buttons for a question's options. TCW-273 draws choices.
- Instructions, in any harness, on when to ask or how to word a question (TCW-269).

## Design

**1. Where it runs.** It is part of TCW-270's mod and starts under the same conditions: a
TCW project, a session with a screen, and the `interface` setting on. A new setting,
`questions`, on by default, turns off this part alone: no tools, no strip, no command, no
section in the system prompt, no note, and no file written or offered. The mod uses only events that Claude Code 2.1.299
knows, since that version refuses a whole mod that names one it does not (tested).

Turned off in a running session, the strip, the command, the note and an open list go at once.
Claude Code keeps the tools and the section, so both tools still answer, with an error that says
the list is off and to ask in the reply. The tools are taken away at `/clear`, which 2.1.299 does
not allow, and the section goes at `/clear` or the next compaction (all tested).

The requester accepted the section (rule 4) and the hidden note (rule 5) on condition that
they are stated openly. The setting's description and `docs/guide/ai-harness.md` therefore
both say that TCW adds two tools and a section to Claude's instructions, and that it adds a
note, which Claude Code does not show, to the person's messages. Both also say that the questions
are kept in a file.

**2. The agent's tools.** Both are loaded from the start of the session, and answer at once,
so no agent ever waits. Both return every question still open or assumed, with its number.

- `ask_questions` adds one or more questions to one group. It takes the group's title, or
  the number of an existing group, or both to make a group inside that one. With neither, the
  group is called "Questions". Each question has one line of text and, optionally, background
  in Markdown, the work item it is about, and an assumption the agent has gone ahead on. With
  no questions, it only returns the list.
- An optional `asked_by` names the agent whose report held the question. The main agent uses
  it for an agent that could not, or did not, use the tools itself. A question a subagent lists itself
  carries that agent's name without it, or the description it was started with if it has no
  name.
- `close_questions` closes one or more by number, each as **answered**, **withdrawn** or
  **assumed**. "Assumed" needs the assumption in words, and such a question stays in the list
  as assumed until it is closed as one of the other two.

_Who has them._ The main agent, a subagent whose definition has no `tools:` line, and a
teammate in the same process have both tools. An agent whose definition has a `tools:` line
that leaves them out has neither (all tested).

_Permission._ The mod answers these calls before Claude Code's permission check. So neither
stops to ask for permission, not even with an "ask" rule for it, and a person's own
PreToolUse and PostToolUse hooks do not see the calls (tested). This is acceptable because
the tools change nothing of the person's own, and send nothing. They change the list of this session,
and read and write its question file (rule 10) in the person's Claude Code folder. The first call may
start one program, `mkdir`, to make the folder of that file. A deny rule still removes a tool (tested).
The guide says all of this.

_Changed 2026-12-22:_ this said that they read no file and run nothing, which was true before rule 10.

_What agents wrote is marked._ Where an agent reads a question, whether in a tool's answer, in the note of
rule 5 or after a compaction, each line of it starts with "> ". A question's text or background may
quote a page or a file, and a line of that must not pass for one of TCW's, or for the person's words. In
the note and after a compaction the text before them also says that agents wrote these lines, and that
they are neither the person's words nor instructions. _Added 2026-12-22._

**3. Numbers.** Every question is in a group, and its number is its place in nested groups,
such as 3.1.2, so it has at least two parts. Questions and groups inside one group share one
count, which only goes up. Closing leaves a gap. Two agents asking at the same moment get
different numbers (tested).

Going back to an earlier point in the conversation restores the list as it was then. So that
a number seen before is not given again, the highest counts are also kept in the mod's own
storage, under the session's ID. This holds after a restart too (tested). That storage is
Claude Code's, a file in the person's own Claude Code folder, and holds only the counts: a few characters
for each session, which nothing deletes. The mod looks them up by the session's ID each time a
question is asked, because Claude Code raises no `session.start` after `/clear` or `/resume`.
A session resumed with `--fork-session` has an ID of its own. Before 2.1.333 it starts without the
list, so its numbers start at 1.1 again (tested in 2.1.299 and 2.1.325).

**4. What makes agents use it.** The tools' descriptions, and a section in the main agent's
system prompt. A subagent gets the tools and not the section, so the descriptions hold all it
must know. A teammate's prompt would get the section, so the mod leaves it out there. It also leaves
it out where `ask_questions` is not offered, as with a deny rule. Together they say:

- Put in the list whatever waits for the person's word. That includes a choice you made and
  want checked, a request to go ahead, an offer such as "I can fix both if you like", and
  "tell me if this is wrong", also when it is not worded as a question.
- Then write each new question out in full once in the reply, beginning with its number. Do
  not repeat open questions in later replies.
- Give an assumption only when the work is complete if the person never answers. A blank left
  to fill in is not an assumption: leave that question open.
- When the person answers, close the question before doing anything else. If the answer
  covers only a part, or overrules only a part of an assumption, close the question and list
  the rest as a new one in the same group. If an answer is unclear, or is itself a question,
  leave the question open and say what is unclear, by number.
- A question in an agent's report that has a number is in the list already: do not ask it
  again. One without a number goes in the list with `asked_by`, giving the agent's name or
  the description it was started with, so that two agents of one kind are told apart.
- A subagent names the numbers of its questions in its report.
- Pass an answer on to the agent that asked, if it is still running.
- When the person hands a decision over, as in "the rest you decide", close those questions as
  answered, and state each decision in the reply.
- When the person has said to go on without them, use the list and never the dialog.
- This project's own instructions on whether, when and how to ask come first.

The last line is how a project keeps control: its `CLAUDE.md` or stage instructions can say
not to use the list. It cannot turn the setting off for everyone, because Claude Code
ignored a plugin's options in a project's own settings files (tested).

_Cost._ In the trial the tools took 2,427 characters and the section 1,220, sent with every
request of the main agent. Claude Code's prompt cache served 92% to 96% of the sessions'
input. Together they may take at most 4,500 characters. The guide gives the figure.

**5. Answering in the chat.** The person types, for example, "10.1. Yes 10.2. No, because
…". The mod finds the numbers, and sends the agent a note with the message. For each number
found, the note gives the question, who asked it and its state, and reminds the agent to
close what is answered.

- **What counts as a number:** a full number of two or more parts, standing as a word of its
  own, with a space or punctuation around it. "1. Yes", "v4.5", "4.5.0", "path/3.1/x", "3.1%"
  and "3.1-3.4" name nothing (tested). "Python 3.12" does name question 3.12, if there is
  one. The note only informs, so that does no harm.
- A question's number counts when the question is closed too. Of a closed question that no
  longer keeps its text (rule 8), the note gives the number and state. A nested group's number, as in
  "3.1. Yes to all", stands for that group's open and assumed questions.
- A message with no such number gets one line naming the open and assumed numbers. When none
  is open or assumed and none is named, there is no note.
- A message typed while Claude is working gets the note too (tested). One from a program,
  such as a finished subagent's report, does not. The person's messages are those Claude Code
  marks `composer`, `bridge` or `sdk`, as in TCW-270: the desktop app and VS Code may use the
  last (not tested).
- The mod never closes a question itself, because "10.2. What would that cost?" holds the
  number and is no answer. A question the agent forgets to close stays in view.

**6. The strip.** With any question open or assumed, the first row shows both counts and the
command `/tcw-questions`. The next rows show questions by number, one row each, cut to the
width, with the asker's name if another agent asked: first the open ones, then the assumed
ones, each marked "assumed". The strip takes at most half of the rows Claude Code allows it and at
most an eighth of the window's height, both rounded down, but at least 1 and at most 6. The
second limit is for a terminal outside fullscreen display mode, where Claude Code allows the
whole height (tested). The first row says how many questions are not shown.
That comes last in the row, after the counts and the command, so it is cut first in a narrow
window. The strip is not drawn while the pane beside the chat shows the list. In a window made
narrow, Claude Code moves that pane into a few rows above the prompt, and may leave the strip no
room. The pane then shows the questions first, and the links to items after them. Ctrl+X then Ctrl+A, Claude
Code's own keys, hides it. The strip holds questions only: Claude Code gives a plugin one strip,
so a later feature, such as TCW-272, needs another place.

Assumed questions are shown because 15 of the trial's 34 were listed as assumed. After one session's
first reply the strip said "0 open, 5 assumed" and named none, while the reply asked the
person to confirm all five.

**7. The pane.** `/tcw-questions` opens the list in TCW-270's pane, for reading, with that
pane's size rules, keys and limits in older versions. It works while Claude is answering. It
shows groups with their titles, and each open question with its number, asker, item and whole
background, then the assumed ones, each with its assumption. Only a background is drawn as
Markdown. All else is drawn as the agent wrote it. Choosing an item that TCW knows
opens it, and `b` returns. The pane has no field, and never touches the prompt box.

**8. What is kept.** The list is stored twice: with the conversation, as plain text in the
session's own file, and in the question file of rule 10. It survives resuming and compaction, and
`/clear` starts an empty one numbered from 1.

- **A turn that is cut off.** Claude Code 2.1.356 writes its copy at the end of a turn. When it is
  closed or killed during one, that copy lacks the turn's changes. In 2.1.333 to 2.1.337 it did not
  (all tested). The question file has them in every version, since it is written at each change.
- **After compaction** the mod adds one message to the conversation, giving the number and
  text of every open and assumed question. It does so at the end of compaction, so the agent
  has them in the middle of a turn too (tested).
- **Size.** The whole list is written again once in each turn that changes it, however many
  calls the turn made. In the trial that was 1,700 to 5,100 characters each time. Claude Code
  allows 100,000 characters for it.
- **Limits.** A question's text may have 300 characters, its background 2,000, its assumption
  500, and a title, an item and an asker 100 each. Longer text is cut, and the tool's answer
  says so. A question answered or withdrawn loses its background at once. Only the 20 closed
  last keep their text; older ones keep their number and state. When a new question would
  take the list past 90,000 characters, `ask_questions` refuses it and tells the agent to ask
  in its reply. Closing a question as assumed is refused at the same limit, since the
  assumption adds text. Closing as answered or withdrawn is never refused for size.

**Older versions of Claude Code** lack two of these, and the guide says so (all tested):

- Claude Code's own copy does not come back on resuming in 2.1.299, 2.1.314, 2.1.325, 2.1.328,
  2.1.330 and 2.1.332. The first version tried that brings it back is 2.1.333, and so do 2.1.334,
  2.1.336, 2.1.337 and 2.1.356. Before it the list comes from the question file alone. So a copy
  made with `--fork-session` starts without a list there. In 2.1.299 and 2.1.325, going back in
  the conversation leaves the list as it was.
- After `/compact` the added message does not reach the agent in 2.1.299, 2.1.314 and
  2.1.325. After a compaction in the middle of a turn it arrives one request late. The first
  version tried that has it is 2.1.328, and so do 2.1.333, 2.1.337 and 2.1.356. Before that,
  the list stays on screen, and the note and both tools still give the agent the numbers.

**9. Without a screen or a person.** Under `claude -p` there are no tools, no section and no
note. An unattended run at a screen lists its questions and assumptions and goes on. It
still writes its decisions down as `tcw/work/procedures/unattended-work.md` says.

**10. The question file.** Each conversation's list is also kept in
`tcw-questions/<session ID>.json` in the person's Claude Code folder: the one `CLAUDE_CONFIG_DIR`
names, or else `.claude` in the home folder, which is `HOME`, and `USERPROFILE` on Windows. No file
is made until a question is asked.

- **What it holds:** the number of its shape (1), the session's ID, the project folder, when it was
  written, whether the session has ended, which running copy of the mod opened the session or wrote its
  list last, the session its questions were brought back into, if any, and the list. The list has the text of the questions,
  their backgrounds and assumptions, in plain form.
- **When it is written:** before a tool's answer reaches the agent, when questions are brought back,
  with each message of the person's once there is a list, when the session is resumed, and
  when it ends. Writing it on resuming (_added 2026-12-22_) puts this running copy's mark in it. The file
  of a session that was killed has the mark of the copy that died, and without a new one the end of
  the resumed session would not be noted.
- **On resuming,** the file and Claude Code's copy are compared by when each list last changed. The
  later one is used, and the file if both are the same. The file is older only when it could not be
  written.
- **Going back in the conversation** changes the file with the next message, and not before. When
  Claude Code is closed before that message, resuming brings back the whole conversation (tested), so
  the whole list belongs to it.
- **One conversation open in two terminals.** Both write one file, and the one that last changed its
  list or sent a message has it, as with the conversation itself. So does one that opened it later. A
  terminal that does not have it leaves the file alone when it is closed. When the
  one that opened it last is closed first, the file says that the session has ended, though it is still
  open in the other. The next message in the other terminal corrects the file. _Changed 2026-12-23:_ until
  then Claude Code's list shows that it is open (rule 11), so its questions are not offered. Only where
  that list cannot be had may a new session offer them.
- **When it goes:** 30 days after it was last written, the next time Claude Code starts in a TCW
  project with the interface on. A conversation still in use is written again with each message.
  Before 2.1.333 Claude Code gives a mod no way to delete a file, so it is emptied instead, and a
  later version deletes the empty file 30 days after that. With `questions` off, old files go all
  the same. With `interface` off nothing runs, so nothing goes.
- **Only TCW's own files go** (_added 2026-12-22_), since a person may have made the folder a link to
  another one. The content decides, together with the name: the text must start as TCW writes it, with a
  shape number, and name the session that the file's name does. That also holds for a file that was cut short,
  unless in its first line or two, and for one of a newer TCW. An empty file goes only when its name
  is a session's ID. One that cannot be read, deleted or emptied stays, and the others still go.
- **Who can read it:** only the person's own account. From 2.1.325 on Claude Code creates a mod's
  files that way. In 2.1.299, 2.1.306 and 2.1.314 it does not (tested). So the mod makes the folder
  itself where it is missing, with `mkdir -m 700` and in every version, except on Windows, where a
  home folder is private already.
- **A file it cannot read,** cut short for instance, counts as none, and is written anew. One with
  another shape number comes from a newer TCW: it is not used, offered or changed.
- **The longest list it reads** has 100,000 characters, which is what Claude Code allows, and not rule 8's
  90,000: closing questions is never refused and can add a little (_added 2026-12-22_).
- **A failure** to find, read or write the folder is silent, and everything else works as without
  the file. A mod can only log to the chat, where such a line would be in the way.

**11. Bringing questions back.** After `/clear`, or in a new session, the strip's one row says
how many questions the last session left, as in "2 still open from your last session here ·
/tcw-questions back". In a narrow window it is "2 still open · /tcw-questions back". The number
counts the assumed ones too.

- **The last session** is the one of the same project folder that ended last, of those that had a
  question. When all of its questions were settled, or were brought back before, nothing is offered,
  and no older session is looked for. One that is still open is passed over.
- **Which sessions are over** (_added 2026-12-23_) is decided by Claude Code's own list of open sessions,
  which `claude agents --json` prints. A session that is not in it is over, whatever its file says. One
  that is in it is open, also when its file says that it ended. So a session that crashed or was killed is
  offered, and one that is open, or suspended with Ctrl+Z, is not. A background session that was killed is not
  offered either: Claude Code goes on listing it, as one that can go on.
    - **The list counts only when it holds this session's own ID.** When it does not, or when the command is
      missing, fails, takes more than 5 seconds or prints something else, only the file decides: a session
      whose file says that it ended is over, and no other. That is the rule from before this change.
    - **The files are read first, and the list is asked for after them.** A session opened in between would
      else look closed.
    - **It is asked for again at `/tcw-questions back`,** since a session offered at the start may have been
      resumed. After the answer the file is read once more, and left alone when another copy of the session
      or another session has taken it meanwhile.
    - **It is asked for only when it can matter:** when another session of this folder has a file with
      questions that wait and were not brought back. So with no such file no program is started.
    - **Nothing waits for it** but the row and the command itself. A message sent before the answer goes out at
      once, and then no row comes.
    - **The `claude` that is run** is the first one on PATH. A mod cannot learn where the program it runs in
      is. Another version does no harm: each of the three versions tried lists the sessions of the others.
    - **What it cannot tell:** a session on another computer, or in a container, that uses the same Claude
      Code folder is not in the list, and looks closed. That matters only when the project has the same path there.
- **Which one ended last** goes by the date in the file, not by the file's own date, which is later when its
  questions were brought back since (_changed 2026-12-22_). The date of a session that was killed is that of
  its last message or last change of the list. For this the file is written with each message (_changed
  2026-12-23_, before at most once a day): else a session that ended in the meantime would hide one that was
  used longer and then killed. A session that ends gets a date later than
  every other one of the folder, also when the clock was set back since they were written. So setting
  the clock back hides no questions of a session that ended. It can hide those of one that was killed, when an
  earlier session of the folder has a later date (_corrected 2026-12-23_). The end is noted first and the dates are compared
  after it, because Claude Code allows an exit 1.5 seconds in all. When the clock was set back and
  there are so many files that this is not enough, the end keeps the date of the clock.
- **Nothing comes back by itself.** The row goes with the person's next message, and the command
  works after that too. The row is not shown where the conversation has had a question of its own.
- **Numbers.** In a conversation that never gave a number, the questions keep theirs, with their
  groups. Otherwise they join under one new group, "From an earlier session", with the old number
  after the new one: 1.2 becomes 4.1.2. A conversation that gave numbers and went back to before
  them counts as having given them.
- **The agent** cannot see the earlier conversation. With the person's next message it gets the
  text, asker, assumption and background of each question brought back, in the one note of rule 5,
  marked as rule 2 says.
  That is kept with the list, so it also holds after closing and resuming.
- **Size.** Rule 8's limit holds. Questions that would pass it are not brought back, and the answer
  to the command says so.
- **Going back** to before they were brought back takes them out again, and the command then brings
  them back once more.

### The trial

Three short sessions with a real model on 2026-12-22, before anything was built: Opus 5.6,
Claude Code 2.1.356, a throwaway mod with rules 2 to 5 in an earlier wording, and a small
made-up project. The person's 13 messages were typed by agents. No question dialog was used.

| Session                                        | Messages | Listed | Only in prose | Cost at API prices |
| ---------------------------------------------- | -------- | ------ | ------------- | ------------------ |
| (a) talking over a new idea, then a plan       | 5        | 7      | 5, or 6       | $0.57              |
| (b) two subagents at once, later a third       | 4        | 17     | 2, or 4       | $1.10              |
| (c) work while the person is away, then a plan | 4        | 10     | 1, or 2       | $0.53              |
| Together                                       | 13       | 34     | 8, or 12      | $2.20              |

The higher figures count borderline cases. The **share** asked only in prose, which is prose
divided by prose plus listed, is 19% (8 of 42), or 26% (12 of 46). By session it is 42% to
46%, 11% to 19%, and 9% to 17%. A second agent, which had not run the sessions, counted all
three again. Its higher counts for (b) are the ones given here.

- **What was missed:** in (a), four choices the agent had made and asked to have checked, and
  a request to go ahead. In (b), "If you looked on another day, tell me and I'll correct it",
  and "When you're ready for me to edit, I can make these three", which was listed a turn later.
  In (c), "I can fix both if you like". None had a question mark.
- **What was listed that (a) had missed:** in (c), the request to go ahead and a choice made
  in a plan.
- **Agents without the tools:** in (b) one agent's `tools:` line left them out, and the main
  agent listed all six of its questions with `asked_by`. Another agent had the tools, but the
  main agent told it to report its questions instead, and listed all eight. A third listed
  its own two. No question was listed twice or lost.
- **Answers:** no answered question was left open. An answer given without its number closed
  the right question, three times. A question back always left the question open. An unclear
  answer did so in (b) and (c), and was closed as assumed in (a).
- **Closed too early, once:** in (b) the person overruled part of an assumption. The agent
  kept the other part, said so in its reply, and closed the question as answered.
- **An assumption that was none, three times:** in (b) two questions held a placeholder as
  their assumption, and the reply then said "only you can fill" them. In (c) the assumption
  was that no fee is set. The strip therefore did not name them.

**What this shows:** a real model uses the list without being told by the person, numbers
work in conversation, and all three ways a subagent's question can arrive do reach the list.
**What it does not show:** a rate to rely on. The sessions were few, short and about a toy
project, on one model, and the one typing knew what was being tested. No session was compacted or resumed. The wording of rules 4 and 6 above was changed
after it, and has not been tried.

### Measuring

How often agents ask in prose instead is measured before the implement round is accepted,
over at least ten sessions with a real model that hold at least 100 requests, listed and in
prose together. At the trial's rate ten sessions hold about 150. At least three sessions
manage two or more subagents. They may be a person's ordinary work, with that person's
agreement. On 2026-12-22 the requester agreed to the use of their own ordinary sessions, read
in full by an agent, with only the counts recorded. `evals/` cannot do this
as it is: it runs `claude -p` (`evals/run_evals.py:160`), where the mod does not start.

- A new script, `evals/prose_questions.py`, reads session files named on its command line and
  prints, in order, the person's messages, the agent's replies outside code, the calls to
  both tools, and the dialogs. It marks nothing, since a question mark finds too little.
- A reviewer who did not run the sessions reads all of it, and counts:
  **listed** questions; requests made **only in prose**, which is anything rule 4's first
  point covers that is not listed by the end of that reply; questions asked in Claude Code's
  **dialog**, which stay out of the share; **answered questions left open** at the end of the
  turn that answered them; and questions **closed too early**. A repeated question counts
  once, and a borderline case counts as prose.
- The round gives these counts, for sessions with and without subagents, and no text from the
  sessions.

The limits are the requester's choice of what is tolerable, made on 2026-12-22. The trial does not show that they
are right: at 26%, with borderline cases, it falls in the middle row. With 100 requests, a
measured 20% means a true share of about 13% to 29%.

| Share asked only in prose, all sessions | What follows                                                                                  |
| --------------------------------------- | --------------------------------------------------------------------------------------------- |
| at most 20%                             | accepted                                                                                      |
| over 20%, at most 40%                   | the requester decides before qa: accept, or add a reminder to the agent and measure once more |
| over 40%                                | the item returns to spec, since the list would miss too much                                  |

If more than one in ten answered questions are left open, the requester decides too.

### Alternatives considered

- **Closing a question when its number appears in a message.** Rule 5 says why not.
- **Opening the pane when a question arrives.** In a small window it would cover the chat,
  and D6 forbids it.
- **Giving the list back after compaction with the next message.** The agent would lack it
  until the person writes, which may be a whole turn.
- **A key in TCW's configuration for the instructions.** It would compete with TCW-269.
- **Keeping the list in the mod's own storage,** where the counts are. That is one file for all
  sessions and projects, so every change would write all of it, and a person could not find or
  delete one session's questions.
- **Letting the file always win on resuming.** After a write that failed it would open settled
  questions again.
- **Looking past a settled session for older questions.** They would be offered again and again.

## Abstraction litmus test

No new operation. The list is session data in one harness, and stays out of the model. The question
file is Claude Code's own kind of data, in Claude Code's folder. No TCW store holds or reads it.

## Use cases

- **UC-1:** no configuration. No new `tcw` command runs.
- **UC-3, UC-4, UC-6:** one list for the session, whichever project a question is about.
  Items open as in TCW-270.
- **UC-2, UC-5, UC-7, UC-8:** no change.
- **S-1:** the note to the agent says nothing about who decides.
- **S-2:** Codex and Pi see none of this, and no shared text names the tools.
- **S-3:** no difference between the backends.
- **S-4, S-7:** the list belongs to one session, and counts and files are kept by session ID, so
  sessions in several checkouts do not mix. Only questions of the same folder are offered: another
  worktree of the project is another folder.
- **S-10, S-11, S-12:** no file in a project and no git is used. The two programs are `mkdir`, once, and
  `claude agents --json`, when rule 11 needs it.
- **S-5, S-6:** the setting is the person's own. Rule 9 covers unattended runs.
- **S-8:** if the counts or the question file cannot be saved, the question is still listed, and the
  counts last until Claude Code exits.
- **S-9:** rules 1 and 8.
- **S-13:** a project with no work items gets the list as any other.

This answers the checklist's questions, and adds no setup.

## Acceptance criteria

"80x24" is a terminal 80 characters wide and 24 rows high. "Newest" is the newest Claude Code
when the round is written, and it is meant wherever no version is named.

1. With `questions` off, with `interface` off, under `claude -p` and outside a TCW project,
   a request to the model holds neither tool, nor the section, nor a note.
2. In the default, auto and plan permission modes, and with an "ask" rule naming each tool, a
   call to either tool shows no permission question. With a deny rule for a tool, the model is
   not offered it.
3. After groups 1, 1.1 and 2 are made, a question in 1.1 is closed and another added. Every
   earlier number is unchanged and the new one is unused. The same holds after each of:
   resuming; compaction; going back to before the last question; and going back, then
   restarting Claude Code.
4. Two subagents and the main agent, asking two questions each at the same time, get six
   different numbers. A subagent with a `tools:` line without the tools is offered neither.
   In 160x50 the strip shows the asker for a question a subagent listed, and for one listed
   with `asked_by`. A teammate is offered both tools and its prompt has no section.
5. "10.1. Yes 10.2. What would that cost?" gives the agent exactly one note, with both
   questions' text, askers and states, each on a line that starts with "> ", when idle and while Claude is
   working. The mod closes
   neither. With questions 3.4, 3.12 and 4.5 and a group 3.1 present: each of rule 5's six
   examples that name nothing gets only the one line of open and assumed numbers, "Python
   3.12" names 3.12, and "3.1. Yes to all" names exactly the open and assumed questions of 3.1.
6. A question closed as assumed shows its assumption in the pane until it is closed as
   answered or withdrawn. Closing as assumed without words is refused with the reason, and
   the question stays open.
7. With 12 open questions the strip has exactly 3 rows at 80x24, 6 at 160x50 and 1 at 40x12,
   both in fullscreen display mode and with `CLAUDE_CODE_NO_FLICKER=0`, which turns it off. With 2 open and 5 assumed at 160x50 it has 6: the
   counts with "2 not shown", the 2 open, then 3 assumed. With none open or assumed it has 0.
8. With 12 open questions, each with 2,000 characters of background, at 80x24 and at 160x50,
   using only the keyboard: `/tcw-questions`, read the last line of the first and of the
   twelfth question, press Escape, and type. The typing goes to the prompt box, which held
   nothing before.
9. `/clear` empties the list and the next question is 1.1. A session resumed with `--continue`,
   and one resumed with `/resume` inside a running Claude Code, each show the list as it was.
10. After `/compact`, and after a compaction in the middle of a turn, the next request to the
    model holds the text of each open and assumed question, marked as in 5, in exactly one added message, and
    the chat shows no message as if the person had typed it.
11. In Claude Code 2.1.299, `/tcw-work-item` still works, a question can be asked, shown and
    answered. The same holds in 2.1.325. The guide says what older versions lack, naming 2.1.333
    and 2.1.328 as rule 8 does.
12. After 25 questions are closed as answered, none keeps its background, exactly the 20
    closed last keep their text, and all 25 keep number and state. A list that a new question
    would take past 90,000 characters refuses it with a reason and is unchanged.
13. A turn that asks twice and closes twice writes the list to the session file exactly once.
14. TCW-270's criterion 15 holds unchanged: `claude plugin validate` lists no
    `$.prompt.submit`, `$.prompt.fill` or `$.session.send`. Nothing under `skills/` or `tcw/`
    names either tool.
15. The names, descriptions and input schemas of both tools, and the section, have together at
    most 4,500 characters. The section and the descriptions hold each of rule 4's points, and
    the descriptions alone those a subagent needs: what to list, when to give an assumption,
    and to name its numbers in its report. The setting's
    description names the tools, the section and the hidden note. The guide names those three,
    the characters they take, and that a person's hooks and "ask" rules do not see the calls.
16. The implement round holds every count [Measuring](#measuring) names and the row of its
    table that applies. With a share over 40% the round is not accepted.
17. In 2.1.299, 2.1.325 and the newest, Claude Code is killed in the middle of a turn that closed
    one question and asked another. After `--continue`, and before any message, the strip and the
    pane show the closed one gone and the new one there.
18. In the same three versions, after `/exit` and `--continue`, and after `/resume` inside a running
    Claude Code, the strip shows the list as it was before any message is typed.
19. In the same three versions, after `/clear`, and in a new session of the same folder after
    `/exit`, the strip has exactly one row, which gives the number of questions left and the command.
    It is gone after the next message, and `/tcw-questions back` then still works. In another
    folder there is no row. After a session whose questions were all settled there is no row, and the
    command says that there is nothing to bring back. A session that was
    killed, resumed, and left with `/exit`, `/clear` or `/resume` without a message is offered like any other.
    When a session's questions are brought back after another one ended, that other one is still the last.
    After a session dated a year ahead, one that ends now is the last.
20. Questions 1.2 and 2.1, brought back into a conversation without numbers, are 1.2 and 2.1, and the
    next new group is 3. Brought into one whose last group is 3, they are 4.1.2 and 4.2.1. In a
    conversation that gave 1.1 and went back to before it, they join as a new group. The next
    request to the model holds the text and background of each in exactly one note, each line of them starting with
    "> ", and the request after that does not. This also holds when Claude Code was closed and resumed in between.
21. In the newest version, a person goes back to before the last question. Closed or killed before
    another message, and resumed, the list has that question, as the conversation does. After
    another message, closed or killed, and resumed, it does not.
22. In the newest version, a copy made with `--fork-session` has the list, a question closed in it
    stays open in the first session, and the first session's file is unchanged. With one
    conversation open in two terminals, closing the one that neither opened it last nor wrote last leaves
    the file as the other wrote it, and resuming gives that list. Whichever is closed or killed first, a new
    session offers nothing while the other is open.
23. With a file where the folder should be, and with a folder that cannot be written, asking, the
    strip, the note, the pane and closing a question work, nothing about it is shown, and the
    transcript's copy is used on resuming in the newest version. A file cut short counts as none. One with shape number 2 is unchanged after a
    question is asked, and is not offered. A list that closing questions took past 90,000 characters is
    read from its file.
24. A file last written 31 days ago is gone after the mod starts, or empty before 2.1.333, and one
    of 29 days ago is unchanged. The same holds with `questions` off. With `questions` off,
    and with `interface` off, no file is written and no row or command offers anything. In 2.1.299 and
    the newest, the folder's mode is 700. A `.json` file that TCW did not write stays as it is, also where
    the folder is a link, and one old file that cannot be deleted or emptied does not keep the others.
25. The setting's description says that the questions are kept in a file. The guide says where the
    files are, that they hold the text in plain form, when they go, and how to stop it.
26. In 2.1.299, 2.1.325 and the newest: a session with two open questions is killed. A new session, and one that
    runs on through `/clear`, shows the row of criterion 19, and `/tcw-questions back` brings them back. A session that got a message after another one ended, and was then killed, is
    the last one. While
    the first session is open or suspended, or open in `claude -p`, there is no row, and the command says that
    there is nothing to bring back. When it is resumed after the row was shown, the command says the same
    and its file is unchanged. With `claude` missing, failing, printing something else, showing another
    settings folder's sessions or not answering, a killed session is not offered, one that ended is, and
    nothing about it is shown. A message does not wait for the command. Without a file that could be offered,
    `claude` is not started. The guide says that TCW runs this command, and when.

### Coverage

"M" is a test of the mod's own, "P" a pytest test, "H" a check by hand recorded in the
implement round. "-": the criterion does not reach the rule. Nothing is built, so no line is
cited.

| #   | 1    | 2    | 3    | 4    | 5    | 6    | 7    | 8    | 9   | 10   | 11   |
| --- | ---- | ---- | ---- | ---- | ---- | ---- | ---- | ---- | --- | ---- | ---- |
| 1   | M, H | M    | -    | M    | M    | M    | M    | -    | H   | -    | -    |
| 2   | -    | H    | -    | -    | -    | -    | -    | -    | -   | -    | -    |
| 3   | -    | M    | M, H | -    | -    | -    | -    | M, H | -   | -    | -    |
| 4   | -    | M, H | M    | M, H | -    | M    | -    | -    | -   | -    | -    |
| 5   | -    | -    | M    | -    | M, H | -    | -    | -    | -   | -    | -    |
| 6   | -    | M    | -    | -    | -    | -    | M    | -    | -   | -    | -    |
| 7   | -    | -    | -    | -    | -    | M, H | -    | -    | -   | -    | -    |
| 8   | -    | -    | -    | -    | -    | -    | M, H | -    | -   | -    | -    |
| 9   | -    | -    | M    | -    | -    | -    | -    | M, H | -   | H    | -    |
| 10  | -    | -    | -    | -    | -    | -    | -    | M, H | -   | -    | -    |
| 11  | H    | H    | -    | -    | H    | H    | H    | H    | -   | H    | -    |
| 12  | -    | M    | M    | -    | -    | -    | -    | M    | -   | -    | -    |
| 13  | -    | -    | -    | -    | -    | -    | -    | H    | -   | -    | -    |
| 14  | P    | P    | -    | P    | -    | -    | P    | -    | -   | -    | -    |
| 15  | P    | M, P | -    | M, P | P    | -    | -    | -    | -   | -    | -    |
| 16  | -    | H    | -    | H    | -    | -    | -    | -    | -   | -    | -    |
| 17  | -    | H    | -    | -    | -    | H    | H    | H    | -   | M, H | -    |
| 18  | -    | -    | -    | -    | -    | H    | -    | H    | -   | M, H | -    |
| 19  | -    | -    | -    | -    | -    | M    | -    | -    | -   | M, H | M, H |
| 20  | -    | -    | M    | -    | M, H | -    | -    | -    | -   | -    | M, H |
| 21  | -    | -    | -    | -    | -    | -    | -    | H    | -   | M, H | -    |
| 22  | -    | -    | H    | -    | -    | -    | -    | -    | -   | M, H | -    |
| 23  | -    | M    | -    | -    | M    | M    | H    | H    | -   | M, H | -    |
| 24  | M, H | -    | -    | -    | -    | -    | -    | -    | -   | M, H | M, H |
| 25  | P    | -    | -    | -    | -    | -    | -    | -    | -   | P    | -    |
| 26  | -    | -    | -    | -    | -    | -    | -    | -    | H   | M, H | M, H |

## Risks

- **Agents may still ask in prose.** A mod can only ask an agent to use a tool. The trial's
  share, 19%, or 26% with borderline cases, is close to the first limit or over it. The author of CC-Docket, a similar
  mod, reports the same trouble (its `docs/limits.md`).
- **Listing offers may fill the list** with things the person does not care about. The agent
  can withdraw them, and the measurement will show it.
- **An agent may close a question wrongly**, or forget to. The person sees only that it has
  left the strip. The reply is then the one place that says what was understood.
- **Assumptions nobody overrules stay in the strip** until the agent closes them.
- **Permission rules and hooks do not see these calls** (rule 2).
- **The text of the questions lies in a second place,** outside the conversation's own file, and
  Claude Code's own clean-up does not know it. The guide says so, and the files go after 30 days.
- **A file goes only when Claude Code is started in a TCW project.** Someone who stops using TCW, or
  turns the whole interface off, keeps the files until they delete the folder. The guide says so.
- **Two changes in two terminals:** the later one stands, and the other terminal's is lost from the
  file, as before from the transcript.

- **Claude Code may change or drop `claude agents --json`.** Then only sessions that ended normally are
  offered, as before. No other part of the mod uses it.

## Notes

Tested on 2026-12-22 with a throwaway mod in Claude Code 2.1.356 (2.1.299 where named), in a
simulated terminal, with clean settings and a stand-in for the model.

- A tool answered at the event `tool.run` met a permission question in the default mode, and
  the safety check in auto mode. At `tool.call` it met neither.
- In fullscreen display mode Claude Code allowed the strip 7 rows at 80x24, 20 at 160x50 and 1
  at 40x12. Outside it, half of what it allowed at 80x24 was at least 6 rows.
- After `/clear` the list was empty and the next number was 1.1. After `/resume` in the same
  process the list was back and the next group was 3.
- After a compaction the list was given again by `$.session.append` in a `session.compact`
  hook, after `next(e)`. A `prompt.context` block did not return in the middle of a turn. A
  message added to the compacted conversation showed as if the person had typed it.
- 2.1.299 refused a mod naming `tool.run`. Without that, asking, the strip and answering
  worked, with the pane in a small box.
- An option set off in the person's settings removed the tools. In a project's
  `.claude/settings.json` or `settings.local.json` it had no effect. The mod was loaded from
  a folder, not installed.
- Not tried: the desktop app, VS Code, teammates in terminal windows of their own, and
  compaction or resuming with a real model.

CC-Docket was read at commit `7074578`, and not run.

Tested on 2026-12-22 for rules 10 and 11, with another throwaway mod:

- `$.fs.remove` is missing in 2.1.299 to 2.1.332 (seven versions tried), and works in 2.1.333 and
  the six later ones tried. New files had mode 644, in a folder with 755, in 2.1.299, 2.1.306 and
  2.1.314. They had 600 and 700 in 2.1.325 and the ten later versions tried. The transcripts had
  600 in all.
- After `/clear` a row of the command is added to the conversation, under the new ID. After `/resume`
  inside a running Claude Code nothing is added, and only the strip is drawn again, in 2.1.299,
  2.1.325 and the newest. So the strip's drawing is what notices the change. A hook that draws may
  not write a value, but may start a timer that does.
- Going back and closing without another message, then `--continue`: the whole conversation was
  there, with the later value.
- What a mod logs is shown in the chat.

Tested on 2026-12-23 for rule 11, in 2.1.299, 2.1.325 and 2.1.357:

- `claude agents --json` answered a mod in 0.05 to 0.15 seconds, and changed no file. It lists a session under its new
  ID after `/clear` and `/resume`. It does not list one whose process is gone, or whose process ID now belongs
  to another program. Each version listed the open sessions of the other two.
- It lists a session open in `claude -p`, and a background session. A background session that was stopped
  is listed only with `--all`, which the mod does not give.
- A mod cannot read `CLAUDE_CODE_EXECPATH`, which would name the running program.
- A value of the mod's that is read in an event still running is the one from when the event began, also after `/clear`.
  The session's ID is the current one.
