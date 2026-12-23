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
Escape returns to the prompt. `n` and `p` turn the parts of a very long document, and
`w` gives a small view the whole window. If the prompt already held text when the item opened,
empty it and press Ctrl+X, then Tab, to move to the item. Your text is never changed.

Before Claude Code 2.1.334 an item cannot take the whole window, so in a narrow terminal
it stays in a small box above the prompt and `w` is not offered. Before 2.1.337 the title
and the keys scroll away with the rest.

What is shown is as fresh as the time beside it. Nothing is read on a timer, so press
`r` to see a change made elsewhere. When Jira cannot be reached, the item's documents
still open.

Two settings of the `tcw` plugin, both on, are in Claude Code's `/config` menu:

| Setting                | Off                                                     |
| ---------------------- | ------------------------------------------------------- |
| TCW inside Claude Code | none of this appears; TCW's skills work as before       |
| Titles in replies      | replies are left as Claude wrote them; the rest remains |

In a folder that belongs to no TCW project, nothing appears.

When you install the plugin, Claude Code may say that two options are not yet set.
Both have a default, so there is nothing to do. When you copy several lines of a
reply whose IDs are links, each line starts with two extra spaces.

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
