# Spec — Follow the progress of work in Claude Code, including subagents and other sessions

_Approved on 2026-12-22. The requester agreed to keep only the item, its stage and "blocked" always in
view, and added two things: whether another session is working, waiting or idle (rule 6), and the
questions of a session that was killed (rule 8). Neither addition was reviewed or tried yet._

Terms: a **mod** is plugin code that runs inside Claude Code and can draw in its interface.
A **pane** is the area a mod opens for its own content. The **footer** is Claude Code's line
of hints under the prompt box. The **item in hand** is the work item a session is working on.
D1 to D8 are the shared decisions in TCW-267's spec. "Tested" means a run described under
[Notes](#notes). "Documented" means read in Claude Code's published types and not tried.

## Capability changes

- **New:** `plugin/follow-work-in-progress`.
- **Changed:** `plugin/turn-the-interface-off`, which gains a setting.
- **Changed taxonomy:** the Feature `claude-code-interface` covers this view too.

## Problem

- Nothing shows which item a session is working on. The mod draws a pane when asked and
  titles in replies (`hooks/mod/register.tsx`), and neither knows what the session is doing.
- A refused move is explained once, in the output of a command (exit code 3,
  `tcw/exit.py:13`), which Claude Code folds into "Ran 1 shell command · 1 failed" (tested).
- Claude Code lists a session's subagents, but not the item or stage each is working on.
- Claude Code gives a mod no list of the person's other sessions. To learn where they stand,
  a person looks at each terminal.

## Goals

1. The item in hand, its stage and whether it is blocked are always on screen, in the terminal
   and the desktop app. VS Code has no place for them, so there goal 2 is the one way.
2. One command shows that item's documents, reviews and blockers, why its last move did not
   happen, the subagents at work, and the other sessions.
3. A session that stopped without closing is recognisable, and the questions it left open can be
   brought back.
4. A person sees which of their other sessions wait for them.

**Narrower than the request,** as the requester agreed: it says that documents, reviews and
blockers "are in view". Here they are one command away, because the footer has room for a few
words only. The view stays open for as long as the person leaves it.

## Non-goals

- Controlling another session or a subagent, and sessions on other machines.
- Finding the item from the text of the conversation. D5 says the mod does not guess.

**Left for later,** so that the first version stays small:

- a message on screen when another session stops responding;
- finished subagents, and a history of stages;
- reading the documents again whenever a file is saved;
- following an item of another project that was named only by its key.

## Design

**1. Where it runs.** It is part of TCW-270's mod and starts under the same conditions: a TCW
project, a session with a screen, and the `interface` setting on. A new setting, `progress`,
on by default, turns off this part alone: no label, no command, no timer, and nothing shared
with other sessions. The mod names only events that Claude Code 2.1.299 knows. Those needed
here are `tool.call`, `command.run`, `agent.spawn`, `turn.complete`, `session.end` and
`ui.render` (tested there).

**2. The item in hand.** It is the item of the last of these in the main conversation:

- a shell command `tcw work advance`, `tcw work discard` or `tcw work stage prompt`, with any
  options of `tcw` before `work`. The name `tcw` must stand where a command starts, so the
  same words inside a commit message do not count. `--dry-run` does not count as a move;
- the `stage-prompt` or `stage-subagent` skill, whether Claude loads it or the person types it.

All of these are visible to a mod (tested). The name is looked up in TCW-270's list of the
project's items, by every name `tcw` accepts: key, folder name, id-path (a child's folder under
its parent's, such as `<parent>/<child>`) or full identifier. TCW-270's lookup does not know the
id-path yet, and gains it. A full identifier of another project
is taken as it stands. Any other name, such as a shell variable, changes nothing. What a
subagent runs never changes the item in hand, and opening an item in the pane does not either. When one shell command
holds several of these, the last one counts, here and in rule 4.

The item is kept with the conversation, so it returns after resuming, and `/clear` empties it.
In Claude Code 2.1.299 it does not return after resuming (tested), and is empty until the next
command above.

**3. The label.** The right end of the footer shows the item's key and stage, such as
`TCW-272 spec`. On the filesystem, where items have no key, it shows the folder's name without
its date, cut to 24 characters. When a blocker is neither completed nor discarded, by the same
list of items, it adds `, blocked`. After a move that did not happen (rule 4) it adds
`, not moved`. There is no label without an item in hand, or once that item is completed or
discarded.

At 80 columns a label of 12 characters took no row of its own. One of 31 characters took one
extra row when Claude Code's own hints were long (tested). The label is dim and carries no
warning sign.

**4. A move that did not happen.** After `tcw work advance` in the main conversation, the mod
already reads the list of items again (`hooks/mod/items.ts`). The move did not happen when the
command ended with exit code 3, or when both of these are true:

- the list gives the item the stage it had before; and
- no line of what the command printed is a stage's name alone, other than the stage before.
  `tcw` prints the new stage on a line of its own when a move succeeds.

The pane then says "The last move did not change the stage", with the time and what the command
printed, at most 2,000 characters.

The exit code alone is not enough, because agents often shorten output with a pipe, and the code
is then lost (tested). The list alone is not enough either, because it can be out of date: Jira's
search can lag behind a move. So the printed text counts too.

- Only exit code 3 counts when the list cannot be read, when the item is another project's, when
  no earlier stage is known, and when the command names or enters another folder (`-C`, `cd`). In
  that last case the list is this folder's, and another checkout can have moved the item (tested).
- When the printed stage and the list differ, the label shows the printed one until the list
  gives a stage other than the one before the move.
- A command started in the background is not judged, since its result comes later.
- The text goes when a later move succeeds or another item is in hand. The mod never asks
  whether a move would succeed (D7).

**5. The view.** `/tcw-progress` opens TCW-270's pane, with that pane's size rules, keys and
limits in older versions, and works while Claude is answering. It has three parts:

- **This session's item:** title, key and stage; the text of rule 4; blockers, each with its
  stage; and documents, each review with its verdict. A document or blocker opens as in
  TCW-270, and `b` returns. With no item in hand, one sentence says what sets it.
- **Subagents** that have not ended: the name or description, whether it is running, waiting or
  idle, how long ago it started, and the item and stage it last loaded itself, by the commands
  in rule 2. A subagent started by the `stage-subagent` skill receives its stage without a
  command. Its item and stage come from the skill's call, if only one such call is running.
  This part changes when an agent starts or ends a turn, and at each renewal in rule 6.
- **Other sessions** of this project: whether it is working, waiting for the person or idle, then item,
  stage, number of open questions, folder, and when the session last renewed its entry. Those that wait
  for the person come first. One with no item says so. Choosing a row opens its item.
  `a` switches between this project and all projects.

The item is read when the view opens, after a `tcw` command in this session that changes an
item while the view is open, and on `r`. The view shows when that was. Each such read also corrects
the label and the shared entry. Until then, a move made in Jira or by another session leaves both at
the old stage, since nothing tells the mod of it. Nothing asks `tcw` on a
timer.

**6. What sessions share.** Each session keeps one entry in the mod's own storage, a file in
the person's Claude Code folder that all sessions of that folder share (tested). It holds the
session's ID, project ID, folder, item's full identifier, stage, number of open questions, state, and the time. It holds no title, question, request or document. An identifier does contain words of
the title. The number comes from TCW-271's list, and is left out when that part is off.

- **The state** is `working`, `waiting` or `idle`, as Claude Code itself tells a mod that asks
  (documented). It needs no event that an older version would refuse. The mod asks at each message, at the
  end of each turn and at each renewal, so a session that begins to wait in the middle of a turn is shown
  as waiting within a minute. Where Claude Code does not tell, as in 2.1.299, the field is left out and
  the row says nothing about it.
- **Its own keys.** TCW-271 keeps its question counts in the same storage, by session ID, and
  deletes none. The entries here have keys that begin with `session:`, and this part reads,
  counts and deletes only those.
- **Writing.** At session start, at the first message after `/clear` or `/resume`, when the item, its
  stage or the state changes, and every minute.
- **Removing.** When the session ends, and at `/clear`, which gives the session a new ID. After
  removing an entry, the mod writes no more under that ID until it is the session's own again: a
  `/resume` of the first conversation after `/clear` brings the same ID back (tested). `/clear`, `/exit`, and a closed or
  terminated terminal all removed it (tested).
- **Not responding.** An entry older than 3 minutes. A killed session leaves its entry behind
  (tested). At its own renewal a session looks at the others, so this shows within 4 minutes.
- **After sleep.** When a session's own last renewal is more than 2 minutes ago, the computer
  slept, and the others' entries are old too. The session then judges nobody until its next
  renewal.
- **Deleting.** Each renewal deletes entries older than 24 hours. A session that was only
  asleep writes its entry again.
- **Same project** means the same project ID, so two checkouts count as one project. The ID
  comes from `tcw project config`, run once at session start. That took 0.15 seconds here and
  uses no network (measured in this repository).

**7. When something is wrong.** If the storage cannot be read or written, the view says so and
the next renewal tries again. A failure never stops a tool call or a prompt. When the item
cannot be read, TCW-270's rule 9 applies.

**8. Questions of a session that was killed.** TCW-271 keeps each conversation's open questions in a file,
and offers those of the last session that closed normally. It cannot tell a killed session from one still
open. The entries of rule 6 can: a session whose file is not marked as ended, and whose entry is missing or
not renewed for 3 minutes, counts as ended, and its questions are offered in the same way.

- This holds only for a session that shared an entry, so TCW-271's file gains a mark that says so. With
  `progress` off in either session, only sessions that closed normally are offered, as before.
- It is judged when a session starts and at its first renewal. After sleep, rule 6's wait applies here too.
- A session that was only suspended keeps its own list. Its questions may then be in two sessions.

### Alternatives considered

- **A row above the prompt.** Claude Code gives a plugin one such strip, and TCW-271 fills it
  with questions only.
- **Claude Code's status text for plugins.** It takes a row of its own, and begins with a
  warning sign, `⚠ tcw:`, also when all is well (tested).
- **Adding to the person's own status line.** That line is theirs.
- **Opening the pane by itself when work starts.** D6 forbids it.
- **Recognising a refusal by its exit code alone.** Rule 4 says why not.
- **Files in the project for the shared entries.** The mod writes nothing in a project, and two checkouts would not see each other.

## Abstraction litmus test

No new operation. The item in hand and the entries are session data in one harness. The mod
reads items only through `tcw`.

## Use cases

- **UC-1:** no configuration. `tcw project config` runs once more at session start.
- **UC-3, UC-4:** the session belongs to the project its folder is in. Work on another
  project's item is followed when the full identifier is used. The view reads it when opened,
  and until then the label shows its identifier without a stage.
- **UC-5:** items come from `tcw work list`, which keeps only this project's.
- **UC-6:** `tcw`'s own message is shown for a project that is not on this machine.
- **UC-2, UC-7:** nothing changes.
- **UC-8:** two unrelated projects with the same ID would be shown as one. Each row's folder
  tells them apart.
- **S-1, S-7:** nothing is decided, moved or written in an item.
- **S-2:** Codex and Pi have no such view, and no instruction relies on it.
- **S-3:** both backends. Only the label differs (rule 3).
- **S-4:** checkouts of one project are listed together, each with its folder.
- **S-5:** the setting is the person's own Claude Code setting.
- **S-6:** a session without a screen has no entry, so it is not listed. An unattended session
  at a screen is.
- **S-8:** rule 7. With Jira unreachable, other sessions and subagents are still shown.
- **S-9:** no `tcw` output or file format changes. An entry of a shape the mod does not know,
  left by another version of the plugin, is ignored.
- **S-10, S-11:** nothing is written in a project, and git is not used.
- **S-12:** the mod adds no shell command. PowerShell calls are read like Bash calls.
- **S-13:** a project with no work items has no label. Its sessions are listed without an item.

This change adds a situation to that document, S-14: **one person following several sessions at
once**. It requires that a session's status can be seen from another, that a dead session is
recognisable, and that no content of an item or a question is in the shared entry.

## Acceptance criteria

"Newest" is the newest Claude Code when the round is written, and is meant where no version is
named. Times are checked with a simulated clock, except in criterion 7.

1. With `progress` off, with `interface` off, under `claude -p` and outside a TCW project, there
   is no label and no `/tcw-progress`, and the shared storage gains no `session:` entry. With `progress`
   off, `/tcw-work-item` still works.
2. Each of these, in the main conversation, puts the item in the label within 10 seconds:
   `tcw work advance`, `tcw -C <folder> work stage prompt`, each of the two skills loaded by
   Claude, `/tcw:stage-prompt` typed by the person, and a child item named by its id-path. Each of these leaves the label as it
   was: the same command run by a subagent; `tcw work advance <item> --dry-run`;
   `git commit -m "then run tcw work advance <item>"`; and an item that does not exist.
3. After resuming, the label is back. After `/clear` it is gone. In 2.1.299 it is gone after
   resuming and returns with the next stage command.
4. A refused move, a refused move piped into `tail -1`, and a move the person turned down at
   the permission question each add `, not moved` to the label, and the view shows what was
   printed. The next successful move removes both. These successful moves never add it: one with
   `tcw -C` in another checkout of a project on files, one after `/clear`, and one after which the
   list still gives the old stage. An item with an open blocker shows `, blocked`, and one whose
   blockers are all completed does not. The mod's source holds no `--dry-run`
   given to `tcw`.
5. At 80x24 and at 160x50, using only the keyboard, a person opens `/tcw-progress` for an item
   with a blocker, a spec and an accepted review; sees the title, stage, blocker with its
   stage, both documents and the verdict; opens the spec; and returns to the view with `b`.
6. With two subagents running, one of which ran `tcw work stage prompt spec <item>`, the view
   lists both, and that item and stage beside the right one. With one `stage-subagent` call
   running, its item and stage are shown. A subagent that finished is gone within 10 seconds, and one
   stopped by force within 70.
7. Two sessions of one project in two checkouts, and one of another project: each of the first
   two lists the other with item, stage, state, open questions and folder, and `a` adds the third.
   Within 4 real minutes of killing one with signal 9, the other shows it as not responding.
8. An entry is not marked at 2 minutes 59 seconds and is marked at 3 minutes 1 second, by the
   first renewal after that. It is present at 23 hours 59 minutes and deleted by the first
   renewal after 24 hours. After a gap of 8 hours in a session's own renewals, its first
   renewal marks nobody.
9. After `/clear`, `/exit`, and a closed terminal, the storage holds no `session:` entry for the old
   session ID, also when a renewal was under way at that moment. After `/clear` and then `/resume`
   of the first conversation, that session is listed again from its next message on. An entry under
   any other key is unchanged by all of this, and by criterion 8.
10. An entry has exactly the fields rule 6 names. With an item whose title, request and spec
    hold marker words, and an open question holding another, the `session:` entries hold none of the
    markers that is not in the item's identifier.
11. In a session left idle for 10 minutes in a Jira project, with the view open, the mod starts
    no `tcw` process.
12. With the storage made unwritable, the view says so, and a prompt and a tool call work.
13. All of criteria 2, 4, 5 and 7 hold in 2.1.299, with the pane's limits TCW-270 names.
14. TCW-270's criterion 15 holds unchanged, and `claude plugin validate` reports no error.
15. In the newest version, a session that answers, one that shows a permission question and one with nothing
    to do are shown in another session as working, waiting and idle, each within 70 seconds, and the waiting
    one is first. In 2.1.299 the same rows appear without a state.
16. A session with two open questions is killed with signal 9. A new session in the same folder offers them,
    at the latest 4 minutes after the kill, and `/tcw-questions back` brings them back. While the first session
    is alive, or when it ran with `progress` off, a new session offers nothing.

### Coverage

"M" is a test of the mod's own, "P" a pytest test, "H" a check by hand recorded in the implement
round. "-": the criterion does not reach the rule. Nothing is built, so no line is cited.

| #   | 1    | 2    | 3    | 4    | 5    | 6    | 7   |
| --- | ---- | ---- | ---- | ---- | ---- | ---- | --- |
| 1   | M, H | -    | M    | -    | M    | M    | -   |
| 2   | -    | M, H | M, H | -    | -    | -    | -   |
| 3   | -    | M, H | H    | -    | -    | -    | -   |
| 4   | -    | -    | M, H | M, H | M    | -    | -   |
| 5   | -    | -    | -    | -    | M, H | -    | -   |
| 6   | -    | M    | -    | -    | M, H | -    | -   |
| 7   | -    | -    | -    | -    | H    | M, H | -   |
| 8   | -    | -    | -    | -    | M    | M    | -   |
| 9   | -    | -    | -    | -    | -    | M, H | -   |
| 10  | -    | -    | -    | -    | -    | M    | -   |
| 11  | -    | -    | -    | -    | M, H | M    | -   |
| 12  | -    | -    | -    | -    | M    | M    | M   |
| 13  | H    | H    | H    | H    | H    | H    | -   |
| 14  | P    | -    | -    | -    | -    | -    | -   |

Criterion 15 holds rules 5 and 6 (M, H), and criterion 16 holds rule 8 (M, H).

TCW-267's criteria 5, 6 and 9 are held by 11, 7 and 1.

## Risks

- **An agent may work without any of the commands in rule 2,** for example by reading the files.
  Then no item is shown, or the last one stays. That is D5's choice.
- **Rule 4 can miss a refusal** where only exit code 3 counts and a pipe has hidden it. It then
  says nothing, which is better than calling a move that worked refused.
- **One item in hand is not enough for a session that manages several.** It shows the last one it
  moved, and nothing once that one is completed. In one shell command that moves two items, a
  refusal of the first is not shown.
- **One conversation open in two terminals** has one ID, and so one entry (tested). Closing one
  terminal removes it until the other renews, within a minute.
- **The footer is shared.** Claude Code or another mod may put labels there too, and a long line
  then wraps to a second row.
- **A sleeping or suspended session looks dead** to the others until it renews.
- **The mod interface may change.** All calls to it stay in `hooks/mod/`.

## Notes

Tested on 2026-12-22 with a throwaway mod in Claude Code 2.1.356 and 2.1.299, in a simulated
terminal on macOS, with clean settings, a stand-in for the model, and the real `tcw` 4.4.2 on a
small file-backed project. The results were the same in both versions unless said here.

- `tool.call` gave the shell command, the skill's name and arguments, and the ID of the subagent
  that made the call. A refused move's result began with "Exit code 3" and held the reason.
  Piped into `tail -1`, it held the reason and no sign of failure. A call the person turned
  down returned Claude Code's own sentence saying so.
- A skill typed by the person arrived at `command.run` with its arguments.
- The list of agents held a background subagent and one started by the `stage-subagent` skill,
  with description and state, and kept the first as `completed`. The skill's subagent raised no
  `agent.spawn`, and its ID came with the skill's result, after it had ended.
- Three sessions in two folders read each other's entries. A renewal with a read of all entries
  took 5 to 100 milliseconds. A timer went on after `/clear`, under the new ID.
- A value written once without the option that keeps it with the conversation is not kept, so
  the item in hand needs a value of its own.
- The footer label was drawn at 60, 80 and 120 columns, and at 100 in seven versions from 2.1.306 to
  2.1.337, while typing and while a command
  ran. At 40x12 it took a row of its own in 2.1.356.
- An installed plugin shared its storage between two sessions in 2.1.356, also across an update of
  the plugin.
- The newest version tells a mod whether its session is working, waiting for the person, or
  idle, without a new event. 2.1.299 does not.

Not tried: the view of rule 5 itself, more than three sessions, a computer that sleeps, two
`stage-subagent` calls at once, teammates (agents that stay and exchange messages), Windows, the desktop app and VS Code. The label is
documented for the terminal and the desktop app only, so in VS Code `/tcw-progress` is the one
way to see the item.

Only the READMEs of the two example mods in the request were read. Both keep one line of status
in view and refresh it after commands, not on a timer. opsx-board also follows the change named
by the session's last command, as rule 2 does, but opens its pane by itself, which D6 forbids.
It writes what a session is doing to a file in the person's Claude Code folder, for the other
sessions of the same change, which is the way rule 6 takes too.
