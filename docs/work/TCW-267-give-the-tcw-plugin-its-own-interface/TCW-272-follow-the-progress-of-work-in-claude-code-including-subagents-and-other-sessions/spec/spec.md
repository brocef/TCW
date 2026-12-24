# Spec — Follow the progress of work in Claude Code, including subagents and other sessions

_Approved on 2026-12-22, when the requester agreed to keep only the item, its stage and "blocked" always
in view, and asked that the state of other sessions be shown too._

**Changed 2026-12-23.** The requester decided that which sessions are open, and the state of each, comes
from Claude Code's own list of sessions. The first version had each session renew a sign of life every
minute. They approved this version the same day, and that a row "ended without closing" goes 24 hours after a view first
shows it. What follows from it:

- Rule 6 is new. No timer runs unless the view is open, and there is no rule for a sleeping computer.
- "Not responding", shown after 3 minutes, is now "ended without closing", shown at the next reading of
  the list. State is shown in every version, in Claude Code's words: `busy`, not "working".
- Offering the questions of a killed session (the former rule 8 and criterion 16) moved to TCW-271.

Terms: a **mod** is plugin code that runs inside Claude Code and can draw in its interface.
A **pane** is the area a mod opens for its own content. The **footer** is Claude Code's line
of hints under the prompt box. The **item in hand** is the work item a session is working on.
D1 to D8 are the shared decisions in TCW-267's spec. "Tested" means a run described under
[Notes](#notes). "Documented" means read in Claude Code's published types or documentation and not tried.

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
- Claude Code can list the person's open sessions, but not the work item each is on. To learn where
  they stand, a person looks at each terminal.

## Goals

1. The item in hand, its stage and whether it is blocked are always on screen, in the terminal
   and the desktop app. VS Code has no place for them, so there goal 2 is the one way.
2. One command shows that item's documents, reviews and blockers, why its last move did not
   happen, the subagents at work, and the other sessions.
3. A session that ended without closing is recognisable.
4. A person sees which of their other sessions wait for them.

**Narrower than the request,** as the requester agreed: it says that documents, reviews and
blockers "are in view". Here they are one command away, because the footer has room for a few
words only. The view stays open for as long as the person leaves it.

## Non-goals

- Controlling another session or a subagent, and sessions on other machines.
- Finding the item from the text of the conversation. D5 says the mod does not guess.
- Bringing back the questions a killed session left open: TCW-271.

**Left for later,** so that the first version stays small:

- a message on screen when another session starts to wait, or ends without closing;
- finished subagents, and a history of stages;
- reading the documents again whenever a file is saved;
- following an item of another project that was named only by its key.

## Design

**1. Where it runs.** It is part of TCW-270's mod and starts under the same conditions: a TCW
project, a session with a screen, and the `interface` setting on. A new setting, `progress`,
on by default, turns off this part alone: no label, no command, and nothing shared
with other sessions. The mod names only events that Claude Code 2.1.299 knows. Those needed
here are `tool.call`, `command.run`, `prompt.submit`, `agent.spawn`, `session.end`, `ui.close` and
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
command above. The same holds up to 2.1.332, and from 2.1.333 on it returns (tested, added 2026-12-23).

**3. The label.** The right end of the footer shows the item's key and stage, such as
`TCW-272 spec`. On the filesystem, where items have no key, it shows the folder's name without
its date, cut to 24 characters. When a blocker is neither completed nor discarded, by the same
list of items, it adds `, blocked`. After a move that did not happen (rule 4) it adds
`, not moved`. There is no label without an item in hand, or once that item is completed or
discarded. A blocker that the list does not hold, such as one of another project, does not add `, blocked`, and the view
shows it without a stage. An item of another project is shown by its folder's name, cut in the same way, until the view
has read it (both added 2026-12-23).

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
- When the shell command holds only one move, and prints a new stage on a line of its own, that move happened, whatever
  the exit code: a later command in the same line can end with 3 too. With two moves the exit code counts, because
  the first can print its stage and the second be refused (added 2026-12-23).
- A printed stage counts only when the output has one such line for each move, and when the move leads there: the stage
  that `--to` names, or else a later one, or `implement` after a rejection. When all moves in the command are of one
  item, as in a second try, fewer lines are enough. Otherwise it may be another item's stage, or a folder that `ls` named
  (added 2026-12-23).
- A printed stage counts for more than the list for one minute. After that the list is no longer taken for late. A move
  in another folder has no such limit, since this folder's list may never show it. A folder counts as another one also
  when an earlier command went there with `cd`, since the shell stays in it (added 2026-12-23).
- Where neither the printed text, nor exit code 3, nor a changed list settles it, the mod reads the item itself once, with
  `tcw work show`. The move did not happen if the item is at the stage it had before; otherwise the label shows the stage
  that was read. This is in place of the unchanged list as proof, which can be late, as after `--to spec`, a second try
  with `--force`, or `> /dev/null`. If the item cannot be read, nothing is said (added 2026-12-23).
- A command started in the background is not judged, since its result comes later.
- The text goes when a later move succeeds or another item is in hand. The mod never asks
  whether a move would succeed (D7).
- It also goes, with `, not moved`, once the item is at another stage in any other way, such as a subagent's
  move (added 2026-12-23).

**5. The view.** `/tcw-progress` opens TCW-270's pane, with that pane's size rules, keys and
limits in older versions, and works while Claude is answering. It has three parts:

- **This session's item:** title, key and stage; the text of rule 4; blockers, each with its
  stage; and documents, each review with its verdict. A document or blocker opens as in
  TCW-270, and `b` returns. With no item in hand, one sentence says what sets it.
- **Subagents** that have not ended: the name or description, whether it is running, waiting or
  idle, how long ago it started, and the item and stage it last loaded itself, by the commands
  in rule 2. A subagent started by the `stage-subagent` skill receives its stage without a
  command. Its item and stage come from the skill's call, if only one such call is running.
- **Other sessions** of this project, as rule 6 says. Choosing a row opens its item. `a` switches
  between this project and all projects.

While the view is on screen, its last two parts are read again every 10 seconds, and on `r`. That stops
when the pane closes or shows something else (stopping at the close was tested).

The item is read when the view opens, after a `tcw` command in this session that changes an
item while the view is open, and on `r`. The view shows when that was. Each such read also corrects
the label and the shared entry. Until then, a move made in Jira or by another session leaves both at
the old stage, since nothing tells the mod of it. Nothing asks `tcw` on a
timer.

`/clear` and `/resume` empty a pane that stays open beside the chat. It then says which commands fill it again
and which keys close it (added 2026-12-23).

The view opens with the keyboard on "read again", whatever the pane showed before, so that a quick Enter opens
nothing (added 2026-12-24).

**6. Other sessions.** Two sources, each for what only it knows.

_Claude Code's list_ says which sessions are open and in what state. The mod runs
`claude agents --json`, which Claude Code documents as the supported way to read this from outside, and uses
three things of each session: its ID, its `status` with `waitingFor`, and, for a background session, `state`.
Fields and words were the same in 2.1.299, 2.1.325 and 2.1.357 (tested). The call may take 5 seconds, and
two never run at once. TCW-271 brings the function that makes it. Where that gives only the IDs, this item adds the
states and the reason for a failure. It is made only at the moments rule 5 names.

_An entry_ says what a session works on. Each session keeps one in the mod's own storage, a file in the
person's Claude Code folder that all sessions of that folder share (tested), under the key
`session:<session ID>`. It holds the project ID, the folder, the item's full identifier, its stage, whether it is
blocked, the number of open questions, and the time of writing. A view adds the time at which it first found the
session gone. It holds no title, question, request or
document, though an identifier does contain words of the title. The number comes from TCW-271's list, counts
the open ones and not the assumed ones, and is left out when that part is off. An entry holds no item where the label
shows none (rule 3).

- **Writing.** At session start, before each message of the person, and when the item, its stage, "blocked" or
  the number changes. The message covers `/clear` and `/resume`, which give a running session another ID
  without a new start, and a second terminal that removed the entry (all tested). Nothing waits for the write.
- **Removing.** When the session ends, and at `/clear` and `/resume`, for the ID it leaves. After that the mod
  writes no more under that ID until it is the session's own again. Turning `progress` or `interface` off in a running
  session removes its entry too. `/clear`, `/resume`, `/exit`, and a closed or
  terminated terminal all removed it (tested).

_The rows._ One for each entry but this session's own, matched by session ID. The entries are read first, and the
list after them, so a session that starts in between is not taken for one that ended. Before a row says "ended
without closing", and before an entry is changed or deleted, that entry is read again. If it is gone or newer, it is
left alone until the next reading: its session closed, or was resumed, in between. The first line that fits counts:

| The session in Claude Code's list                                                                         | The row says                                                                              |
| --------------------------------------------------------------------------------------------------------- | ----------------------------------------------------------------------------------------- |
| `status` is `waiting`, or `state` is `blocked`                                                            | "waiting", and the reason if there is one, in Claude Code's words, as `permission prompt` |
| `status` is `idle`                                                                                        | "idle"                                                                                    |
| `status` is `busy`                                                                                        | "busy"                                                                                    |
| anything else that is listed: a background session whose process stopped, or a word the mod does not know | no state                                                                                  |
| not listed                                                                                                | "ended without closing"                                                                   |

- Each row also has the item, stage, "blocked", number of open questions, folder, and the time its entry was written, as
  "as of 14:05": after a move made elsewhere the stage can be out of date. One with no item says so. When the entry
  was not written today, the day stands before the time, as in "as of Dec 20, 14:05" (added 2026-12-23).
- **Order:** waiting, idle with open questions, other idle ones, busy, no state, ended without closing. Within
  each, the entry written last comes first.
- One conversation open in two terminals is listed twice under one ID (tested). It gets one row, with the first
  of waiting, busy and idle that either has.
- A listed session without an entry has no row: `claude -p`, one outside a TCW project, or one with `progress` off.
- "Waiting" includes a dialog the person left open, such as `/config`: the reason is then `dialog open`. "Busy"
  includes a finished turn that left a command running in the background (both tested).

_Who removes what is left._ A killed session leaves its entry. The first reading that finds the session gone notes
the time in the entry, and a reading 24 hours after that deletes it. So a session that was idle for days before it
was killed is shown too. The note goes when the session writes its entry again, or is in the list again. If nobody
opens the view, the entry stays, and does no harm: it is a few hundred bytes. An entry of a shape the mod does not
know is neither shown nor deleted.

_When the list cannot be used:_ the command is missing, takes over 5 seconds, ends with an error, prints something
else, holds a session without an ID, or lacks this session itself. The view then says so with the reason, in a plain sentence, and lists the entries without a
state. None is called ended, and none is deleted. An administrator can turn the command off, with Claude Code's
`disableAgentView` setting. It then ends with an error that names the setting (tested).

_Same project_ means the same project ID, so two checkouts count as one project. The ID comes from
`tcw project config`, run once at session start. When that fails, the session writes no entry, the view says why, and
the next message or `r` tries again. That took 0.15 seconds here and uses no network (measured in this
repository).

_Cost._ One call took 0.04 to 0.2 seconds, 0.07 to 0.14 seconds of processor time, and 100 to 140 MB of memory
while it ran. A view left open for an hour makes 360 calls, which is under a minute of processor time. A closed
view makes none.

**7. When something is wrong.** If the storage cannot be read or written, the view says so, and
the next write or reading tries again. A failure never stops a tool call or a prompt. When the item
cannot be read, TCW-270's rule 9 applies.

### Alternatives considered

- **A row above the prompt.** Claude Code gives a plugin one such strip, and TCW-271 fills it
  with questions only.
- **Claude Code's status text for plugins.** It takes a row of its own, and begins with a
  warning sign, `⚠ tcw:`, also when all is well (tested).
- **Adding to the person's own status line.** That line is theirs.
- **Opening the pane by itself when work starts.** D6 forbids it.
- **Recognising a refusal by its exit code alone.** Rule 4 says why not.
- **A sign of life that each session renews every minute,** as this spec first said. It needs a timer in every
  session, a rule for a computer that slept, and minutes before a killed session is noticed. It also could not
  tell the state in versions before 2.1.333.
- **Claude Code's list without entries.** It has no item, stage or project ID. It has each session's folder, but
  two checkouts of a project have different ones.
- **Showing no session that has ended.** Simpler still, but the requester asked that one that stopped without
  closing be recognisable, and after a crash of the computer these rows say what was being worked on.
- **Files in the project for the shared entries.** The mod writes nothing in a project, and two checkouts would not see each other.

## Abstraction litmus test

No new operation. The item in hand and the entries are session data in one harness. The mod
reads items only through `tcw`.

## Use cases

- **UC-1:** no configuration. `tcw project config` runs once more at session start.
- **UC-3, UC-4:** the session belongs to the project its folder is in. Work on another
  project's item is followed when the full identifier is used. The view reads it when opened,
  and until then the label shows its folder's name without a stage.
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
- **S-6:** a session without a screen has no entry, so it has no row. An unattended session
  at a screen has one, and so has a background session, which Claude Code gives a screen of its own (tested).
- **S-8:** rule 7. With Jira unreachable, other sessions and subagents are still shown. Rule 6 says what is
  shown without Claude Code's list.
- **S-9:** no `tcw` output or file format changes. An entry of a shape the mod does not know,
  left by another version of the plugin, is ignored. The list may come from another version of
  Claude Code than the session's own. 2.1.296, 2.1.299 and 2.1.325 all listed sessions of 2.1.357 (tested).
- **S-10, S-11:** nothing is written in a project, and git is not used.
- **S-12:** the mod adds no shell command. PowerShell calls are read like Bash calls.
- **S-13:** a project with no work items has no label. Its sessions are listed without an item.

This change adds a situation to that document, S-14: **one person following several sessions at
once**. It requires that a session's status can be seen from another, that a session that ended without closing is
recognisable, and that no content of an item or a question is in the shared entry.

## Acceptance criteria

"Newest" is the newest Claude Code when the round is written, and is meant where no version is
named. Times are checked with a simulated clock, except in criterion 7.

1. With `progress` off, with `interface` off, under `claude -p` and outside a TCW project, there
   is no label and no `/tcw-progress`, the shared storage gains no `session:` entry, and the mod starts no
   `claude` process for this part. With `progress` off, `/tcw-work-item` still works.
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
   running, its item and stage are shown. A subagent that finished, or was stopped by force, is gone within
   20 seconds.
7. Two sessions of one project in two checkouts, and one of another project: each of the first
   two lists the other with item, stage, state, open questions and folder, and `a` adds the third.
   Within 20 real seconds of killing one with signal 9, an open view in the other says "ended without closing",
   and lists it last.
8. A session whose entry is 3 days old is killed: the next reading shows it as ended. It is still shown 23 hours 59
   minutes after that reading, and deleted by the first reading after 24 hours. Resumed in between, and killed again,
   it is shown for 24 hours anew. An entry of a session in the list is shown and kept at any age.
9. After `/clear`, `/exit`, and a closed terminal, the storage holds no `session:` entry for the old
   session ID, also when a write was under way at that moment. After `/clear` and then `/resume`
   of the first conversation, that session has a row again from its next message on. With one conversation
   in two terminals there is one row. After closing one of them, the row is there from the next message in the
   other. An entry under any other key is unchanged by all of this, and by criterion 8.
10. An entry has exactly the fields rule 6 names. With an item whose title, request and spec
    hold marker words, and an open question holding another, the `session:` entries hold none of the
    markers that is not in the item's identifier.
11. In a session left idle for 10 minutes in a Jira project, with the view open, the mod starts
    no `tcw` process, runs `claude agents --json` at most 61 times, and never two at once. With the view closed,
    or the pane showing something else, it runs neither.
12. With the storage made unwritable, the view says so, and a prompt and a tool call work.
13. All of criteria 2, 4, 5 and 7 hold in 2.1.299, with the pane's limits TCW-270 names.
14. TCW-270's criterion 15 holds unchanged, and `claude plugin validate` reports no error.
15. In 2.1.299 and the newest: seven sessions, of which one shows a permission question, one is idle with two
    open questions, one is idle without, one answers, one is a background session that asks for a permission, one
    has `/config` open, and one was killed. They are shown in the order of rule 6 with the words of its table, and a
    change of state shows within 20 seconds.
16. Withdrawn 2026-12-23: it tested the questions of a killed session, now TCW-271's.
17. With `claude` missing from the path, taking 20 seconds, ending with an error, printing text that is not a list,
    printing a list without this session or with a session that has no ID, and with `disableAgentView` on: the view opens, gives the reason, and lists
    the entries without a state. None is called ended, none is deleted, also not one found gone more than 24 hours ago, and a prompt
    and a tool call work.
18. Between the reading of the entries and that of the list, one session starts, one closes with `/exit`, and one that
    was gone is resumed. None of them is called ended by that reading, and no entry is changed or deleted.
19. A background session whose process was stopped, and a state word the mod does not know, each give a row without a
    state. An entry of an unknown shape gives no row and stays. With TCW-271's part off, a row has no number of
    questions.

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

Criteria 15 and 17 hold rules 5 and 6 (M, H), and 17 also rule 7 (M). Criteria 18 and 19 hold rule 6 (M).

TCW-267's criteria 5, 6 and 9 are held by 11, 7 and 1.

## Risks

- **An agent may work without any of the commands in rule 2,** for example by reading the files.
  Then no item is shown, or the last one stays. That is D5's choice.
- **Rule 4 can miss a refusal** where only exit code 3 counts and a pipe has hidden it. It then
  says nothing, which is better than calling a move that worked refused.
- **One item in hand is not enough for a session that manages several.** It shows the last one it
  moved, and nothing once that one is completed. In one shell command that moves two items, a
  refusal of the first is not shown.
- **One conversation open in two terminals** shares one entry. After closing one, the other has no row until its
  next message.
- **After `/clear` or `/resume`** a session has no row until its next message, also when it has open questions.
- **Whether the list holds sessions of the desktop app and VS Code** was not tried. If it does not, a view in a
  terminal calls them ended. The implement round tries both where they can be had. If they are missing, the row says
  "not in Claude Code's list" instead, and the round says so.
- **`claude` may not be on the path,** for example with the desktop app or the VS Code extension alone. Rule 6 says
  what the view shows then. A mod finds no variable that names the running program (tested in a terminal).
- **A Claude Code folder shared with a container or another computer.** The list can lack sessions that run there
  (documented), so the view calls them ended. After 24 hours their entry goes, and returns with their next message.
- **A suspended session** keeps its last state in the list (tested), so one that hangs cannot be told from one at work.
- **The footer is shared.** Claude Code or another mod may put labels there too, and a long line
  then wraps to a second row.
- **The mod interface may change.** All calls to it stay in `hooks/mod/`. The same holds for the
  list: only its documented fields are used, and a word the mod does not know is shown as no state.

## Notes

**Tested on 2026-12-22** with a throwaway mod in Claude Code 2.1.356 and 2.1.299, in a simulated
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
- Three sessions in two folders read each other's entries. A write with a read of all entries
  took 5 to 100 milliseconds.
- A value written once without the option that keeps it with the conversation is not kept, so
  the item in hand needs a value of its own.
- The footer label was drawn at 60, 80 and 120 columns, and at 100 in seven versions from 2.1.306 to
  2.1.337, while typing and while a command
  ran. At 40x12 it took a row of its own in 2.1.356.
- An installed plugin shared its storage between two sessions in 2.1.356, also across an update of
  the plugin.

**Tested on 2026-12-23** in the same way, in 2.1.357 and 2.1.299, with a throwaway mod that writes the entries, reads
the list and draws the rows of rule 6:

- Seven sessions were shown in the order above. An open view called a killed one ended after 7.5 to 9 seconds. After
  Escape no more calls were made. In 2.1.299 the pane had room for three sessions, with the others below them.
- The words, in 2.1.325 too: `busy` while answering and while a command ran, `waiting` with `permission prompt`,
  `input needed` (Claude's question dialog) or `dialog open`, and `idle`, also with a mod's own pane in focus.
- Killed with signal 9: gone at the next call. Its file under the process number of another program, as can happen
  after a restart: not listed. Suspended: still listed. Resumed with `--resume`: listed under the same ID. With
  `--fork-session` and after `/clear`: a new ID. After `/resume` inside a session: the ID of the resumed one.
- Two worktrees were listed with their own folders. Sessions of another `CLAUDE_CONFIG_DIR` were not listed.
- `claude -p` was listed while it ran. Background sessions had a `state` too: `working` after a finished turn, and
  `blocked` at a permission question and at a question dialog. One whose process was killed stayed listed, without
  `pid` and `status`.
- `claude` missing: refused within 3 milliseconds. One that sleeps: ended after the 5 seconds given.

Not tried: the first two parts of the view of rule 5, a computer that sleeps, a real restart, a folder shared with a container, two
`stage-subagent` calls at once, teammates (agents that stay and exchange messages), Windows, the desktop app and VS Code. The label is
documented for the terminal and the desktop app only, so in VS Code `/tcw-progress` is the one
way to see the item.

Only the READMEs of the two example mods in the request were read. opsx-board also follows the change named
by the session's last command, as rule 2 does, but opens its pane by itself, which D6 forbids.
Its sessions share what they do through a file in the person's Claude Code folder, like the entries of rule 6.
