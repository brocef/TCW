# Plan — Follow the progress of work in Claude Code, including subagents and other sessions

Rules 1 to 7 and criteria 1 to 19 are those of the spec. Criterion 16 is withdrawn. "The mod" is the code under `hooks/mod/`. An **atom** is a value the mod has Claude Code keep for the session. A **listener** is a function the mod registers with `on(...)` for an event. The **list of items** is what `tcw work list` gave, kept by `items.ts`. **Claude Code's list** is what `claude agents --json` prints.

**Start from `main` after TCW-271 is merged,** in a worktree with its own virtual environment. This plan was written against the branch `tcw-271-questions` at `79d244e65`. If a review changed a file named here, read it again before the step.

Every step from 2 to 10 starts with tests that fail for the reason the step gives, ends with `python scripts/test_mod.py` passing, and is one commit. The mod works after each. Every new part has its own file, since `pane.tsx` is long already.

## Where the spec leaves something open

The spec was not changed. The builder follows "Planned" unless the lead session says otherwise.

1. **"Not in Claude Code's list" cannot be said of the right rows.** If the trial of step 1 finds sessions of the desktop app or VS Code missing from the list, the spec wants other words for them. But an entry has exactly the fields of rule 6 (criterion 10), and none says where a session is shown. _Planned:_ if they are missing, stop and ask. The likely answer is one more field, which changes rule 6, criterion 10 and TCW-267's D4.
2. **Exit code 3 after a move that worked.** Rule 4 counts any command that ends with 3 as a refused move, so `tcw work advance X && other` is called refused when `other` ends with 3. _Planned:_ as written. Better: a printed new stage outweighs the exit code.
3. **A blocker in another project** is not in the list of items, so rule 3 cannot say whether it is finished. _Planned:_ it does not count as "blocked", and the view shows it without a stage.
4. **The label of another project's item:** rule 3 shows a folder's name, and UC-3 says "its identifier". _Planned:_ the folder's name without its date, cut to 24 characters, until the view has read the item. Then the key and stage.
5. **No project ID,** because `tcw project config` failed. The spec is silent. _Planned:_ no entry is written, the view says why, and the next message or `r` tries again.
6. **The `interface` setting turned off in a running session** stops all of the mod, so the entry would stay. _Planned:_ step 9 removes it.

## What the builder must know of Claude Code

**A second listener without a matcher for one event stops the whole mod,** and so does an event that 2.1.299 does not know. Several listeners with a matcher are allowed, also when they overlap (tried in 2.1.299, 2.1.325 and 2.1.357). What is there now:

| Event                                                 | Where, and when registered                                                                       | For this item                                                                |
| ----------------------------------------------------- | ------------------------------------------------------------------------------------------------ | ---------------------------------------------------------------------------- |
| `session.start`, `session.attach`                     | `register.tsx`, no matcher                                                                       | extend `start()`                                                             |
| `session.end`                                         | `register.tsx`, no matcher. With `questions` off also `asking.ts`, matched on `clear`            | extend the one in `register.tsx`                                             |
| `prompt.submit`                                       | `notes.ts`, no matcher, **only with `questions` on**                                             | move to `register.tsx` (step 3)                                              |
| `ui.close`                                            | `pane.tsx`, `openQuestions`, no matcher, **only with `questions` on**                            | move to `drawPane` (step 3)                                                  |
| `tool.call`                                           | `items.ts`, matched on Bash and PowerShell; `asking.ts`, matched on the two tools                | extend the one in `items.ts`; new one matched on `Skill`                     |
| `command.run`                                         | `pane.tsx`, matched on each command                                                              | new ones matched on `tcw-progress`, `tcw:stage-prompt`, `tcw:stage-subagent` |
| `ui.render`                                           | `Pane` with its ID (`pane.tsx`), `AbovePrompt` (`strip.tsx`), `AssistantMessage` (`replies.tsx`) | new one matched on `SessionMode`, the footer's labels                        |
| `agent.spawn`                                         | none                                                                                             | new one, no matcher                                                          |
| `prompt.compose`, `session.compact`, `session.append` | `asking.ts`, `notes.ts`, `picker.tsx` (the last matched)                                         | not touched                                                                  |

