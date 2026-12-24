# Spec — Read a work item and its documents in a pane inside Claude Code

Terms: a **mod** is plugin code that runs inside Claude Code and can draw in its
interface. A **pane** is the area a mod opens for its own content: beside the chat
in fullscreen display mode when the terminal is wide enough, above the prompt
otherwise. D1 to D8 are the shared decisions in TCW-267's spec.

## Capability changes

- **New:** `plugin/read-an-item-inside-claude-code`, `plugin/turn-the-interface-off`.
- **Changed:** `work/read-a-work-item`: new fields in `tcw work show --json`, and
  `tcw work path`, which gains `--list` and no longer needs Jira.
- **New taxonomy:** the Feature `claude-code-interface`, which the later children of
  TCW-267 extend.

## Problem

- Reading an item's spec during a conversation means leaving Claude Code. The
  plugin's two hooks run scripts and draw nothing (`hooks/hooks.json`).
- `tcw work show --json` prints the item, its request and its comments
  (`tcw/work/cli.py:451-453`), and nothing about which documents exist. The local
  web app does list them, with their verdicts, and without needing Jira (`listing` in
  `tcw/serve/files.py`), but no command prints that list.
- With Jira unreachable, `tcw work path <item> <stage>` fails with exit code 5, though
  it only names a file. `docs/development/use-cases.md` (S-8) says it works.
- In Jira mode people and agents name an item by its ticket key, but the record does
  not hold the key. TCW reads it from the folder's name (`folder_key`,
  `tcw/work/jira/backend.py:126`). Another program would have to repeat that rule.

## Goals

1. Open any item, and read its request, comments and documents, without leaving
   Claude Code.
2. Open an item mentioned in the chat without typing its ID.
3. See what an ID stands for where it is mentioned.
4. Change nothing for people who use Codex, Pi, or an older Claude Code.

## Non-goals

- Editing or moving an item, or preparing text for the prompt box.
- Lists for browsing, suggestions while typing, open questions and progress: the
  other children of TCW-267.
- Changing the text that `tcw work show` prints without `--json`.

## Design

**1. Packaging.** `hooks/claude-code.json` names the mod and holds an empty `hooks`
entry. `.claude-plugin/plugin.json` points to it. `hooks/hooks.json` is not changed.
The mod's code is under `hooks/mod/`. The table under [Notes](#notes) says why.

**2. When it runs.** A setting named `interface` in the plugin's manifest is on by
default. The mod does nothing unless it is on and the session's folder, or one above
it, holds `.tcw/tcw-config.yaml`. That check is the one time it looks for a TCW file
itself, so that a session outside a TCW project never starts `tcw`. It registers its
command when the first screen attaches to the session, which covers the terminal, the
desktop app and VS Code, and never happens under `claude -p`. A project created during
a session is noticed in the next session.

**3. The command.** `/tcw-work-item <item>` opens an item, in any form
`tcw work show` accepts. It works while Claude is answering. With no item it opens the
picker.

**4. The picker.** It lists the project's items mentioned in the conversation, finished
ones included, the most recent first and at most 20, each with its key, title and
stage. Up and Down choose, and Enter opens. With none mentioned, it says how to open an
item by name. Mentions are taken from what the person typed and from Claude's replies,
and not from tool output or skill text. They are kept with the conversation, so they
survive resuming and compaction.

**5. The pane.** Opening an item shows its title, key and stage; its priority, tags,
parent, children and blockers; the list of its documents, each with a review's verdict
where it has one; then the request and the comments. Choosing a document shows it
formatted. Parents, children and blockers open the same way.

- **Size.** The pane sits beside the chat where Claude Code has room for that. Otherwise
  it takes the whole window, because the space above the prompt was 6 rows in an 80x24
  terminal.
- **Keys**, shown in the pane: `b` goes back, `r` reads the item again, Up, Down, Page Up
  and Page Down scroll. Escape gives the keyboard back to the prompt, and closes the
  whole-window view. The line of keys always ends with what Escape does. Where it is too
  long it says less of scrolling. Beside the chat it may take a second row, and in the few
  rows above the prompt it then says nothing of scrolling (added 2026-12-24).
- **Where the keyboard starts** (added 2026-12-24). In the picker it is on the list, also when
  that comes later than the pane, unless the person has moved it by then. In an item it is on
  "read again", where Enter opens nothing. Beside the chat the pane may have shown another
  view before. Claude Code keeps the keyboard's place by its number, so without this it
  would be on whatever now has that number, and a quick Enter could open a document.
