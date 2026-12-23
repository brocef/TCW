# Spec — Give the TCW plugin its own interface in Claude Code

A **mod** is code in a Claude Code plugin that runs inside Claude Code and can
draw in its interface. A **pane** is the area a mod opens for its own content:
beside the chat in Claude Code's fullscreen display mode when the terminal is
wide enough, above the prompt otherwise.

This item is a parent. Its spec settles what the parts share and where one
part ends and the next begins. Each part gets its own spec.

**Changed 2026-12-22:** C1 (TCW-269: titles, summaries and question numbers without
a mod) left this item at the requester's word, to become part of optional,
configurable instructions for all TCW work. The other children keep their names,
C2 to C6, and none waits for it.

## Capability changes

The parent declares none in `capabilities.yaml`, so that no record is declared
twice. Expected in the children, under `tcw.capabilities/`:

| Child | New                                                                           | Changed                                                                                             |
| ----- | ----------------------------------------------------------------------------- | --------------------------------------------------------------------------------------------------- |
| C2    | `plugin/read-an-item-inside-claude-code`, `plugin/turn-the-interface-off`     | `work/read-a-work-item`                                                                             |
| C3    | `plugin/keep-open-questions-in-view`                                          | none                                                                                                |
| C4    | `plugin/follow-work-in-progress`                                              | none                                                                                                |
| C5    | `work/configure-choices`, `plugin/answer-a-choice`                            | `skills/extras-autonomous-work`, `skills/commands-drive-work-to-completion`, `work/run-a-procedure` |
| C6    | `plugin/browse-records-inside-claude-code`, `plugin/complete-skill-arguments` | none                                                                                                |

New taxonomy, declared by the first child that needs it: a Feature for the
interface itself (C2), and the terms "open question" (C3) and "choice" (C5).

## Problem

- **Agents are told to give identifiers, and never told to give titles.** The
  `work` skill says to report the full identifier "in full"
  (`skills/work/SKILL.md:26-28`) and says nothing about a title. An identifier
  holds words from the title, but agents shorten it to the ticket key.
- **Agents are told to ask, but not how to make the question answerable.**
  The qa text says "Ask them for it" (`tcw/work/prompts/qa.md:63`), and the
  request text "Ask the user what is unclear" (`tcw/work/prompts/request.md:53`).
  No stage text or skill says to summarise what is being decided, to say where
  the document is, or to number questions so that two sets cannot be confused.
- **Nothing keeps a question in view.** The plugin runs two shell hooks in
  Claude Code, one installing the CLI and one refusing a shortened stage prompt
  (`hooks/hooks.json`). Neither draws anything.
- **`tcw` does not say which documents an item has.** The record that
  `tcw work show --json` and `tcw work list --json` print holds the item's
  folder and no list of documents or verdicts (`tcw/work/record.py:27-47`). A
  reader outside the CLI would have to work out paths itself, which the `work`
  skill forbids.
- **Choices exist only as prose.** "Ask the user whether to run the remaining
  stages in this session or hand some to subagents"
  (`skills/commands-drive-work-to-completion/SKILL.md:19-22`) cannot be changed
  by a project, or drawn as a list by a program.

## Goals

1. A person can answer an agent's question without opening a browser.
2. A person can find every unanswered question of a session in one place.
3. A person can see where work in progress stands without asking.
4. A project can change the choices TCW offers.
5. Codex and Pi users get the choices as text, and lose nothing they have today.

## Non-goals

- An interface for Codex or Pi, or following sessions on other machines.
- Replacing Jira, the plugin's two hooks, or the local web app (`tcw serve`).
  The web app edits records in a browser; the pane reads them in the session.
- Changing which moves need a person, or who that person is.
- Letting a project add its own drawing code. Another plugin can already do that.
- Editing any record from the mod.

## Design

### Children

Each child depends on the ones named, recorded as blockers.

