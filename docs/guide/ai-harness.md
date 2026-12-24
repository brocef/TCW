# Using TCW from an AI harness

An **AI harness** is the program you talk to a coding agent through, such as
Claude Code, Codex or Pi. TCW's plugin gives the agent **skills**: instructions
for one kind of task, such as planning a change. You ask for a skill, and the
agent runs the `tcw` commands and writes the documents for you.

**This guide uses Claude Code's syntax**, `/tcw:<skill>`. In another harness,
start the same skill the way that harness does; see
[Harness Differences](#harness-differences).

## Contents

- [Before you start](#before-you-start)
- [Everyday work](#everyday-work)
    - [Plan a change](#plan-a-change)
    - [Drive an item to completion](#drive-an-item-to-completion)
    - [Process the inbox](#process-the-inbox)
    - [Pause and resume](#pause-and-resume)
    - [Have work done without you](#have-work-done-without-you)
- [Skills and Agents](#skills-and-agents)
    - [Core Skills](#core-skills)
    - [Workflow Skills](#workflow-skills)
    - [Setup and Configuration Skills](#setup-and-configuration-skills)
    - [Extra Skills](#extra-skills)
    - [Agents](#agents)
- [Giving skills your own instructions](#giving-skills-your-own-instructions)
- [Reading work items inside Claude Code](#reading-work-items-inside-claude-code)
    - [Permission questions while you use a view](#permission-questions-while-you-use-a-view)
- [Finding items, terms and capabilities inside Claude Code](#finding-items-terms-and-capabilities-inside-claude-code)
- [Suggestions while you type an argument](#suggestions-while-you-type-an-argument)
- [Claude's open questions in view](#claudes-open-questions-in-view)
    - [Answering in the list](#answering-in-the-list)
    - [How the list is kept, and what TCW adds](#how-the-list-is-kept-and-what-tcw-adds)
- [Answering a choice about several items](#answering-a-choice-about-several-items)
- [Following work in progress](#following-work-in-progress)
- [Harness Differences](#harness-differences)

## Before you start

1. Install the plugin, as the [README](../../README.md#installation) says, and
   start a new session.
2. In a repository that does not use TCW yet, run:

    ```
    /tcw:setup start using TCW in this repository
    ```

    The same skill repairs a missing `tcw` command, gets a cloned project
    working on a new machine, connects a project to Jira, and drafts a first
    taxonomy or list of capabilities from your code.

You do not have to type a skill's name. "Plan a change that exports invoices as
PDF" starts the planning skill too, because the agent picks skills from what you
ask. Typing the name makes sure you get the one you mean. One skill starts only
when you type its name: `extras-sync-records`, since it can change many terms and
capabilities.

## Everyday work

| You want to                         | Type                                               |
| ----------------------------------- | -------------------------------------------------- |
| note an idea for later              | `/tcw:work-create <the idea>`                      |
| decide on what is in the inbox      | `/tcw:commands-process-inbox`                      |
| plan a change                       | `/tcw:commands-plan-work <the change, or an item>` |
| build it, through to the end        | `/tcw:commands-drive-work-to-completion <item>`    |
| stop for now                        | `/tcw:commands-pause-work`                         |
| have several items done without you | `/tcw:extras-autonomous-work <items>`              |

`<item>` is a work item's
[full identifier](linking-and-validation.md#full-identifiers), as
`tcw work list` prints it. In a project that uses Jira, the ticket's key, such
as `SHOP-42`, is enough once the ticket has been taken on as a work item, which
processing the inbox does.

### Plan a change

```
/tcw:commands-plan-work Let customers export their invoices as PDF
```

The agent checks whether the work is already tracked. If it is, the agent may stop
and tell you which item covers it. Otherwise it creates a work item, and asks you
about anything unclear. It then writes the request (what is
wanted), the spec (what to build) and the plan (how to build it), and stops
before any code. Read the plan and ask for changes.

To plan an item that already exists, name it:
`/tcw:commands-plan-work SHOP-42`.

**In a project that uses Jira**, the request is the ticket's description, which
belongs to the person who asked for the work. The agent suggests changes to it in
a comment and stops there. When the request is right, tell the agent to move the
item on, and it writes the spec and the plan.

### Drive an item to completion

```
/tcw:commands-drive-work-to-completion SHOP-42
```

The agent takes the item on from wherever it stands: it writes the code, has the
change reviewed, and checks the result against the request. It may ask whether
to do all of this itself or hand parts to other agents.

Where a person decides whether the result is accepted, the agent shows you what
it found and waits for your answer. That is always so in a project that uses
Jira, and in any other project that asks for it.

### Process the inbox

```
/tcw:commands-process-inbox
```

The agent decides on each arrival: accept it, split it, turn it away, or leave
it for a person. It writes the request for each one accepted (in Jira, it
suggests changes in a comment on the ticket), and leaves the planning to
`/tcw:commands-plan-work`.

### Pause and resume

```
/tcw:commands-pause-work
```

The agent stops at a sensible point, writes a [handoff](work.md#handoffs) (a
note of what resuming needs), and gives you one message. Paste that message into
a new session to carry on.

### Have work done without you

```
/tcw:extras-autonomous-work SHOP-42 SHOP-43
```

The agent confirms the list with you once, then works through it. Where it would
have asked you, it asks independent advisors instead: by default Codex and a
second, read-only agent. Where a person must decide, as in a project that
uses Jira, it leaves the item waiting and moves on.

## Skills and Agents

Each skill's name links to the instructions the agent reads.

### Core Skills

These look after the three parts of TCW. The agent usually starts them by itself.

| Skill                                                              | What it does                                                                         |
| ------------------------------------------------------------------ | ------------------------------------------------------------------------------------ |
| [`taxonomy`](../../skills/taxonomy/SKILL.md)                       | Declares the project's vocabulary and features, and links them.                      |
| [`taxonomy-create`](../../skills/taxonomy-create/SKILL.md)         | Writes one term, worded as your project's own instructions say.                      |
| [`capabilities`](../../skills/capabilities/SKILL.md)               | Keeps the list of what users can do in step with a change.                           |
| [`capabilities-create`](../../skills/capabilities-create/SKILL.md) | Writes one capability, worded as your project's own instructions say.                |
| [`work`](../../skills/work/SKILL.md)                               | Works on a single stage of an item, splits large items, and searches or audits work. |

### Workflow Skills

| Skill                                                                                          | What it does                                                                          |
| ---------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------- |
| [`work-create`](../../skills/work-create/SKILL.md)                                             | Turns an idea into a work item, or adds it to the item that already covers it.        |
| [`commands-process-inbox`](../../skills/commands-process-inbox/SKILL.md)                       | Decides on every arrival in the inbox.                                                |
| [`commands-plan-work`](../../skills/commands-plan-work/SKILL.md)                               | Writes an item's request, spec and plan.                                              |
| [`commands-drive-work-to-completion`](../../skills/commands-drive-work-to-completion/SKILL.md) | Takes an item through implementation, review and qa.                                  |
| [`commands-pause-work`](../../skills/commands-pause-work/SKILL.md)                             | Stops the work in hand and saves what resuming needs.                                 |
| [`stage-prompt`](../../skills/stage-prompt/SKILL.md)                                           | Loads one stage's whole instructions for an item into the conversation.               |
| [`stage-subagent`](../../skills/stage-subagent/SKILL.md)                                       | Hands one stage to a second agent, which starts with that stage's whole instructions. |

### Setup and Configuration Skills

| Skill                                                            | What it does                                                                                                                                                                                |
| ---------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| [`setup`](../../skills/setup/SKILL.md)                           | Gets TCW working where it does not work yet.                                                                                                                                                |
| [`configure`](../../skills/configure/SKILL.md)                   | Changes a working project's settings: its stages, the text and commands bound to them, Jira, documentation entries, where its files are kept, related projects, and your personal settings. |
| [`documentation-sync`](../../skills/documentation-sync/SKILL.md) | Decides which documents a finished change must update, and cuts a new version when you ask for one.                                                                                         |

### Extra Skills

| Skill                                                                    | What it does                                                                                   |
| ------------------------------------------------------------------------ | ---------------------------------------------------------------------------------------------- |
| [`extras-autonomous-work`](../../skills/extras-autonomous-work/SKILL.md) | Drives items to completion without you.                                                        |
| [`extras-sync-records`](../../skills/extras-sync-records/SKILL.md)       | Compares a code change with your taxonomy and capabilities, and updates them once you approve. |
| [`extras-triage-issues`](../../skills/extras-triage-issues/SKILL.md)     | Turns your project's GitHub issues that are worth doing into work items.                       |
| [`extras-report`](../../skills/extras-report/SKILL.md)                   | Reports a bug or suggestion about TCW itself.                                                  |

### Agents

Claude Code also gets two agents that only read and report. A skill
starts them when they help; you can also ask for one by name.

| Agent             | What it does                                                                            |
| ----------------- | --------------------------------------------------------------------------------------- |
| `reviewer`        | Checks a finished change against its spec and plan, and recommends a verdict.           |
| `backlog-auditor` | Checks whether one unfinished item is still right, by comparing its claims to the code. |

## Giving skills your own instructions

TCW builds many of the instructions its skills give an agent from its own text
and your project's, at the moment they are needed. This is called
[Dynamic Prompting](configuration.md#dynamic-prompting). With it you can add your
team's rules to TCW's text, or replace it, without editing a skill: for example,
what a spec must cover, how a new work item is filed, or how a capability is
worded.

[Configurable Skills](configuration.md#configurable-skills) lists the skills that
support this, with the setting for each and TCW's default text.

## Reading work items inside Claude Code

In Claude Code the plugin can also show work items beside the conversation, or in
its place when the window is small. It needs Claude Code 2.1.299 or newer, in the
terminal, the desktop app or VS Code. An older version runs the rest of the plugin
as before, without this. The sign of one is that `/tcw-work-item` is an unknown
command; update Claude Code and start a new session.

- **`/tcw-work-item <item>`** opens an item: its title, stage and properties, its
  documents, what it asks for, and its comments. Name the item in any form
  `tcw work show` accepts. It works while Claude is answering.
- **`/tcw-work-item`** alone lists the last 20 items mentioned in the conversation, the
  latest first, finished ones included. Choose one with the arrow keys and Enter.
- **Titles in replies.** The first time a block of Claude's reply names an item, its
  title follows the ID. In Claude Code's fullscreen display mode, in iTerm2, Ghostty,
  Kitty, WezTerm and VS Code's terminal, the ID is also a link that opens the item.
  The oldest versions, 2.1.299 among them, show the titles without links.

Everything works from the keyboard, and the keys are shown at the top: Tab and Enter
open a document or a related item, `b` goes back, `r` reads the item again, and
Escape closes it, or returns to the prompt where the item is beside the chat. `n` and `p`
turn the parts of a very long document, and `w` gives a small view the whole window. While you
type in the prompt, these keys do not reach the item: press Ctrl+X, then Tab, to move there, also
with text in the prompt. After that, Ctrl+X, then X closes it. Your text is never changed.

Before Claude Code 2.1.334, and in any version while fullscreen display mode is off, an item
cannot take the whole window. In a narrow terminal, or with that mode off in one of any width, it
then stays in a small box above the prompt, and `w` is not offered. Before 2.1.337 the title
and the keys scroll away with the rest.

What is shown is as fresh as the time beside it. Nothing is read on a timer, so press
`r` to see a change made elsewhere. When Jira cannot be reached, the item's documents
still open.

Five settings of the `tcw` plugin, all on, are in Claude Code's `/config` menu:

| Setting                | Off                                                                                                                     |
| ---------------------- | ----------------------------------------------------------------------------------------------------------------------- |
| TCW inside Claude Code | none of this appears; TCW's skills work as before                                                                       |
| Titles in replies      | replies are left as Claude wrote them; the rest remains                                                                 |
| Questions list         | no [list of questions](#claudes-open-questions-in-view), and nothing added for it                                       |
| Progress of work       | nothing in the footer, no `/tcw-progress`, and [nothing told to your other sessions](#following-work-in-progress)       |
| List for choices       | no line in the chat, no `/tcw-choices`, and [a choice](#answering-a-choice-about-several-items) is answered in the chat |

A view that is open when you turn off its setting, or all of them, closes.

In a folder that belongs to no TCW project, nothing appears.

When you install the plugin, Claude Code may say that five options are not yet set.
All have a default, so there is nothing to do. When you copy several lines of a
reply whose IDs are links, each line starts with two extra spaces.

### Permission questions while you use a view

While Claude or a subagent works, Claude Code can ask you whether a command may run. That question takes
the keyboard, and Enter or 1, meant for a view, would answer it with "Yes". So while you press keys in
`/tcw-work-item`, `/tcw-browse`, `/tcw-questions`, `/tcw-choices` or `/tcw-progress`, the plugin has the
question wait until you have pressed no key there for 1.5 seconds, and for at most 8 seconds. When you leave the view, it
comes at once. The plugin never answers it, and a command that needs no question does not wait.

This makes a wrong "Yes" rare, but cannot rule it out. Look at the screen before you press Enter or 1 after
a pause, above all while subagents run:

- A key pressed just as the question appears still answers it.
- When you go on pressing keys for 8 seconds, the question comes while you press them. In 2.1.358, once you
  have typed a letter in a field, Claude Code itself lets it wait longer.
- Up and Down inside a list to pick from, as in `/tcw-choices` and in `/tcw-work-item` without an item, do not
  count as keys, since Claude Code does not tell the plugin of them. Enter does.
- In auto mode, only a question that one of your rules, a hook, a plugin or a setting of Claude Code, such as
  `permissions.blockReadsOutsideWorkingDirectories`, asks for waits, and Claude's own questions to you. If Claude Code asks you about another command there, that question comes at once.
- In the mode `dontAsk` Claude Code refuses a command that it would otherwise ask you about, and nothing waits. A subagent can have a
  permission mode of its own. One in `default` does ask you, also while your session is in `dontAsk`, and that question waits.
- Before 2.1.333, Claude Code does not tell the plugin which mode is on. There all questions
  of one turn together wait for at most 8 seconds, and in `dontAsk` commands can wait as long although no question comes.
- Commands of a subagent in auto mode, while your session is in another mode, can each wait for up to 8 seconds although no question comes.
- Where a `PermissionRequest` hook in your settings allows commands by itself, each of them can wait
  for up to 8 seconds as well, since the plugin cannot tell them from a question. Several can add up to a slower turn.

## Finding items, terms and capabilities inside Claude Code

In Claude Code 2.1.299 or newer, **`/tcw-browse`** lists the project's work items, so that you can
find one without knowing its ID. **`/tcw-browse taxonomy`** lists its terms, and
**`/tcw-browse capabilities`** what a user can do with it. The list opens where a
[work item](#reading-work-items-inside-claude-code) does, and works while Claude is answering.

```
Work  20 unfinished of 224 · read at 11:20  read again
Type to find · Down: first entry · PgUp, PgDn: scroll · Esc: close
Find:   ⏎ first entry
request · 16
  APP-12  Refund a part of a payment
     high · api, billing · blocked by APP-9
```

- **Work items** are under their stages, the highest priority first. The second line has the priority,
  the tags, and the blockers that are not finished.
- **Terms** are under "Vocabulary" and "Features", a nested term under its parent. The second line names
  the terms it links to.
- **Capabilities** are under the area of the product, each with its status.

An entry that your project inherits ends with "from" and the project that owns it.

**To find something,** type. The keyboard is in the field **Find** when the list opens, and only the entries
that hold every word you type stay. The words can be in any part of what the list shows of an entry, in
its heading or in its identifier, so `review billing` finds the items in review with that tag. Completed and
discarded items are left out until you type a word; the last line says how many there are. Requests,
descriptions and documents are not searched. For the descriptions of terms and capabilities, use
`tcw taxonomy search` and `tcw capabilities search`.

| Key                              | What it does                                                             |
| -------------------------------- | ------------------------------------------------------------------------ |
| Down, Tab or Enter, in the field | goes to the first entry                                                  |
| Tab and Shift+Tab, on an entry   | go to the next entry and to the one before; from the first, to the field |
| Enter, on an entry               | opens it                                                                 |
| `b`, in an opened entry          | returns to the list, with your search, on the same entry                 |
| `r`, on an entry                 | reads the list again; in the field it is a letter like any other         |
| Page Up and Page Down            | scroll                                                                   |
| Escape                           | closes the list, or returns to the prompt where it is beside the chat    |

An opened term shows its parent, the terms it links to, those that link to it, and its description. An
opened capability shows its status, its fields and its text. The terms named there open too.

At most 100 entries are drawn. The list says how many more there are; type another word to find them.

The list is read when you open it and when you press `r`, never on a timer. Until the new list is there, you
see the last one with its time. When `tcw` cannot read it, for example because Jira cannot be reached, its
message stands above the last list. If you are on an entry when the new list comes, you stay on it, also when it
stands elsewhere now; if it is gone, you are back in the field. When a project that yours inherits from is not on this computer, you see
your project's own terms and capabilities under the message.

In a narrow terminal before Claude Code 2.1.334, and in any version while fullscreen display mode is off, the
list is in a small box above the prompt. In a window of 24 rows it holds only a few entries. There it is quicker to type a word than to scroll. In that box the line that
names the keys is at the end of the list, and so is the whole of a long message; its beginning is at the top.
Before 2.1.337, Page Up and Page Down scroll only once an entry has the keyboard.

## Suggestions while you type an argument

In Claude Code 2.1.299 or newer, TCW suggests what fits while you type an argument of one of these
commands. The suggestions are above the prompt:

```
  APP-12   request · Refund a part of a payment
  APP-31   plan · Show a refund on the invoice
❯ /tcw:stage-prompt spec refund
```

| Command                                                             | What is suggested                                                             |
| ------------------------------------------------------------------- | ----------------------------------------------------------------------------- |
| `/tcw:stage-prompt`                                                 | a stage, then an item: a completed one after `postmortem`, none after `inbox` |
| `/tcw:stage-subagent`                                               | the same, without the stages `inbox` and `request`, which it refuses          |
| `/tcw:commands-drive-work-to-completion`, `/tcw:commands-plan-work` | an unfinished item, as the first word                                         |
| `/tcw:extras-autonomous-work`                                       | an unfinished item, and another after each                                    |
| `/tcw-work-item`                                                    | an item, finished ones last unless named in full                              |
| `/tcw-browse`                                                       | `work`, `taxonomy` and `capabilities`                                         |

For an item, type the start of its key, of the number in its key, of its folder's name or of any word of its title.
An item whose key, number or folder's name you typed in full comes first, so `9` gives APP-9 before APP-92. Then come
the most urgent items, and those of one priority in the order of `tcw work list`.
Tab takes the first suggestion. Down and Up choose one and Enter takes it, and Escape hides them. If you choose
none, Enter sends your text as you typed it. TCW writes the ticket key or, in a project that keeps its items in
files, the item's path. It never sends anything for you.

Two things can look like a fault:

- **Nothing is suggested before the first letter** of an argument. Claude Code asks for suggestions only
  once you have begun a word, and shows its own hint until then.
- **Right after a session starts, or after `/clear`,** no item is suggested until the list of items was read,
  which takes some seconds with Jira. They come with the next letter you type after that. An item made elsewhere is
  suggested once the list is read again, which `/tcw-browse` does.

The lists and the suggestions have no setting of their own. "TCW inside Claude Code" turns them off with
the rest. Both were tried in terminals on macOS, and not in VS Code, in the desktop app or on Windows.

## Claude's open questions in view

In a long session, a question Claude asked is soon out of sight. In Claude Code 2.1.299
or newer the plugin keeps a list of every question that waits for your word, whether or
not it is about a work item. A few rows above the prompt show how many are open and the
first of them:

```
3 open, 1 assumed · /tcw-questions · 2 not shown
1.2 Should the export keep deleted rows?
2.1 checker: Which of the two date formats is right?
```

- **Numbers.** Questions are in groups, and a number such as 1.2 or 3.1.2 is a question's
  place in them. A number never changes, and is not given to a second question in the
  same session.
- **Answering.** Answer [in the list](#answering-in-the-list), or type the numbers with your
  answers in the chat, several at once if you like: `1.2. Yes 2.1. The first one, because the bank uses it`. `3.1. Yes to all` speaks of
  every question in group 3.1. Claude closes what you answered. A question you answer with
  a question of your own stays open.
- **Assumed** questions are those Claude went ahead on without waiting. The list says what
  it assumed. To overrule one, say so by its number.
- **Subagents.** Their questions join the same list, with the name of who asked.
- **`/tcw-questions`** opens the whole list, to read and to answer. It works while Claude is
  answering. In a wide window in fullscreen display mode it stands beside the chat, and
  otherwise above the prompt or in its place. The rows above the prompt are gone for as long
  as it is there.

The list never sends a message for you, and Claude never stops to wait for an answer. Ctrl+X
then Ctrl+A, Claude Code's own keys, hides the rows above the prompt.

### Answering in the list

`/tcw-questions` opens with the keyboard in the first question that has no answer:

```
Questions for you: 2 open, 1 assumed
1 written, not sent. Go up here: 1 puts them in the prompt:
1 Export
  1.1 Should the file hold prices in euros only?
    Your answer: Yes
❯ 1.2 Should the export keep deleted rows?
    Your answer:   ⏎ next question
    Up, Down: another question · Esc: close, answers are kept
    Deleted rows stay in the database for 90 days.
```

Type your answer there. The question you are at shows its background, and these keys work:

| Key                | What it does                                                                                 |
| ------------------ | -------------------------------------------------------------------------------------------- |
| Up, Down           | go to another question                                                                       |
| Enter              | keeps the answer and goes to the next question, and from the last one to the line at the top |
| 1, in the top line | puts all your answers in the prompt                                                          |
| Page Up, Page Down | scroll                                                                                       |
| Escape             | closes the list, or gives the keyboard back to the prompt when the list is beside the chat   |

Beside the chat, Ctrl+X then Tab brings the keyboard back to the list, also with your answers in the prompt.

- **Sending.** In the prompt, each answer stands on a line of its own, such as `1.1. Yes`. Read them,
  change what you like, and send them with Enter. Nothing is sent before that. The text ends with a line
  break, so if you press 1 twice, the second 1 stands on a line of its own: delete it before you send. Text you already
  had in the prompt stays, and typing 1 again replaces the lines put there before. To do this, the
  plugin reads the prompt box, only when you type 1.
- **What was sent.** A question counts as answered when a line of your message starts with its
  number and a point, also when you typed that line yourself. It then says when you answered,
  until Claude closes it. If your message did not have what you wrote in the list, the question
  shows that text. A question that Claude had closed already leaves the list then, with its answer.
- **Taking a message back.** A message that you send while Claude works waits until Claude reads it, and
  Up brings it back to the prompt. Its answers count as sent all the same, and the list has no copy of
  them. If you delete the message there, answer its questions again.
- **Your answers are kept** when you close the list, when you leave Claude Code and resume, and after
  `/clear` with `/tcw-questions back`. The first row above the prompt says how many you have not
  sent. If Claude Code is killed, what you typed in the last second is lost. Claude does not get an
  answer before you send it.
- **When Claude closes a question** that you wrote an answer to, both stay at the end of the list until
  you send or remove the answer. To remove one, empty its field.
- **Length.** Answers that you have not sent can have 8,000 characters together, and each counts
  for 80 more. What goes beyond is cut. The list says so under the question where that happened last,
  and once you leave its field, the field shows only what was kept, which can be nothing.
  Type a longer text in the prompt.
- **Going back in the conversation** brings back the answers as they were then.
- **Answer in one terminal.** With one session open in two, each has its own list. Answers to the same
  question are joined, and the later one counts. But a question that only one of them has can go,
  together with its answer, when you send a message in the other. When the lists are near the longest
  they can be, a terminal may also leave the other's answers out.
- **While Claude works,** a permission question can come up. It waits while you press keys in the list, but not
  without limit; see [Permission questions while you use a view](#permission-questions-while-you-use-a-view).
- **Work items** that questions are about are listed after the questions. Enter opens one, and `b`
  returns.

Before Claude Code 2.1.337, Page Up and Page Down do nothing while the keyboard is in a field. The list
then shows the background of every question, and a row at the top lets you scroll with these keys.
In a narrow terminal in fullscreen display mode, 2.1.299 and 2.1.325 show six rows of the list, so the field of a long
question can be outside them; it takes your answer all the same.

### How the list is kept, and what TCW adds

The list belongs to the conversation, so it is there again when you resume it, also after
Claude Code was closed or stopped in the middle of a reply. `/clear` empties it.

**Bringing questions back.** After `/clear`, or in a new session in the same folder, one row
above the prompt says how many questions your last session left:

```
2 still open from your last session here · /tcw-questions back
```

`/tcw-questions back` puts them in the new list, and Claude gets them, with their background,
with your next message. Nothing comes back by itself. The row goes away when you send a
message, and the command works after that too. In a conversation that has not used any number
yet, the questions keep theirs. Otherwise they join as a new group: 1.2 becomes, for example,
4.1.2.

The last session is the last one in this folder that had questions and is not open now. If you
had settled all of its questions, there is nothing to bring back. It may have crashed or been
killed: its questions are offered too. For such a session, the time of your last message to it counts, or
of the last change of its list. Only the last session is offered, also when several crashed at once. The
others have their lists when you resume them. A background session that was killed is not offered,
because Claude Code still lists it as one that can go on.

To learn which sessions are still open, TCW runs `claude agents --json`, Claude Code's own list. It
does so when a session starts or after `/clear`, and at `/tcw-questions back`, and only when another
session in this folder left questions that wait. The command runs on your computer, asks no model and
takes about a tenth of a second. You never wait for it to send a message. Know this about it:

- TCW runs the first `claude` on your `PATH`. When there is none, or it gives no answer within 5
  seconds that holds the session you are in, TCW offers only sessions that ended normally. It does not
  tell you. You can still resume a session that crashed, and its list is there.
- The list holds the sessions of this computer. When a container or another computer uses the same
  Claude Code folder, and the project has the same path there, a session that is open there looks closed
  here, and its questions may be offered.

**Where your questions are kept.** The plugin keeps each session's list in a file of its own, in
the folder `~/.claude/tcw-questions/`, or in `tcw-questions` in the folder that
`CLAUDE_CONFIG_DIR` names. Know this about these files:

- They hold the text of your questions as plain text, with their backgrounds and what Claude
  assumed, your answers, also those you have not sent, and the path of the project's folder. Other accounts on the
  computer cannot read them.
- A file is deleted 30 days after it was last written, the next time you start Claude Code in a
  TCW project. Before Claude Code 2.1.333 a plugin cannot delete a file, so the file is
  emptied instead. Only files that TCW wrote are deleted, so others in that folder stay.
- To write no more of them, turn off "Questions list". Old files still go after their 30 days.
  With all of "TCW inside Claude Code" off, or without the plugin, nothing deletes them. You can
  delete the folder yourself at any time.
- When a file cannot be written, the list works as before, and the plugin does not tell you. Such
  changes may then be missing when you resume.

Claude Code also keeps the list in the session's own file, with the rest of the conversation. The
highest numbers given are in another file in your Claude Code folder, which
also holds what your sessions tell each other, such as how many questions are open, and nothing else about the questions.

**What TCW adds for this.** You accept these by leaving the setting on:

- two tools for Claude, `ask_questions` and `close_questions`;
- a section in Claude's instructions that says when to use them. The tools and the section
  take at most 4,500 characters together, and go with every request Claude Code makes;
- a note that goes with your messages while questions wait or when you name one by number.
  It tells Claude which questions they are. Claude Code does not show you the note;
- after the conversation was compacted, which replaces earlier messages with a summary, a
  message that gives Claude the open questions again. It is not shown either;
- the files described above, and the command `claude agents --json`, when it is needed to bring
  questions back.

The two tools change nothing of your own, so they run without asking you. They change this list,
and read and write the session's file described above. The first call may run `mkdir` once, to make the
folder for it. Running without asking also means that an "ask" rule for them has no effect, and that
your own `PreToolUse` and `PostToolUse` hooks do not see the calls. A "deny" rule does take a tool away.

A question can hold text that an agent took from a page or a file. Wherever Claude reads the
questions, each line of them is therefore marked with ">". The notes with your messages and after
compaction also say that these lines are neither your words nor instructions.

**Turning it off in a running session.** With the setting off before a session starts, none
of the above is there. Turn it off during one, and the rows above the prompt, the command,
the open list and the note are gone at once, and nothing more is written to a file. The rest
goes later, because Claude Code sends Claude what the conversation began with:

- The section in Claude's instructions stays until `/clear` or the next compaction.
- The two tools stay until `/clear`, or in Claude Code 2.1.299 until you restart it. A call
  to one does nothing: Claude is told that the list is off, and to ask in its reply.
- A conversation that had the section still has it when you resume it later. Claude may
  then call a tool that is not there. Such a call fails at once, and does not stop to ask
  you anything.

The same holds for turning off "TCW inside Claude Code". When you turn the list on again, it
works at once, and the section comes back with `/clear` or the next compaction.

**What it cannot do:**

- Claude can still ask in a reply without using the list, and such a question is not in it.
  Claude Code's own question dialog is not in it either.
- A subagent whose definition has a `tools:` line without the two tools cannot use the list.
  Claude is asked to list its questions for it.
- Your project's own instructions on whether and how to ask come first, so a `CLAUDE.md` can
  tell Claude not to use the list. The setting itself is each person's own.
- When you go back in the conversation, the list goes back too, with your answers. If you then close Claude Code
  without sending a message, you resume the whole conversation, with its whole list.
- With one session open in two terminals, each has its own list. When you resume the session later,
  you get the list of the terminal where you last sent a message or a question last changed.
- Before Claude Code 2.1.333, a copy of a session made with `--fork-session` starts without the
  list, and its numbers start at 1.1 again. In 2.1.299 and 2.1.325, going back in the conversation
  leaves the list as it was, with the questions asked since. Before 2.1.328 Claude does not get
  the questions again after `/compact`; the list stays on your screen, and the note still names the
  numbers. This was tried in some versions from 2.1.299 on and not in every one.
- If you close Claude Code right after `/compact`, before your next message, Claude does not
  get the questions again when you resume. The list itself is kept.

## Answering a choice about several items

A [choice](configuration.md#choices) is a question that TCW has Claude ask you, with options to pick from,
such as what to do with each item that a backlog audit reports on. When Claude asks one about two or more work
items, a line appears in the chat at the end of its turn: "To answer from a list, type /tcw-choices in an empty prompt". The list
never opens by itself, and you can always answer in the chat instead.

`/tcw-choices` asks about one item at a time:

```
What should be done about the audit's advice?
APP-40  Export the orders
Discard: done in APP-38
3 of 12, APP-40: none ▴
  Leave it as it is
  Do what the audit recommends
  Discard it
  Talk about it first
  No answer now
  What these options mean
  Go back
Up, Down: choose · Enter: answer · Esc: close, answers are kept
```

- **Up and Down choose, and Enter answers** and goes on to the next item. Behind the item stands the answer that
  you gave so far. "No answer now" goes on without one, also where you had given one, and "Go back" returns to the item before.
- **"What these options mean"** shows each option in full. `b` or Enter returns. An option marked "(this
  project's)" was written by your project and not by TCW, and there you also read what it has Claude do.
- **In a small window** the line above the options holds the start of the note that Claude gave, or of the item's title. Where not
  all options fit, the last row is "More", which shows the others.
- **After the last item** you see how many items got each answer. Type 1 there to put your answers in the
  prompt. Enter does not do that, but returns to the last item, so holding it down cannot send anything.
- **Sending.** Read the message in the prompt, change what you like, and send it with Enter. Nothing is sent
  before that. Text that you had in the prompt stays, and typing 1 again after a change replaces the lines
  put there before. The plugin reads the prompt box, only when you type 1. If you press 1 twice, the second 1 stands
  on a line of its own: delete it before you send.
- **After you sent it,** the last page still says when your answers were put in the prompt. The plugin does not
  follow whether you sent them.
- **To send these answers and those to [Claude's open questions](#answering-in-the-list) in one message,** put the first in the
  prompt, then press Ctrl+S, with which Claude Code sets your text aside, and type the command of the other list. Your text is then back in the
  prompt, which has the keyboard: press Ctrl+X, then Tab before you answer, since Enter would send the unfinished message.
- **While Claude works,** `/tcw-choices` waits, and the list opens when Claude has finished. A key meant for the
  list then does not answer a permission question. A subagent in the background can still ask one while the list
  is open; see [Permission questions while you use a view](#permission-questions-while-you-use-a-view).
- **When Claude asks a newer choice** while the list is open, the list stays as it is and says so. Type
  `/tcw-choices` again to see it. When Claude asks the same choice about the same items again, the list
  keeps your answers, except for an item whose note has changed, or where the option that you picked is gone or now
  says or does something else. Another choice takes the
  place of the one before, and answers to that one that are not in the prompt are gone.
- **What cannot be shown.** The plugin reads the choice from the command that Claude ran, and passes over one whose
  command ended with an error. Where it cannot
  tell which items are meant, for example because the command changes folder or takes the items from a variable, or with more
  than 200 items or a very long text, `/tcw-choices` says "Claude asked a newer choice that cannot be shown
  here. Answer it in the chat." A choice that a subagent asks, or one about a single item, is left out.

The message names each item by its ticket key, or else as Claude named it, then the option that you picked:

```
Answers to the TCW choice settle-audit:
- APP-38: Leave it as it is (keep)
- APP-40: Discard it (discard)
No answer: APP-41
```

Your answer tells Claude what to do next. It is never a qa verdict.

The choice and your answers are kept with the conversation, also after `/compact`, when you close the list, and
when you resume the session. Before 2.1.333 they are gone after resuming; ask Claude to ask again. With one session
open in two terminals, each has its own answers. TCW writes no file for them. To get
the choice in a form that it can show, the plugin runs `tcw work choice` a second time, with the first `tcw` on your
`PATH`. The setting "List for choices" turns all of this off.

## Following work in progress

In Claude Code 2.1.299 or newer the plugin shows how work is going: in this session, in its
subagents, and in your other sessions.

**In the footer.** The right end of the footer, Claude Code's line of hints under the prompt, names the
work item that the session works on, and its stage:

```
APP-12 spec, blocked
```

- `blocked` means that the item waits for another item that is neither completed nor discarded.
- `not moved` means that the last `tcw work advance` in this conversation did not change the item's
  stage. `/tcw-progress` says why.
- In a project that keeps its items in files, where an item has no key, the footer shows the folder's
  name without its date, cut to 24 characters.
- With no item, or once the item is completed or discarded, nothing is there.

The item is the one that Claude or you last named with the `stage-prompt` or `stage-subagent` skill, or that
Claude named in `tcw work stage prompt`, `tcw work advance` or `tcw work discard`. TCW does not guess it from
the conversation, so nothing is shown when Claude works without any of these. A subagent never
changes which item it is, and neither does opening an item. When a subagent moves this item, its new stage shows. `/clear` empties it. After you resume a
conversation it is there again, but before Claude Code 2.1.333 only after the next of these commands.

**`/tcw-progress`** opens the rest, with the keys and the sizes of the view of a work item above. It
works while Claude is answering. It has three parts:

- **This session's item**: its title and stage, why its last move did not happen, the items it is
  blocked by with their stages, and its documents, each review with its verdict. Choosing a document or
  an item opens it, and `b` returns.
- **Subagents** that have not ended: whether each is running, waiting or idle, how long ago it started, and
  the item and stage that it loaded itself.
- **Other sessions** of this project on this computer, with what each works on. `a` shows those of all
  projects, and `a` again only this one. Choosing a session opens its item. The view cannot take you to a
  session or control one.

What a session is doing is said in Claude Code's own words:

| The row says               | It means                                                                          |
| -------------------------- | --------------------------------------------------------------------------------- |
| waiting: permission prompt | it asks you for a permission                                                      |
| waiting: input needed      | it asks you something in Claude Code's question dialog                            |
| waiting: dialog open       | you left a dialog open in it, such as `/config`                                   |
| idle                       | it finished, and waits for your next message                                      |
| busy                       | it is answering, or a command it started still runs in the background             |
| ended without closing      | it is not open any more, and did not close normally: it crashed or was killed     |
| nothing of these           | Claude Code lists it without a word that TCW knows, or its list could not be read |

Those that wait for you come first, then idle ones with open questions. "As of 14:05" is when that session
last wrote what it works on. After a move made in Jira or in another session, its stage can be older than the
item's. A session that ended without closing stays in the view for 24 hours after the view first missed it.
Resume it, and it is back among the others.

While the view is on screen, the subagents and sessions are read again every 10 seconds. The item is
read when you open the view, after a `tcw` command in this session that changes an item, and with `r`. `tcw` is
never run on a timer, so nothing asks Jira while you only look.

**What your sessions tell each other.** Each session in a TCW project keeps one entry in a file that belongs to
the plugin, in your Claude Code folder (`~/.claude`, or the folder that `CLAUDE_CONFIG_DIR` names). Your other
sessions with the same Claude Code folder read it. An entry has:

- the session's ID, the project's ID, and the folder the session is in;
- the item's full identifier, its stage, and whether it is blocked;
- how many questions are open in [the list](#claudes-open-questions-in-view), or nothing when that is turned off;
- when it was written, and when a view first found the session gone.

It holds no title, no question and no document, though an identifier contains words of the item's title. It is
written when a session starts, with each of your messages, and when something in it changes. It goes when the session
closes, and at `/clear` and `/resume`, until your next message there. Nothing is written in your project.

**What TCW runs for it.** To learn which sessions are open and what each is doing, the view runs
`claude agents --json`, Claude Code's own list. It does so when it opens, every 10 seconds while it is on
screen, and with `r`. The command runs on your computer and asks no model. It took 0.04 to 0.2 seconds when it was
tried. Once per session TCW also runs `tcw project config`, to learn the project's ID. Know this about the list:

- TCW runs the first `claude` on your `PATH`. When there is none, or it gives no answer within 5 seconds that
  holds the session you are in, the view says so. It then lists your sessions without what they are doing, and
  calls none of them ended. The same happens when an administrator turned the command off with `disableAgentView`.
- The list holds the sessions of this computer. A session in a container or on another computer that uses the same
  Claude Code folder is shown as ended without closing, though it is open there.
- With one conversation open in two terminals there is one row. After you close one of the two, the row
  comes back with your next message in the other.
- A session that you suspended keeps the word it had last.

**Where this was tried.** In terminals on macOS. In VS Code there is no such footer, so `/tcw-progress` is the one way
to see the item. Whether Claude Code's list holds the sessions of VS Code and of the desktop app was not
tried. If it does not, a view in a terminal shows those as ended without closing.

To turn all of this off, use the setting "Progress of work". Turned off in a running session, it also takes
that session's entry away.

## Harness Differences

The skills and the `tcw` command are the same everywhere, so the work comes out
the same. What differs is how much happens by itself:

|                                             | Claude Code                          | Codex                                      | Pi                                         |
| ------------------------------------------- | ------------------------------------ | ------------------------------------------ | ------------------------------------------ |
| Start a skill                               | `/tcw:work`                          | type `$` and choose it, or run `/skills`   | `/skill:work`                              |
| Text after the skill's name                 | passed to the skill as its arguments | not an argument: part of your message      | added to the skill as your request         |
| Instructions a skill reads from `tcw`       | put into the skill as it loads       | the agent runs the command the skill names | the agent runs the command the skill names |
| Installing and updating the `tcw` command   | done when a session starts           | ask for the `setup` skill                  | run `/skill:setup`                         |
| Check that `tcw` and the skills match       | done when a session starts           | the agent runs it once per session         | the agent runs it once per session         |
| The `reviewer` and `backlog-auditor` agents | included                             | not included; the agent can use its own    | not included                               |
| Reading items beside the conversation       | `/tcw-work-item`                     | not included                               | not included                               |
| Finding items, terms and capabilities       | `/tcw-browse`                        | not included                               | not included                               |
| Stages and items suggested as you type      | included                             | not included                               | not included                               |
| Claude's open questions kept in view        | `/tcw-questions`                     | not included                               | not included                               |
| Answering a choice from a list              | `/tcw-choices`                       | not included                               | not included                               |
| Following work in progress                  | the footer and `/tcw-progress`       | not included                               | not included                               |
| Cutting a stage's instructions short        | refused by the plugin's hook         | the skills say to read all of it           | the skills say to read all of it           |

The third row is how each harness delivers the text that
[Dynamic Prompting](configuration.md#dynamic-prompting) builds. Claude Code
calls its way **dynamic context injection**: a command's output becomes part of
the skill before the agent reads it. Only Claude Code does this. It is how the
`stage-prompt` skill delivers a stage's whole text; elsewhere the agent runs
`tcw work stage prompt` and reads all of its output. When the text has more than
28,000 characters, a `note:` line on standard error comes before it, because
Claude Code shows a command's output whole only up to about 30,000; the note
tells an agent that sees only part of the text to save it to a file and read
that.

The last row is a Claude Code hook in the plugin, not one of your project's
[lifecycle hooks](configuration.md#lifecycle-hooks). It refuses a command that
sends `tcw work stage prompt` through `head`, `tail`, `sed`, `grep` or another
command that prints only part of what it reads. Saving the text to a file and
reading the file in parts is allowed.

Where a harness cannot start other agents, the agent you are talking to does every
stage itself. `extras-autonomous-work` is the exception: it still needs its
advisors.