- **When the pane does not get the keyboard.** Claude Code refuses it while the prompt
  holds text or a dialog is open. The pane still opens, and says to press Ctrl+X, then
  Tab. Text in the prompt is never changed. _Corrected 2026-12-24:_ it first said to empty the
  prompt before. That is not needed (see [Notes](#notes)), and a person with answers there that
  were not sent would have deleted them.
- **Long documents.** Claude Code draws at most 100,000 characters at once. A longer
  document is shown in parts, cut at a blank line outside any code block, with `n` and
  `p` for the next and previous part and a line saying which part this is.

**6. IDs in replies.** In each block of a reply, the first mention of a known item is
followed by its title in italics, in brackets.

- A **mention** is a ticket key, an item's folder name or its full identifier, standing
  as a word of its own. The longest match wins, so a nested item is not taken for its
  parent, and `TCW-27` is not found in `TCW-270`. Mentions inside code, an existing link,
  a web address or a file path are left alone. The picker does count those in code.
  One exception: an ID in a code block without a fence, indented under a list item, gets a
  title, since only the exact indentation rules of Markdown tell it from the item's text.
- **Known** means in the list from rule 8, so `UTF-8` is never marked.
- A mention is also a link that opens the pane, in fullscreen display mode and in a
  terminal that Claude Code's drawing shows links in. Elsewhere a link would print its
  whole address, so the title appears without one. The mod decides from the terminal's
  name, against a list of terminals known to show links. The link's address is the
  ticket in Jira mode, and the item's folder on the filesystem.
- The message Claude wrote is not changed, and neither is the mark that opens a reply.
- A second setting, `titles_in_replies`, turns rule 6 off by itself.

**7. What `tcw` adds.** The list of an item's files, as `listing` in
`tcw/serve/files.py` works it out today, moves to where the CLI and the web app both use
it. It covers enabled stages whose record the backend does not keep, and leaves out a
file reached through a link that leads outside the item's folder.

- `tcw work show --json` gains `documents`, beside `request` and `comments`: one entry for
  each file that exists, in stage order, with `stage`, `kind` (`document`, `round`,
  `handoff` or `declaration`, the last for `capabilities.yaml`) and `path`. A round has its
  `number`. The newest round of a stage that gives verdicts has the stage's `verdict`, as
  `current_verdict` works it out.
- `tcw work path <item> --list --json` prints the same list alone.
- `tcw work path` answers from the work folder, without the backend.
- An item's record gains `key`: the ticket key in Jira mode, and `null` on the filesystem.
  Each backend fills it in when it reads an item. The text form of `tcw work show` leaves
  it out. The record is also given to `generate` scripts, to `tcw serve`, including its
  row for an item Jira could not give, and to the web app's `WorkItem` type, so all of
  them gain the field.

**8. When it asks.** The list of items, finished ones included, is read once in the
background when the session starts, and again after a `tcw` command in the session that
creates, edits, moves, renames or discards an item. It is also read again after `/clear` or
`/resume`, since the new conversation starts without it. An item is read when it is opened, or
when the person presses `r`. There is no timer. A change made elsewhere, such as in Jira
itself, shows after `r` or in the next session. A list or an item shows when it was read.

**9. When something is wrong.** The pane shows `tcw`'s own message. A missing `tcw`, or
one too old to print `documents`, gets a sentence saying to update it. With Jira
unreachable, the pane shows the message, the last copy of the item with its time if there
is one, and the documents, which still open. A failure never stops a prompt, a tool call
or a reply from being shown.

### Alternatives considered

- **The mod in `hooks/hooks.json`.** Codex then rejects the file, warns at every
  session start, and runs neither shell hook.
- **A separate plugin for the mod.** It would work, but people would have to find and
  install a second one.
- **Working out document paths in the mod.** It would repeat TCW's layout rules in
  another language.
- **Asking Claude to write titles.** TCW-269 describes that. It lengthens every message.

## Abstraction litmus test

- **`documents` and `tcw work path`:** no backend operation. These files belong to the
  repository in both modes. The interface's **is item folder** already answers from the
  work folder alone, and is what lets `tcw work path` do without the rest.
- **`key`:** no new operation. The interface already has **lookup**, which turns a name
  only the backend uses into an item. This is the same fact in the other direction, as a
  property an item may lack, like priority. A store with no such names gives `null`.

## Use cases

- **UC-1:** no configuration. One `tcw work list --all` runs in the background at session
  start. In this repository, with 217 items in Jira, it takes about 3 seconds.
- **UC-3, UC-4, UC-6:** the active project is the one the session's folder is in.
  Another project's item opens by its full identifier, with paths as `tcw` prints
  them. A project not on this machine gets `tcw`'s message.
- **UC-5:** the list holds only this project's tickets, so rule 6 marks no other's.
- **UC-2, UC-7, UC-8:** nothing changes.
- **S-1, S-7:** nothing is decided or written.
- **S-2:** the two fields are in the CLI. Nothing else is needed outside Claude Code.
- **S-3:** both backends give both fields.
- **S-4, S-11:** paths are those of the checkout the session is in. Git is not used.
- **S-5:** both settings are Claude Code's, kept with the person's own.
- **S-6:** with no screen, nothing is registered (rule 2).
- **S-8:** with Jira unreachable, documents still open (rule 9), and `tcw work path` starts
  to work as that document says it does.
- **S-9:** the plugin and the CLI are released together. Rule 9 covers a mismatch. The
  new fields are additions to the output.
- **S-10:** the mod reads one marker file, and writes nothing in a project.
- **S-12:** `tcw` is started without a shell, with a list of arguments.
- **S-13:** a project with no work items gets an empty picker and no error.

This change adds no setup to that document. Its S-9 sentence about hooks in Codex is out
of date, which TCW-275 covers.

## Acceptance criteria

1. With the plugin installed, both settings included, both shell hooks run in Claude Code
   2.1.117, 2.1.207, 2.1.286 and the newest version, and `claude plugin list` shows no
   error.
2. Codex starts a session with the plugin installed, and prints no warning about its hook
   file.
3. With `interface` off, under `claude -p`, and in a folder with no TCW project, the mod
   registers no command and starts no `tcw` process.
4. In an 80x24 terminal, for an item with a parent, a child, a blocker, a comment, a spec
   and an accepted review: `/tcw-work-item <key>` and Enter shows every part rule 5 names.
   Then, with the keyboard alone, a person opens the spec, presses `b`, opens the parent,
   and presses Escape, after which typing goes to the prompt. The same works at 160x50.
5. With text in the prompt box, clicking a mention opens the pane, the text is unchanged,
   and the pane says how to reach it.
6. After 25 items are mentioned, one of them finished and one only in code,
   `/tcw-work-item` lists the 20 most recent in order at 80x24, and Down 15 times then
   Enter opens the 16th. An ID that appears only in a tool's output is not listed.
7. In a reply of two blocks that names one item twice in each block, once in code, once
   inside a link and once in a table, and that contains `UTF-8` and a nested item's full
   identifier: each block shows one title for each item, the code and the link are as
   written, the table still draws, and the reply still opens with its mark. Text selected
   and copied from a line with no mention is as Claude wrote it.
8. In a terminal not on the list of those that show links, no web address appears that
   Claude did not write. With `titles_in_replies` off, the reply is drawn as without the
   mod.
9. In both backends, and with the work store in a second repository, `documents` holds
   exactly the files the web app lists as present for the same item. That covers a handoff
   that is not the newest, a disabled stage, a stage the backend keeps, a link leading
   outside the folder, and the verdict states none, accepted, rejected, stale and invalid.
10. `key` is the ticket key in Jira mode, for a nested item too, and `null` on the
    filesystem. The text `tcw work show` prints is the same as before.
11. With Jira unreachable, `tcw work path <item> spec` and `--list` exit 0, and a document
    opens in the pane.
12. In a session left idle for 10 minutes, the mod starts no `tcw` process, and pressing
    `r` afterwards does start one.
13. With `tcw` missing, and with `tcw` 4.4.2, `/tcw-work-item` shows a sentence saying to
    update `tcw`, and the session goes on.
14. A document of 171,000 characters can be read to its last line with the keyboard, and no
    part begins or ends inside a code block.
15. `claude plugin validate` lists no `$.prompt.submit`, `$.prompt.fill` or
    `$.session.send`, and `package.json` lists no `dependencies`.

### Coverage

"M" is a test of the mod's own, "P" a pytest test, "H" a check by hand recorded in the
implement round. A blank would be a gap. "-" means that the criterion does not reach the
rule: criteria 1, 2 and 15 look only at the packaging and the source, and criteria 9, 10
and the first half of 11 only at the CLI, where no mod runs. Nothing is built yet, so
there is no line to cite.

| #   | 1    | 2   | 3    | 4    | 5    | 6    | 7   | 8    | 9   |
| --- | ---- | --- | ---- | ---- | ---- | ---- | --- | ---- | --- |
| 1   | H    | -   | -    | -    | -    | -    | -   | -    | -   |
| 2   | H, P | -   | -    | -    | -    | -    | -   | -    | -   |
| 3   | -    | M   | M    | -    | -    | M    | -   | M    | -   |
| 4   | -    | M   | M, H | -    | M, H | -    | M   | M    | -   |
| 5   | -    | -   | -    | -    | M, H | H    | -   | -    | -   |
| 6   | -    | -   | M    | M, H | -    | -    | -   | M    | -   |
| 7   | -    | -   | -    | -    | -    | M, H | -   | M    | -   |
| 8   | -    | M   | -    | -    | -    | M, H | -   | -    | -   |
| 9   | -    | -   | -    | -    | -    | -    | P   | -    | -   |
| 10  | -    | -   | -    | -    | -    | -    | P   | -    | -   |
| 11  | -    | -   | -    | -    | M    | -    | P   | -    | M   |
| 12  | -    | -   | -    | -    | M    | -    | -   | M, H | -   |
| 13  | -    | -   | M    | -    | M    | -    | -   | M    | M   |
| 14  | -    | -   | -    | -    | M, H | -    | -   | -    | -   |
| 15  | P    | -   | -    | -    | -    | -    | -   | -    | -   |

## Risks

- **Redrawing replies** could disturb copying, or slow down long ones. It is the part
  most likely to go wrong, so it is built last, has its own setting, and is dropped
  if criterion 7 or 8 cannot be met. The picker does not depend on it.
- **The whole-window view hides the chat** in a narrow terminal. Escape brings it back.
- **The mod interface is new, and may change.** All calls to it stay in `hooks/mod/`.
- **CI has no Claude Code,** so the mod's own tests run by hand unless the plan adds it.

## Notes

Tested on 2026-12-22 with a throwaway plugin holding a session-start hook, a hook on
Bash and a mod, installed in separate settings folders. "Hooks" means both shell
hooks in Claude Code, and the session-start hook in Codex.

| Where the mod is named                     | Claude Code 2.1.117, 2.1.207 | 2.1.286, 2.1.356 | Codex 0.179            |
| ------------------------------------------ | ---------------------------- | ---------------- | ---------------------- |
| nowhere (no mod)                           | hooks run                    | hooks run        | hooks run              |
| `hooks/hooks.json`                         | hooks run                    | hooks, mod run   | file rejected, warning |
| a second file, with an empty `hooks` entry | hooks run                    | hooks, mod run   | hooks run              |
| a second file, without that entry          | plugin "failed to load"      | hooks, mod run   | not tested             |

Claude Code was run without a screen, against a stand-in for its API. In Codex the
hook ran with its trust check switched off for the test. Codex otherwise asks the
person to review a plugin's hooks first.

The test plugin's manifest also held a setting and a types entry in one of its variants,
and that variant behaved the same in every Claude Code version above.

A throwaway mod was then run in Claude Code 2.1.356 in a simulated terminal, with no
display setting:

- Claude Code was in fullscreen display mode at both sizes tried, 80x24 and 160x50.
- A picker of 20 items worked with Up, Down and Enter at 80x24, showing five at a time.
- The pane had 6 rows at 80x24 although it asked for more. The whole-window view worked
  there. At 160x50 the pane sat beside the chat, with 44 rows.
- Escape gave the keyboard back, and Ctrl+X then X closed the pane without touching text
  in the prompt. With text in the prompt, Ctrl+X then Tab did not move the keyboard to it.
  _Not so when tried again on 2026-12-24:_ it did in 2.1.299, 2.1.314, 2.1.325, 2.1.328,
  2.1.333, 2.1.334, 2.1.336, 2.1.337, 2.1.353 and 2.1.356 to 2.1.358, beside the chat at
  160x50 and at 80x24, with one word, two lines and a command begun in the prompt; and with
  fullscreen display mode off in 2.1.299, 2.1.325, 2.1.356 and 2.1.358.
- Titles were drawn in a reply, in italics and not dim, with code and tables intact.
- A click on a mention opened the pane, at 160x50. It was not tried at 80x24.
- In a terminal that does not announce link support, each link printed its whole address.
- A reply drawn by the mod itself lost the mark that opens a reply, so the mod must draw it.

An adversarial review on 2026-12-22 found six blocking faults in this spec's first draft.
Rules 4 to 9 and the criteria were rewritten in answer.

Building it showed that the mod needs Claude Code 2.1.299 or newer. Versions 2.1.287 and
2.1.296 refuse a mod that passes `$` to a function in another file, and an installed
plugin then says nothing in the chat. Joining the mod into one file would load there. It
was turned down: it would serve 11 published versions, whose hooks and skills work anyway.

Two more limits of older versions were found by running them. A pane that asks for a part
which scrolls by itself is drawn empty before 2.1.337, and a pane cannot take the whole window
before 2.1.334: it stays in its small box when it asks to. The mod asks Claude Code for its
version. In an older one it does not ask for the scrolling part, and does not offer `w`. With
fullscreen display mode off, no version tried gives a pane the whole window, and `w` is not offered
there either (added 2026-12-24).