| #   | Child                        | Delivers                                                                                                                                                                                                                                                                                                                                                                                                         | Depends on |
| --- | ---------------------------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ---------- |
| C2  | The mod and its reading pane | The mod, its off switch and its tests. A pane showing an item's title, stage, request, comments and documents. Opened by a typed command, by picking with the keyboard from the items mentioned recently in the chat, or by clicking an ID in a reply where clicks are supported. An item's title is drawn beside its ID in a reply, without changing the message. A `documents` list in `tcw work show --json`. | none       |
| C3  | Open questions               | The question list (D2). Items waiting for a person (D7) moved to TCW-281 on 2026-12-22.                                                                                                                                                                                                                                                                                                                          | C2         |
| C4  | Progress tracking            | A view of the item this session is working on (D5), its subagents, and other sessions (D4).                                                                                                                                                                                                                                                                                                                      | C2         |
| C5  | Choices and actions          | Choices defined by TCW and changed by projects (D3), printed as text everywhere. Drawing them in the mod moved to TCW-282 on 2026-12-22.                                                                                                                                                                                                                                                                         | C2         |
| C6  | Browsing and completion      | Lists of work, taxonomy and capabilities, and suggestions for stage and item arguments.                                                                                                                                                                                                                                                                                                                          | C2         |

C2 comes first. C3 to C6 can follow in any order; the
requester's order is C3, C4, C5, C6.

### Shared decisions

**D1. The mod never speaks for the person.** The person has the mod put text in
the prompt box, by typing 1 (changed 2026-12-23 from a button, on which a second
Enter sent the text unread), and then presses Enter. The mod never submits a prompt, moves an
item or posts a comment. A sentence such as "Accepted: …" is then sent by the
person, so the rules on who decides (S-1) need no exception. Text already in
the prompt box is kept; the mod adds to it.

**D2. Question numbers.** A question's number is its position in nested groups,
such as 3.1.2, in one sequence for the whole session. A number is never given
to a second question, and answering or withdrawing one leaves a gap. Each group
has a title.

- The mod gives out the numbers. It offers the agent tools to add
  questions to a group, and to close one as answered or withdrawn. An agent
  closing a question it answered itself says what it assumed, and the list
  shows that, so the person can overrule it.
- The list is kept with the conversation: it survives resuming and compaction
  (Claude Code replacing earlier messages with a summary), and `/clear` empties
  it. It is session data, so TCW writes no file for it in a project. The mod keeps
  a copy in the person's own Claude Code folder, one file for each conversation,
  removed after 30 days. After `/clear`, or in a new session of the same folder,
  the person can bring back what the last one left open. A question that others
  need goes in a handoff or a comment, as today.
- A subagent's question joins the same list, marked with who asked.

**D3. TCW defines the choices, and the mod draws them.** A choice is a question
with options, each having an ID, a label, a description and the instruction the
agent receives. TCW ships the choices with default options. A project changes
the options under a new `work.choices` key, which follows the rules
`work.procedures` has today: only names TCW knows, and `inherit: true` to keep
TCW's own. Options are text. A command or a file path to run is refused. `tcw`
prints a choice as text where the agent needs it, so Codex and Pi show the same
options, and as JSON for the mod. The shipped choices are: which items to work
on, how to carry out an item's stages, and what to do with each item in a
backlog audit. C5's spec settles the exact key, and whether a project may attach
a choice of its own to a stage.

**D4. Claude Code says which sessions are open, and the mod's own storage what each works on.** The mod reads
`claude agents --json` for which sessions are open and whether each is busy, waiting for the person or idle. For
the view of other sessions it does so only while that view is on screen. Each session writes one entry: its ID, project,
folder, item, stage, whether that is blocked, number of open questions, and the time. It writes the entry when it
starts, before each message of the person and when one of these changes, and removes it on exit. An entry whose
session is not open is shown as "ended without closing", and is deleted 24 hours after a view first found it so. The view covers
sessions in the same project unless the person asks for all. No question text or item content is stored in an entry.
TCW-271 uses the same list, at a session's start and when questions are brought back, to tell a killed session from
one still open, and offers its questions.

_Changed 2026-12-23 by the requester._ Each session first renewed its entry every minute, with its state, and one not
renewed for 3 minutes was shown as "not responding".

**D5. The item a session is working on** is the last one it moved, or loaded a
stage for, in the main conversation. TCW records none, and the mod does not
guess: with no such item, it shows none. The view stays on that item while the
person browses others.

**D6. When the mod appears.** It is on by default, with one setting to turn it
off, and does nothing outside a TCW project. It draws only when it has something
to show, and opens a pane only when the person asks. It registers nothing in a
session with no screen, such as `claude -p`. Every action has a key or a typed
command; clicking is an extra. Nothing depends on the width of the terminal or
on fullscreen display mode.