**Kept values.** During one event, `read` can give the value from when the event began, though another event has changed it since. Code that goes on after an event uses what `update` returned, or what the function that made the change returned, and does not `read` again. A drawing may not change a value.

**A reload of the mod,** which every change of a setting causes, loses its variables and timers, keeps its atoms, and runs `start()` again.

**The shared storage was tried on 2026-12-23,** the first of the two things the spec left open. Four sessions wrote 150 keys each at the same moment, twice in each of 2.1.299, 2.1.325 and 2.1.357. No write was lost without an error. In 2.1.357, 2 of 1,200 writes failed with "Lock file is already being held". So the store can be used as the spec says, and step 9 tries a failed call again.

## Steps

### 1. Try what is still open

No file in the repository changes. The driver is `session.py` and `lib.py` in the folder of the spec's trial. If that is gone, write one: a pseudo-terminal, a local server that answers as the model, and `HOME` and `CLAUDE_CONFIG_DIR` in a temporary folder. The programs are the npm packages `@anthropic-ai/claude-code-<system>` at the versions wanted.

- **Does Claude Code's list hold sessions of VS Code and the desktop app?**
    - _VS Code:_ start it with a new `--user-data-dir` and `--extensions-dir`, with `CLAUDE_CONFIG_DIR`, `HOME` and `ANTHROPIC_BASE_URL` set to the temporary folder and the local server. Install the Claude Code extension there, open a chat, and run `claude agents --json` with the same `CLAUDE_CONFIG_DIR`.
    - _The desktop app_ needs a person's sign-in and their own settings folder, so the builder does not try it. Ask the lead session whether the requester will open one local session there and run `claude agents --json`, which only reads.
    - _Listed:_ go on. Note the fields it has. _Not listed:_ point 1 above; steps 2 to 9 can go on meanwhile. _Could not be tried:_ go on, and the round and the guide say so.
- **Does the footer's label go away at `/clear`,** when its atom is emptied, without another drawing? If not, step 5 asks for one with `$.ui.invalidate("ui.render")` from the timer that `strip.tsx` uses for a new conversation.

**Proof:** the answers for each version, for the implement round.

### 2. Claude Code's list with states and reasons

- **Change** `hooks/mod/sessions.ts`:
    - new `listSessions($, own)`, which answers either `{ isKnown: true, sessions }`, each with `id`, `status`, `waitingFor` and `state` (null when absent or not text), or `{ isKnown: false, problem }`, one plain sentence;
    - `openSessions` keeps its name, arguments and answer. It calls `listSessions` and gives the set of IDs, or null. `saved.ts` does not change;
    - the reasons: `claude` was not found on the `PATH`; no answer within 5 seconds; the command's own error text, cut to 300 characters, or its exit code; something other than a list; a session without an ID; this session is missing. `runTcw` in `tcw.ts` shows how to tell the first two apart;
    - calls wait for each other, so that two never run at once. A caller never gets the answer of a call that began before it asked: TCW-271 reads its files first and relies on a later list.
- **Create** `hooks/mod/sessions.test.ts`: each reason, each field, a word the mod does not know, one ID twice, and two calls at once.
- **Proof:** `saved.test.ts` passes **unchanged**. The one difference for TCW-271 is that its call may wait for the view's. Rule 6; the reasons of criterion 17.

### 3. Prepare the shared parts

Nothing a person sees changes.

- **Change** `hooks/mod/notes.ts`, `hooks/mod/pane.tsx` and `hooks/mod/register.tsx`:
    - `noteAnswers` becomes a function that `register.tsx` calls from the one `prompt.submit` listener;
    - the `ui.close` listener moves from `openQuestions` to `drawPane`.
- **Change** `hooks/mod/items.ts`:
    - `refreshItems` answers the list as read by a call to `tcw` that began after the request. While a read is under way, all who ask share the one that follows it, as now;
    - `itemNamed` also knows the id-path: the full identifier after its first `/`;
    - `ListedItem` gains `blockedBy`, from the record's `blocked-by`, so the atom's shape becomes `items-2`;
    - new `correctItem($, copy)` puts a title, key, stage and blockers just read into the kept list, and answers the list. `readItemOf` in `reading.ts` calls it after each read.
