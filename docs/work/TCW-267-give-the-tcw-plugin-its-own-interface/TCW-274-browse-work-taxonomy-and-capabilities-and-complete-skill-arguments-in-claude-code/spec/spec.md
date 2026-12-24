# Spec — Browse work, taxonomy and capabilities, and complete skill arguments, in Claude Code

_Approved by the requester on 2026-12-23, with the links added to `tcw taxonomy list --json` and `search --json`, finished
items hidden until the person searches, suggestions for the plan-work, drive and autonomous-work skills too, and no
setting of its own._

_Changed on 2026-12-23, while it was built. The links of a term are introduced by the words "links to" and not by an
arrow, which nothing explained. The work list's title says "20 unfinished of 224", so that the number explains itself.
Where not all entries of a heading are drawn, it says so, as in "plan · 100 of 240". In a box of a few rows above the
prompt, a message too long for one row is cut at the top, and stands whole after the entries: whole at the top it left
no row for the entries, and none for the field. After `/tcw:extras-autonomous-work`, an item typed before is not
suggested again. After review round 1: when the list changes while an entry has the keyboard, it stays on that entry
(rule 4), and suggested items come by priority (rule 7)._

Terms: a **mod** is plugin code that runs inside Claude Code and can draw in its interface.
A **pane** is the area a mod opens for its own content. A **suggestion** is a row Claude Code
shows above the prompt box while the person types. An item is **finished** when it is
completed or discarded. D1 to D8 are the shared decisions in TCW-267's spec. "Tested" means a
run described under [Notes](#notes).

## Capability changes

- **New:** `plugin/browse-records-inside-claude-code`, `plugin/complete-skill-arguments`.
- **Changed:** `taxonomy/browse-the-term-forest`: `tcw taxonomy list --json` gives each term's
  links.
- **Changed:** `plugin/turn-the-interface-off` names the suggestions.
- **Changed taxonomy:** the Feature `claude-code-interface` covers terms and capabilities too.

## Problem

- A list of records in a session is a block of identifiers: `tcw work list`, `tcw taxonomy
list` and `tcw capabilities list` print one full identifier for each line.
- The pane opens an item by name or from those mentioned in the conversation
  (`hooks/mod/picker.tsx`). It cannot show the project's other items, a term or a capability.
- `/tcw:stage-prompt` needs a stage and an item (`arguments: [stage, item]` in
  `skills/stage-prompt/SKILL.md`). Claude Code shows those two words as a hint and suggests
  nothing (tested).
- No command gives the links of all terms. `tcw taxonomy list --json` leaves them out
  (`term_record`, `tcw/tree_scope.py:66-71`), and `tcw taxonomy show` gives one term's. Asking
  for all 90 terms of this repository took 15.5 seconds.

## Goals

1. Find any work item, term or capability of the project, and read it, without leaving Claude
   Code or knowing its identifier.
2. Start a TCW skill on an item by typing a part of its key or a word of its title.

## Non-goals

- Editing records, or opening a list when an agent runs a listing command.
- Searching the text of requests, descriptions and documents. `tcw taxonomy search` and `tcw capabilities search`
  search descriptions; `tcw` has no such command for work items.
- Work items of other projects, and suggestions anywhere but in a command's arguments.
- Remembering a list's search after the pane is closed.

## Design

**1. Where it runs.** It is part of TCW-270's mod and starts under the same conditions. It has
no setting of its own: `interface` turns it off with the rest. It adds one event,
`prompt.autocomplete`, which 2.1.299, 2.1.325 and 2.1.357 know (tested).

**2. The command.** `/tcw-browse [work|taxonomy|capabilities]` opens a list in TCW-270's pane,
with that pane's size rules and its limits in older versions. Without a word it opens work. With
any other word it opens nothing, and says which three there are.

**3. What each list shows.** Every entry has a line with its name. A line too long for the pane
is cut, so that entries stay easy to scan. Headings give the number of entries under them.

_Work_, under a heading for each stage in the order of the lifecycle, because the question is
usually what is where. Within a stage, the highest priority comes first. The second line has the
priority, the tags and the blockers that are not finished.

    Work  20 unfinished of 224 · read at 11:20
    Find:
    request · 16
      TCW-99  TCW 4.0: overhaul how TCW projects relate and how they are deplo…
         medium · capabilities, cli, taxonomy, web, work
      TCW-281  Answer open questions from the list, and see which work items w…
         medium · skills · blocked by TCW-271
    spec · 1
      TCW-274  Browse work, taxonomy and capabilities, and complete skill argu…
         medium · capabilities, skills, taxonomy

Finished items are left out until the person searches, since here they are 204 of 224. The last line says so: "204
finished: type a word to find them". It is there too when every item is finished. An item
without a key, as on the filesystem, shows its title alone. A blocker that the list does not
hold, such as one of another project, is shown by its folder's name.

_Taxonomy_, under "Vocabulary" and "Features", in the order `tcw` gives, a nested term indented
directly after its parent, also where `tcw` gives the parent elsewhere. The second line has the names of the terms it links to.

    Taxonomy  90 of 90 · read at 11:20
    Find:
    Vocabulary · 58
      Adoption
         links to Work Item, Work inbox, Jira work backend
      Capability
         links to Term, Subject
        Status

_Capabilities_, under the first part of their path, which is the area of the product. The status
comes first on the line, because it is what differs between neighbours.

    Capabilities  131 of 131 · read at 11:20
    Find:
    taxonomy · 15
      Supported  Label a term
      Partial    Inherit taxonomy from parents

An inherited term or capability ends its line with "from" and the project that owns it. When the project
overrides an inherited term, `tcw` lists only the project's own, but the links and parents of other terms still name
the inherited one. Such a link or parent means the listed term with the same path: it gives its name, its indent and
its incoming links, and opens it. A capability whose status `tcw` cannot tell, because a parent project is missing,
says "no status".

**4. Finding a place.** The list opens with the keyboard in the field **Find**, whatever the pane showed
before (made so 2026-12-24: beside the chat, after the questions or a choice, it was elsewhere). Typing narrows
the list to the entries that hold every word typed, in any part of the lines above, the heading
or the identifier. In the work list this also searches finished items, under their own headings.
So `jira missing` or `review skills` works without anything to learn.

- Down, Tab or Enter goes from the field to the first entry, and Tab to the next. Enter opens it.
- When the list on screen changes, because it was read again or an item in it was, the keyboard stays on the entry it was
  on, wherever that now stands. When that entry is gone, or is no longer among those drawn, the keyboard goes to the
  field, as it does after `b`: Enter there opens nothing, while on the entry that took its place it would open another
  than the person chose. The mod moves the keyboard only from one of the list's entries: not while the person types in the field, is on a
  button, or has gone to the prompt or to another place.
- Page Up and Page Down scroll. In versions before 2.1.334, whose pane is a box of six rows,
  they scroll only once an entry has the keyboard (tested).
- At most 100 entries are drawn. Below them stands how many more there are, and to type a word.

At 80x24 the list takes the whole window, 23 rows. In a window of 110 columns or more it is
beside the chat, by TCW-270's rule, with the same content.

**5. Reading an entry.** An item opens as in TCW-270. A term or a capability opens in the same
pane, read with `tcw taxonomy show --json` or `tcw capabilities show --json`:

- a term: its name, kind, owner and labels, its parent, the terms it links to, the terms that link to it,
  and its description;
- a capability: its name, status, owner and other fields, and its text.

Each term named there opens too. Opening a capability also reads the terms when they were never read, for their
names. `r` reads the entry again. `b` returns to the list as it was,
with the same search, and with the keyboard on the entry that was opened, so that the next one is
one Tab away (tested in three versions). The pane names the keys that work where the person is.
While the field has the keyboard, letters are typed into it, so the list's own `r` works
once an entry has it.

**6. Where the data comes from.**

| List         | Command                                   | Time here      | Size   |
| ------------ | ----------------------------------------- | -------------- | ------ |
| Work         | `tcw work list --all --json` (TCW-270)    | 1.3 s, in Jira | 183 KB |
| Taxonomy     | `tcw taxonomy list --scope up --json`     | 0.2 s          | 19 KB  |
| Capabilities | `tcw capabilities list --scope up --json` | 0.2 s          | 31 KB  |

- **When.** The work list is read when TCW-270's rule 8 says. `/tcw-browse` and `r` read the
  list on screen again. Until the answer comes, the last list is shown with its time and
  "reading…". Terms and capabilities are first read when the person opens them, so a session that
  never does starts no more commands than today. There is no timer.
- **Inherited records** need `--scope up`; without it `tcw` lists only the project's own. When a
  parent is not on this machine, that command fails with exit code 7, and the plain one works (both
  tested). The mod then shows the project's own records under `tcw`'s message.
- **The links** are added to `tcw taxonomy list --json` and `search --json` as `vocabulary` and
  `relatesTo`, the two names `tcw taxonomy show --json` uses. `tcw serve`'s lists of terms use the same record and
  gain them too. `tcw` already has them in memory at
  that point. With a `tcw` that leaves them out, the list shows terms without links.
- **An empty list** says so: "This project has no work items.", and names the other two
  lists' commands. A project without a work store makes `tcw work list` fail, so a list that failed with no earlier
  one to show names them too, under `tcw`'s message. A search without a match says "Nothing here holds" and the words.
- **A failure** shows `tcw`'s message above the last list and its time, or alone if there is none.

**7. Suggestions.** While the person types an argument of one of these commands, Claude Code shows
the matches above the prompt box, five at a time:

    TCW-271   review · Keep an agent's unanswered questions in view in Cl…
    TCW-272   plan · Follow the progress of work in Claude Code, includin…
    ───────────────────────────────────────────────────────────────────────
    ❯ /tcw:stage-prompt plan TCW-27

| Command                                                             | Suggests                                                       |
| ------------------------------------------------------------------- | -------------------------------------------------------------- |
| `/tcw:stage-prompt`                                                 | a stage, then an item                                          |
| `/tcw:stage-subagent`                                               | the same, without the stages it refuses: `inbox` and `request` |
| `/tcw:commands-drive-work-to-completion`, `/tcw:commands-plan-work` | an item, as the first word                                     |
| `/tcw:extras-autonomous-work`                                       | an item, for as long as every word before it is an item        |
| `/tcw-work-item`                                                    | an item, finished ones last                                    |
| `/tcw-browse`                                                       | the three lists                                                |

- **Stages** are those `tcw work stage prompt` has text for: inbox to qa, and postmortem. For a
  stage the project has turned off, that command prints its text with a note
  (`tcw/work/cli.py:750`), so the mod does not ask which are on. After `inbox`, which takes no
  item, none is suggested.
- **Items** match when the word typed is the start of the key, of the key's number, of the
  folder's name or of a word of the title, in capitals or not. Only unfinished items are
  suggested, except where the table says otherwise and after `postmortem`, where only completed
  ones are. The word already typed in full is not suggested. One whose key, key's number or folder's
  name is the typed word in full comes first, so that `9` is APP-9 and not APP-92. Then they come by priority, the most
  urgent first, and within one priority in the order of `tcw work list`, as in `/tcw-browse`, since Tab takes the first.
- **What is written** is the ticket key, or on the filesystem the item's path in the work store,
  which names a nested item too. A stage is written with a space after it.
- **Keys** are Claude Code's. Tab takes the first row. Down and Up choose, Enter takes the chosen
  one, and nothing is sent. Enter with none chosen sends the text as typed. Escape hides
  the rows (all tested). The mod sends nothing and changes the prompt box in no other way.
- **Before the first letter** nothing can be suggested: Claude Code asks a mod only once a
  word has begun. It shows its own hint there, such as `[stage] [item]`.
- **Before the list is there** stages are suggested and items are not. They come with the
  next letter typed after it arrived (tested). `/clear` and `/resume` empty the list, so typing an argument also
  starts a read when there is none, as the pane's commands do. The mod never waits for `tcw` while someone types,
  and a failed read leaves the last list in use, without a message.

### Alternatives considered

- **Claude Code's own drop-down list**, as TCW-270's picker uses. It shows about eight rows at
  any window size, has no headings or second lines, and Page Down does nothing in it (tested).
- **Down and Up from entry to entry.** It needs the event `ui.key`, which 2.1.299 and 2.1.325 do
  not have, and naming it would stop the whole mod there.
- **Three commands, or buttons to change lists.** One command with a word is less to learn, and
  the word is suggested. Buttons would stand between the field and the first entry.
- **First a list of stages or areas, then its entries.** One more step for each entry, and a
  search over all of them would need a place of its own.
- **Links only when a term is opened.** It needs no change to `tcw`, but the request asks for them
  in the list, and which terms link _to_ one could not be told at all.
- **The way of claude-skill-args,** which adds `!value` arguments, asks for missing ones and starts
  the skill itself. It reads the prompt box twice a second and submits for the person.

## Abstraction litmus test

- **Links in `tcw taxonomy list --json`:** no new operation, and none on what a backend owns. Terms
  are files of the repository in both modes, and `list` already reads the whole term.
- **Everything else** is display in one harness, read through `tcw`.

## Use cases

- **UC-1:** no configuration, and no command at session start that does not run today.
- **UC-2, UC-3, UC-7:** inherited terms and capabilities are listed with their owner. An entry that
  the project overrides is listed once, as its own.
- **UC-4:** paths and stores are `tcw`'s to find. The active project is that of the session's folder.
- **UC-5:** `tcw work list` keeps only this project's tickets.
- **UC-6:** rule 6 says what is shown when a parent is not on this machine.
- **UC-8:** nothing crosses from one family to another.
- **S-1, S-7:** nothing is decided or written.
- **S-2:** Codex and Pi get the links in `tcw taxonomy list --json`. No instruction relies on the
  rest.
- **S-3:** both backends. An item without a key is listed by title and written by its path.
- **S-4, S-10, S-11:** the lists are those of this checkout. No file is written, and git is not used.
- **S-5, S-6:** the setting is the person's own, and nothing runs without a screen.
- **S-8:** with Jira unreachable, the last work list stays with its time and the message, and terms
  and capabilities open as usual.
- **S-9:** two fields are added to one output, whose schema number stays 2. Rule 6 covers an older `tcw`.
- **S-12:** `tcw` is started without a shell, as today.
- **S-13:** the two lists work without a work item, and the empty work list names them.

This answers the checklist and adds no setup. Its question 10 is met by a test with two repositories,
the parent's store in the second.

## Acceptance criteria

"Newest" is the newest Claude Code when the round is written, and is meant where no version is named.

1. With `interface` off, under `claude -p` and outside a TCW project, there is no `/tcw-browse`, no
   suggestion, and no `tcw` process.
2. At 80x24 and at 160x50, with the keyboard alone, `/tcw-browse` shows the unfinished items under
   their stages, in lifecycle order, highest priority first. An item with two tags, one unfinished
   and one completed blocker shows its priority, both tags and only the unfinished blocker.
3. Typing a word of a completed item's title shows it under "completed". Down, then Enter, opens it.
   Before that search, the last line gives the number of finished items. `b` returns to the same search with the keyboard on that item. Escape then gives the keyboard to the
   prompt box, which is empty.
4. `/tcw-browse taxonomy` shows each term under its kind, a nested one indented under its parent, with
   the names of the terms it links to. An opened term lists the links in both directions, and
   opening one of them and pressing `b` twice returns to the list.
5. `/tcw-browse capabilities` shows each capability under its area with its status. Typing `partial`
   leaves only those whose lines, area or identifier hold that word. An opened one shows its fields
   and text, and its Feature opens.
6. `tcw taxonomy list --json`, with each `--scope`, and `tcw taxonomy search --json` give `vocabulary`
   and `relatesTo` for every term, equal to those of `tcw taxonomy show --json`. The output without
   `--json` is unchanged.
7. In a project whose parent keeps its records in a second repository, both lists show the
   inherited records with their owner, and an overridden one once. A parent's term that links to the overridden one, and
   one nested under it, show and open the project's own. With the parent missing, they show
   the project's own and `tcw`'s message.
8. In a project with no work items, and in one made with `tcw project new taxonomy capabilities`, `/tcw-browse` names
   the other two, which open. The first says that there are no work items, the second shows `tcw`'s message.
   `/tcw-browse` with any other word opens nothing and names the three.
9. With 1,000 items, of which 400 match, the list draws 100 and says "300 more", and a letter typed
   shows within a second.
10. With `tcw` failing, and with one that takes 20 seconds, each list opens at once, with the last list
    and its time if there is one, and shows the message or "reading…".
11. In a session left idle for 10 minutes with a list open, the mod starts no `tcw` process. Starting a
    session starts none for terms or capabilities. `r` on an entry of a list, and in an opened term, reads that again.
12. In 2.1.299, 2.1.325 and the newest: `/tcw:stage-prompt s` and Tab writes `spec` and a space.
    A word of an unfinished item's title, the start of its key, and the start of its number each
    suggest it, and Tab writes its key. Nothing has been sent. Enter with no row chosen sends
    exactly what was typed.
13. Each row of rule 7's table holds. No finished item is suggested for `/tcw:stage-prompt spec`, only
    completed ones after `postmortem`, and none after `inbox`. `/tcw:stage-subagent` suggests neither `inbox` nor `request`. After
    `/tcw:extras-autonomous-work` two items in a row are suggested, and nothing after a word that is no item. A key typed
    in full is not suggested. In a project on files, a nested item is
    written as a path that `tcw work show` accepts.
14. Before the first list has arrived, a stage is suggested, an item is not, and typing is not
    delayed. The next letter after the list arrives brings the item. The same holds right after `/clear`, with no message sent
    first. With a `tcw` that gives no links, the terms are listed without them.
15. TCW-270's criteria 4, 6 and 15 hold as they stand when this is built, and this item adds no `$.prompt.submit`,
    `$.prompt.fill` or `$.session.send`. TCW-281 and TCW-282 change what criterion 15 says of `$.prompt.fill`. All of 2 to 5 hold in 2.1.299, with the
    pane's limits TCW-270 names.
16. The mod's stage names and their order equal TCW's own stage table.

### Coverage

"M" is a test of the mod's own, "P" a pytest test, "H" a check by hand recorded in the implement round.
"-": the criterion does not reach the rule. Nothing is built, so no line is cited.

| #   | 1    | 2    | 3    | 4    | 5    | 6    | 7    |
| --- | ---- | ---- | ---- | ---- | ---- | ---- | ---- |
| 1   | M, H | M    | -    | -    | -    | M    | M    |
| 2   | -    | M, H | M, H | -    | -    | -    | -    |
| 3   | -    | -    | M    | M, H | M, H | -    | -    |
| 4   | -    | M    | M, H | -    | M, H | -    | -    |
| 5   | -    | M    | M, H | M    | M, H | -    | -    |
| 6   | -    | -    | -    | -    | -    | P    | -    |
| 7   | -    | -    | M    | -    | -    | M, P | -    |
| 8   | -    | M    | -    | -    | -    | M    | -    |
| 9   | -    | -    | -    | M, H | -    | -    | -    |
| 10  | -    | M    | -    | -    | -    | M    | -    |
| 11  | -    | -    | -    | -    | -    | M, H | -    |
| 12  | H    | -    | -    | -    | -    | -    | M, H |
| 13  | -    | -    | -    | -    | -    | -    | M    |
| 14  | -    | -    | -    | -    | -    | M    | M, H |
| 15  | P, H | H    | H    | H    | H    | -    | P    |
| 16  | -    | -    | P    | -    | -    | -    | P    |

TCW-267's criterion 8 is held by 12 and 13, its 5 by 11 and its 9 by 1.

## Risks

- **Reaching an entry far down takes many presses of Tab.** The field is the answer: one word
  usually leaves a handful. Scrolling with Page Down does not move the keyboard.
- **A suggestion may appear for a word that means something else,** as when `/tcw:commands-plan-work` or
  `/tcw:extras-autonomous-work` is followed by a sentence. After the first word that is no item, none comes. It does nothing unless the person takes it, but
  Tab does take the first row. If that disturbs, those rows of rule 7's table can go without touching
  the rest.
- **The work list grows** by three fields for each item in what the mod keeps in memory. TCW-272
  adds the blockers too, and the two must share one field.
- **An item made elsewhere** is not suggested until the list is read again.
- **The mod interface is new, and may change.** All calls to it stay in `hooks/mod/`.

## Notes

Tested on 2026-12-23 with a throwaway mod in Claude Code 2.1.357, 2.1.325 and 2.1.299, in a simulated
terminal on macOS, with clean settings, a stand-in for the model, and a stand-in for `tcw` that printed
this repository's real lists: 224 items, 90 terms with 212 links, and 131 capabilities.

- The three lists, the field, opening an entry and returning worked in all three versions. In the older
  two the pane had six rows at 80x24, which hold two or three entries.
- `$.ui.focus` put the keyboard back on the opened entry in all three. Without it, Tab began again at
  the top.
- With 1,000 made-up items, all matching, the list of 100 was drawn again within 0.25 seconds of a letter,
  in 2.1.357 and 2.1.299.
- Suggestions behaved the same in all three versions, but Escape on the rows, a slow list and a project on files were
  not tried in 2.1.325. A description of up to 60 characters stays on one row at 80 columns; a longer one takes
  two, and fewer items then fit.
- A row's label is cut to about 30 characters at 80 columns, so the title goes in the description.
  A long path was cut at its beginning, so on the filesystem the label is the folder's name.
- `tcw taxonomy list` and `tcw capabilities list` took 0.19 to 0.24 seconds, `tcw work list --all` 1.3,
  three runs each.

Not tried: the field inside the part of the pane that stays in place while the rest scrolls, which TCW-270's
pane has from 2.1.337 on; the lists in that mod itself; the desktop app and VS Code; Windows; the
order by priority; and `/tcw-work-item`, the plan-work, drive and autonomous-work skills in rule 7's table.

claude-skill-args was read on GitHub, and not run.