**D7. The mod reads through `tcw` alone.** It runs `tcw … --json`, and reads only
document paths that `tcw` printed. It never talks to Jira itself. Which sessions are open is not
TCW's to know, so that comes from Claude Code (D4). Three limits follow:

- It never runs `tcw work advance --dry-run`, which runs the project's `pre`
  commands before stopping (`tcw/work/advance.py:291-300`). It shows recorded
  blockers, and the refusal text of a move the agent really made.
- It never asks `tcw` for items on a timer, since in Jira mode each request uses
  the network. It asks at session start, after a `tcw` command that changes an
  item, and when the person asks, and shows the time of the last answer.
- "Waiting for a person" means items in the inbox, and items at a stage the
  backend keeps (request and qa in Jira). On the filesystem, whether a person
  decides qa is written only in a project's prose, so those items are not listed.

**D8. Packaging.** The mod is named in a hook file of its own,
`hooks/claude-code.json`, which also holds an empty `hooks` entry. Only
`.claude-plugin/plugin.json` points to that file. `hooks/hooks.json` keeps the two
shell hooks and never names the mod. The mod ships as source and needs no
installed packages, so it adds nothing to `dependencies` in `package.json`.

_Corrected 2026-12-22._ This first said that the mod goes in `hooks/hooks.json`, and
that Codex never loads it. Codex 0.179 does read that file, and rejects all of it
over the mod's entry. TCW-270's spec records the tests.

### Alternatives considered

- **A status line.** One line cannot hold a document or a list of questions, and
  it would replace the user's own.
- **The local web app.** It already shows items, but in a browser, which is the
  trip the request wants to avoid.
- **Question numbers kept by a new `tcw` command.** It would work in every
  harness, but Codex and Pi have nowhere to show the list, and it would add a
  file format for data that ends with the session. TCW-269 may give them the
  numbering rule as text.
- **Buttons that submit at once.** Quicker, but Claude Code marks such a message
  as the mod's, so it could not serve as a person's decision.

## Abstraction litmus test

- **`documents` in `tcw work show --json` (C2).** No new backend operation. Stage
  documents and rounds belong to the repository in both modes, so `tcw` may read
  them as files. It is part of the model's output, not of the filesystem backend.
- **`work.choices` (C5).** Configuration, read like `work.procedures`. No backend
  operation.
- **Everything else** is display in one harness, and stays out of the model.

No child adds or changes one of the twelve backend operations.

## Use cases

- **UC-1:** a single project needs no configuration, and its `tcw` commands get
  no slower.
- **UC-3, UC-4:** the active project is the one the session's folder is in.
  Another project's item is read by its full identifier. Paths come from `tcw`,
  so a store in another repository works. C2 tests this with two repositories.
- **UC-5:** lists come from `tcw work list`, which already keeps only this
  project's tickets.
- **UC-6:** a project missing from the machine is shown with `tcw`'s own message.
- **UC-2, UC-7, UC-8:** nothing new. D4 separates sessions by project, so two
  families do not mix unless the person asks for all sessions.
- **S-1:** met by D1. The person at the prompt may not be the one who decides, so
  the text a button prepares never names who decided.
- **S-2:** met by D3 and D8.
- **S-3:** both backends. D7 says where "waiting for a person" differs.
- **S-4:** two worktrees of one project count as the same project in D4, and each
  entry shows its folder.
- **S-5:** the off switch is a Claude Code setting, not a TCW key. `work.choices`
  is shared, and is not added to the keys a personal file may set.
- **S-6:** nothing is registered without a screen, and no question waits for
  input. An unattended run at a screen lists its questions, and goes on.
- **S-7:** the mod changes no item.
- **S-8:** with Jira unreachable, documents still open, and the last list stays
  with its time and the error.
- **S-9:** the mod checks `tcw`'s version, and says to update when a field it
  needs is missing. An older `tcw` need not read `work.choices`.
- **S-10, S-11, S-13:** the mod writes no file in a project and never uses git.
  A project without work items still gets the question list and browsing.
- **S-12:** `tcw` is started without a shell. C2 tests Windows, macOS and Linux as
  far as Claude Code's own test command allows.

The checklist's ten questions are answered by the entries above. This is a new
situation for that document: **a person following several sessions at once**. C4
adds it.

## Acceptance criteria

For the parent, checked once every child is complete:

1. Withdrawn: it tested C1. The numbers of the others stay as they were.
2. In an 80-column terminal without fullscreen display mode, using only the
   keyboard, a person can open an item by its key, read its spec, and return to
   the prompt.