- **Change** `hooks/mod/tcw.ts` and `items.ts`: `readSite` becomes `readProject`, which takes the ID (the line starting `id:` at the margin) and the Jira address from one `tcw project config`. Both users share that one run.
- **Change** `hooks/mod/types.d.ts` and `hooks/mod/testing.ts`: `blockedBy`, and in the stand-in `store.keys`, `store.delete`, and a store that can refuse the next few calls.
- **Change** the tests beside these files: closing the pane with `questions` off, a child item found by its id-path, two requests for the list at once, and an ID among indented lines that also say `id:`.
- **Proof:** the other tests pass with no more change than the new field. Rule 2's lookup.

### 4. Read a shell command

- **Create** `hooks/mod/commands.ts`, which calls nothing of Claude Code's. `stageCommands(text)` answers the `tcw` commands of rule 2 in order, each with its verb (`advance`, `discard`, `prompt`), the item's name, the stage given to `prompt`, whether it is a dry run, whether it runs in another folder, and whether it is put in the background with `&`. `stageSkill(name, args)` does the same for the two skills.
    - A command starts at the beginning, after `;`, `&&`, `||`, `|`, `&`, a line break, `(`, `{`, `$(` or a backtick, after `VAR=value`, and after `if`, `then`, `else`, `do`, `!`, `time`, `env`, `exec` or `command`. Never inside quotes, a comment or the lines of a heredoc.
    - `tcw` may have a path before it or `.exe` after it. `-C` counts with a space or `=`. `--to` and `--reason` take a value, and may stand before the item.
    - `cd`, `pushd`, `Set-Location` or `-C` means another folder, unless it names the session's own.
- **Create** `hooks/mod/commands.test.ts`, a table: every example of criterion 2, `--dry-run`, a commit message in quotes and in a heredoc, `echo tcw work advance X`, two commands in one line, a shell variable for the name, `cd <own folder> && …`, and PowerShell's `& tcw`.
- **Proof:** rule 2, and the parts of criteria 2 and 4 about which words count.

### 5. The item in hand, its label and the setting

- **Change** `.claude-plugin/plugin.json`: the setting `progress`, titled "Progress of work", on by default. Its description names the label, `/tcw-progress`, and what other sessions can read.
- **Create** `hooks/mod/hand.ts`:
    - the atom `hand`, written with `lasts: "transcript"`: the item's full identifier; what was last known of it (key, stage, blocked), for when the list does not hold it; the printed stage and the stage before it; and the move that did not happen (step 6);
    - `takeInHand($, command)`. It looks the name up in the list, and waits when the list is being read. After `advance` and `discard` it looks again in the list that the command causes to be read. A full identifier of another project is kept as it stands. Any other name that is not found changes nothing. A count of the calls makes the last command win when an earlier lookup is slower;
    - `handShown(...)`, a plain function for the label and the entry: the item with its stage and "blocked", or nothing once it is completed or discarded;
    - listeners for `tool.call` on `Skill` and `command.run` on the two skills. Only calls without `agentId` count. The person's own command goes on unchanged.
- **Create** `hooks/mod/label.tsx`: the `SessionMode` listener adds the label after the labels that are there. It gives rule 3's text, and calls `next` with nothing changed when there is no label.
- **Change** `hooks/mod/items.ts`: `followChanges` takes a function that gets the call, its result, the list from before and the promise of the list after. With `progress` off it gets none.
- **Change** `hooks/mod/register.tsx`, `types.d.ts`, `testing.ts` (`hand` is also emptied by `forget`) and `tests/test_plugin_manifests.py` (the fourth setting).
- **Create** `hooks/mod/hand.test.ts` and `hooks/mod/label.test.ts`: every line of criterion 2, a command that comes before the list was read, two commands whose lookups end in the other order, resuming, `/clear`, both backends' labels, the cut at 24 characters, open and finished blockers, points 3 and 4 above, a finished item, and the setting off.
- **Proof:** criteria 1, 2 and 3 without a real session; criterion 4's "blocked".