3. In a session where two groups of questions were added and the first question
   answered, every remaining number is unchanged, and a new question gets a
   number not used before. This still holds after the session is resumed.
4. `claude plugin validate`, which lists every call a mod makes, lists no
   `$.prompt.submit` and no `$.session.send` for the TCW plugin.
5. The mod's source holds no `--dry-run`, and with a session left idle for 10
   minutes in a Jira project, the mod starts no `tcw` process.
6. When a session is killed, an open progress view in another session of the same project shows
   it as "ended without closing" within 20 seconds. _Changed 2026-12-23 with D4._
7. A project that changes one option of a shipped choice sees the change in both
   the text `tcw` prints and the mod. `tcw validate` refuses an option holding a
   command.
8. Typing a TCW skill's item argument suggests items by key and by words of the
   title.
9. With the setting off, outside a TCW project, and under `claude -p`, the mod
   draws nothing, registers no tool, and starts no `tcw` process.
10. On a Claude Code older than 2.1.299, the first version that loads this
    mod, the plugin still loads, and both existing hooks still run.

### Coverage

A cell names the child whose tests hold the criterion against that decision.

| #   | D1                                        | D2  | D3  | D4  | D5  | D6  | D7  | D8  |
| --- | ----------------------------------------- | --- | --- | --- | --- | --- | --- | --- |
| 2   | n/a: reading only                         | n/a | n/a | n/a | n/a | C2  | C2  | n/a |
| 3   | n/a                                       | C3  | n/a | n/a | n/a | n/a | n/a | n/a |
| 4   | C2, then every later child                | n/a | n/a | n/a | n/a | n/a | n/a | n/a |
| 5   | n/a                                       | n/a | n/a | C4  | n/a | n/a | C2  | n/a |
| 6   | n/a                                       | n/a | n/a | C4  | C4  | n/a | n/a | n/a |
| 7   | C5                                        | n/a | C5  | n/a | n/a | n/a | C5  | n/a |
| 8   | n/a: suggestions fill the prompt box only | n/a | n/a | n/a | n/a | n/a | C6  | n/a |
| 9   | n/a                                       | C3  | n/a | C4  | n/a | C2  | C2  | n/a |
| 10  | n/a                                       | n/a | n/a | n/a | n/a | n/a | n/a | C2  |

There is no code yet for an `n/a` to cite. Each child's spec repeats this table
for its own criteria, with file and line.

## Risks

- **Mods are new, and the interface may change.** Keep all calls to it in the mod,
  and run Claude Code's plugin tests before each release.
- **Agents may still ask in ordinary prose**, and such a question is not listed.
  The author of a similar mod, CC-Docket, reports this. C3 measures how often
  before it is called done.
- **Clicking an ID** is documented only for the terminal's fullscreen display mode.
  Redrawing replies to add links and titles could also disturb copying and long
  replies. If it does, C2 drops both and keeps the typed command and the keyboard
  picking.
- **Space.** A pane above the prompt pushes the chat up. D6 opens it only on request.
- **Running code.** Mods have the user's own permissions. The README says so, and
  names the setting.

## Notes

What was checked, on 2026-12-22: Claude Code 2.1.356's `claude plugin validate`
accepted a throwaway plugin whose `hooks.json` held both a shell hook and a mod.
Filling the prompt box, keeping data with a conversation or across sessions, the
session ID, prompt suggestions and presses on links are described in Claude
Code's published types. None of them was tried in a running session.

The example mods in the request were read about, not run.

The requester approved D1, D2, D3, D4 and D6 as written on 2026-12-22. Later that day they
approved two changes: the copy of the question list in D2, and the folder and state in D4. On
2026-12-23 they decided that D4 takes the open sessions and their state from Claude Code's list. TCW-272's
spec records the trials.

**How the rest is delivered, decided 2026-12-23.** The requester does not want to test each child item as it is finished. All of
the rest is built and reviewed on the branch `tcw-267-plugin-interface`, and they test it at the end by doing real work
with it. So:

- a child item stays at qa, without a verdict, until then;
- the branch is merged into `main` once they accept it;
- they had been asked four things about TCW-281's spec and gave no separate answer. The lead session goes ahead as it
  recommended: typing 1 puts the answers in the prompt, no list of waiting work items, the background only for the chosen
  question, and the box closes after that. They judge these in the same test.