### 6. A move that did not happen

- **Change** `hooks/mod/hand.ts`: after `advance` in the main conversation, judge by rule 4 with the list from before the call and the one read after it. The names of stages are a constant in `commands.ts`. Not judged: a call with `run_in_background`, a result with `backgroundTaskId`, a command with `&`, and a dry run. Keep the last 2,000 characters of what was printed, since the reason comes last, without control characters (`clean` in `texts.ts`).
- **Change** `hooks/mod/label.tsx`: `, not moved`.
- **Change** `hooks/mod/hand.test.ts`: exit code 3; the reason through `| tail -1`; a call the person turned down; each case where only exit code 3 counts; a list that still gives the old stage; the printed stage shown until the list moves on; the text gone after a move that works and after another item; and the three successful moves of criterion 4.
- **Change** `tests/test_plugin_manifests.py`: no `--dry-run` in the source is given to `tcw` in an argument list. `commands.ts` holds the word, to recognise it.
- **Proof:** criterion 4 without a real session.

### 7. The view: this session's item

- **Create** `hooks/mod/progress.tsx`: the command `/tcw-progress`, registered with `immediate: true`, and the first part of rule 5.
- **Change** `hooks/mod/types.d.ts`, `reading.ts`, `texts.ts` and `pane.tsx`: a new place, `{ kind: "progress"; id: string | null }`, where `id` is the item in hand. With an ID it reads, goes back and reads again as an item does, so little else changes. Every `"id" in place` must allow null. When another item comes in hand while the view is in the pane, its place gets the new ID, and the item is read.
- **Change** `hooks/mod/items.ts`: when a `tcw` command changed an item, the item is read again if the view is on screen.
- On `r`, the list of items is read too, for the blockers' stages.
- **Change** `hooks/mod/register.tsx`: `start()` registers the command. With `progress` off it closes a pane that shows the view, as `closeOnQuestions` does.
- **Create** `hooks/mod/progress.test.ts`: what is shown and in what order, no item in hand, a document and a blocker opened and `b`, reads at opening, after a command and on `r` and at no other time, the label and the list corrected by a read, and TCW-270's rule 9 when the item cannot be read.
- **Proof:** criterion 5 without a real session, and the item's part of criterion 11.

### 8. Subagents, and the reading every 10 seconds

- **Create** `hooks/mod/agents.ts`:
    - an atom with what the mod saw of each subagent: when it started (`agent.spawn`), and the item and stage of its last command from `commands.ts`, by `agentId`;
    - the `stage-subagent` skill raises no `agent.spawn`. Its subagent has the description `/tcw:stage-subagent` in `$.agent.list()`. While exactly one such call runs, it gets that call's item, stage and time;
    - the rows: `$.agent.list()` without `completed`, `failed` and `killed`. `pending` and `running` are shown as running. What was kept of ended ones goes at each reading. A start the mod did not see is left out.
- **Create** `hooks/mod/watch.ts`: `watchView($)`, the one timer, `$.clock.every(10_000, …)`. It starts when the view comes on screen, also by `b` and after a reload. It ends when the pane closes or shows something else. Each time, it checks that the pane is the one shown (`$.ui.panes()`), and skips when the reading before has not ended. `r` waits for a reading under way and then reads.
- **Change** `hooks/mod/pane.tsx` (`ui.close` ends the timer), `progress.tsx`, `register.tsx`, `types.d.ts`, `testing.ts` and the tests.
- **Create** `hooks/mod/agents.test.ts` and `hooks/mod/watch.test.ts`, with the simulated clock.
- **Proof:** criterion 6 without a real session, and the timer's part of criterion 11.

### 9. This session's entry

The riskiest step for others, since every session shares the store. Nothing reads the entries yet.

- **Create** `hooks/mod/entries.ts`:
    - the type of an entry, its key `session:<ID>`, and a check of its shape. The fields: `project`, `folder`, `item`, `stage`, `isBlocked`, `openQuestions` (absent with `questions` off), `at`, and `goneAt`, which only a view adds. Without an item, `item` and `stage` are null. A missing, extra or wrongly typed field makes an entry unknown;
    - `writeEntry($, changed)`, where `changed` carries the values that just changed (see "Kept values"). Writes and the removal are done one after another. Each asks for the session's ID when its turn comes. Nothing the person waits for awaits one;
    - `removeEntry($, id)`, at `session.end`: it notes at once that this ID has ended, and then waits for its turn to delete. A write for an ended ID is dropped, until the person's next message, which clears the note;
    - each call to the store is tried three times, 50 milliseconds apart. The last failure is kept for the view, and forgotten at the next success.
- **Change** `hooks/mod/kept.ts`: a function that `register.tsx` can set and that gets the new list after each change of the questions. `kept.ts` does not import `entries.ts`.
- **Change** `hooks/mod/register.tsx`: write at the start, once the project's ID is known, and before each message of the person, with `notes.ts`'s test for whose message it is. At `session.end`, `removeEntry` and `endConversation` run side by side. With `progress` or `interface` off, a `session.start` listener deletes this session's own entry if there is one; with `interface` off it is the only listener without a matcher for that event.
- **Change** `hooks/mod/hand.ts`: write when the item, stage or "blocked" shown has changed.
- **Create** `hooks/mod/entries.test.ts`: exactly the fields; the marker words of criterion 10; each moment of writing, and no other; a slow write under way at `/clear` and at exit; `/clear` then `/resume` of the first conversation; `/resume` of the conversation that is open; a store that is locked once and one that always fails; another key unchanged; and nothing written with the setting off, under `claude -p` or outside a project.
- **Change** `hooks/mod/register.test.ts`: what the mod starts now holds one `tcw project config`.
- **Proof:** criterion 10, criterion 1's storage, and the parts of 9 and 12 that tests can show.

### 10. Other sessions

- **Create** `hooks/mod/others.ts`:
    - `readOthers($)`: the entries first, then `listSessions`, then rule 6's table, order and removal, for the entries of all projects. An entry is read again before its row says "ended without closing", and before it is changed or deleted. When it is gone it gives no row. When it is newer it gives a row without a state;
    - without Claude Code's list, rows without a state, the reason, and no entry changed or deleted;
    - `rowsOf(entries, sessions, now)`, a plain function, so that rule 6's table and order are tested without a session.
- **Change** `hooks/mod/watch.ts`: each reading reads the subagents and the others, and keeps the rows, the reason, the store's problem and the time in one atom.
- **Change** `hooks/mod/progress.tsx`: the third part, with "as of" and the time (`timeOf` in `texts.ts`), and the key `a`, which nothing uses yet. Choosing a row opens its item. One without an item cannot be chosen.
- **Change** `hooks/mod/testing.ts`: other sessions' entries, and an answer of `claude` that can change something in the store while it runs.
- **Create** `hooks/mod/others.test.ts`: each line of the table, the order, one ID twice, each of criterion 17's failures, each case of criterion 18 at both points where it can happen, criterion 19, and criterion 8's times with the simulated clock.
- **Change** `hooks/mod/watch.test.ts`: at most 61 calls in 10 minutes, never two at once, also beside TCW-271's call.
- **Proof:** criteria 7, 8, 11, 12, 15, 17, 18 and 19 without a real session.

### 11. Check in real sessions

With the local server that stands in for the model, and temporary `HOME` and `CLAUDE_CONFIG_DIR`. **Never a real model or the requester's own `~/.claude`.** The `claude` on the sessions' `PATH` is the version under test, and `tcw` is this checkout's. All sessions load the mod from **one** folder, because the store of a mod loaded with `--plugin-dir` belongs to that folder. Versions: 2.1.299, 2.1.325 and the newest. A fault found gets a test that fails first, then its fix, in a commit of its own.

| Criterion | What is tried                                                                                                                                                 |
| --------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| 1         | each setting off, also turned off in a running session; `claude -p`; outside a project. Read the store's file and the log of a `claude` that notes each start |
| 2, 3      | every line of both, with the plugin's real skills, in both backends' labels                                                                                   |
| 4         | the three moves that do not happen and the three that do                                                                                                      |
| 5, 13     | 80x24 and 160x50, keyboard only, in and out of fullscreen display mode; 40x12 to see that nothing breaks                                                      |
| 6         | both cases, with a subagent that ends and one that is stopped by force                                                                                        |
| 7, 15     | the seven sessions, two checkouts, another project, signal 9 with the time measured, and the background session                                               |
| 8         | an entry whose time is changed by hand to 3 days ago, then one whose `goneAt` is changed to 25 hours ago                                                      |
| 9         | `/clear`, `/exit`, a closed terminal, `/clear` and `/resume`, two terminals                                                                                   |
| 11        | 10 minutes idle with the view open and 10 closed, with a `tcw` and a `claude` that note each start                                                            |
| 12, 17    | a store's folder without write permission; each failure of `claude`, and `disableAgentView`                                                                   |
| TCW-271   | a killed session's questions offered, and `/tcw-questions back` while the view is open. These are the paths that steps 2 and 3 touched                        |

Also with step 1's VS Code, if it could be had: the view, with no label, and its row in a terminal's view.

### 12. Records

- With the `capabilities-create` skill: add `plugin/follow-work-in-progress`, and the fourth setting to `plugin/turn-the-interface-off`, whose text says "All three".
- With the `taxonomy-create` skill: the Feature `claude-code-interface` also covers the footer's label, the view, and the entry that sessions of one Claude Code folder share.
- **Proof:** `tcw validate`, and the records match `capabilities.yaml`.

### 13. Documentation Sync

The entries of `tcw work docs` that fire, through the `documentation-sync` skill:

- **Guide-Topic-Change**, `docs/guide/ai-harness.md`: a section on the label, `/tcw-progress`, what each word means and when a row goes; what an entry holds and who can read it; `claude agents --json`, when it runs, and the cases in the spec's Risks; the limits of 2.1.299 and VS Code; a row in the settings table and in the table of harnesses; and "four options" for "three".
- **Project-Setup-Change**, `docs/development/use-cases.md`: situation **S-14, one person following several sessions at once**, in the contents too, with the requirements in the spec's Use cases. Known gaps: sessions on other machines or in containers, and what step 1 found.
- **Public-API**, `README.md`: one sentence beside `/tcw-work-item`. TCW-267's plan did not expect this. TCW-271 added its own there.
- **Public-API** and **Any-Code-Change**: one file each in `docs/release-notes/upcoming/` and `docs/changelogs/upcoming/`, named by this item's folder.
- **Change** `tests/test_plugin_manifests.py`: the guide names the command, the setting, the entry's fields and `claude agents --json`.
- **Not expected to fire:** Contributor-Workflow-Change, Documentation-Layout-Change, Jira-Change, Skill-Driven-Component, Configuration-Key-Change (the setting is Claude Code's), and `examples/`.

### 14. The implement round

- Run `python scripts/run_tests.py -j 8` in the background, then `python scripts/test_mod.py`, `tcw validate`, `claude plugin validate` and `pnpm prettify:check`.
- Break each rule on purpose in a copy, one at a time, and see a test fail.
- Write `implement/round-1.md`: the results, each criterion with how it was seen, step 1's answers, what the spec and this plan got wrong, and what was not tried.

## Verification

What no test can show, and the round records as seen or not seen: step 1 and step 11. Not planned: a real model, Windows, teammates, a computer that sleeps, and a folder shared with a container.

### Every criterion and its step

| Criterion | 1           | 2        | 3     | 4           | 5     | 6     | 7      | 8      | 9     |
| --------- | ----------- | -------- | ----- | ----------- | ----- | ----- | ------ | ------ | ----- |
| Step      | 5, 7, 9, 11 | 4, 5, 11 | 5, 11 | 4, 5, 6, 11 | 7, 11 | 8, 11 | 10, 11 | 10, 11 | 9, 11 |

| Criterion | 10  | 11           | 12        | 13  | 14  | 15     | 16        | 17        | 18  | 19  |
| --------- | --- | ------------ | --------- | --- | --- | ------ | --------- | --------- | --- | --- |
| Step      | 9   | 7, 8, 10, 11 | 9, 10, 11 | 11  | 14  | 10, 11 | withdrawn | 2, 10, 11 | 10  | 10  |
