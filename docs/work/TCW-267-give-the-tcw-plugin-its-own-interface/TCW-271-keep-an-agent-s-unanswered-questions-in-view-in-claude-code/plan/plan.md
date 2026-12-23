# Plan — Keep an agent's unanswered questions in view in Claude Code

Rules 1 to 11 and criteria 1 to 26 are those of the spec. **Step 18 was added 2026-12-23,** when
the requester decided that crashed sessions are offered too. **Steps 13 to 17 were added
2026-12-22,** for the question file and bringing questions back (rules 10 and 11), after the
requester approved a prototype. Steps 1 to 12 were done by then. "The mod" is the code under
`hooks/mod/`, begun by TCW-270. A **hook** is a function the mod gives Claude Code to run at
an event. An **atom** is a value the mod has Claude Code keep for the session.

Every step starts with tests that fail, ends with all tests passing, and is one commit.
`python scripts/test_mod.py` runs after each of steps 2 to 7. Steps 2 to 4 give a list that
works by itself. Step 5 (compaction) and step 7 (the pane) depend on them, and not on each
other.

## Where the spec needs a decision or a correction

1. **Closing as assumed can break the size limit.** Rule 8 refuses a new _question_ past
   90,000 characters, but an assumption adds up to 500. With 36 or more open questions that
   have full backgrounds, closing them all as assumed can pass Claude Code's own limit of
   100,000, and the write would fail. _Planned:_ closing as assumed is refused by the same
   rule. Closing as answered or withdrawn is never refused.
2. **At 40 columns the strip's first row cannot hold everything rule 6 puts there.** The
   strip has 35 columns there. _Planned order:_ both counts, the command, then how many are
   not shown, as in "12 open, 0 assumed · /tcw-questions · 7 not shown". The end is cut
   first.
3. **Which messages are the person's.** Claude Code marks a message typed in the terminal
   `composer`, one from a phone `bridge`, and one that comes through its SDK `sdk`. The
   desktop app and VS Code may use the last. TCW-270 counts all three as the person's.
   _Planned:_ the same here. Under `claude -p`, which also uses `sdk`, the mod does not start.
   The desktop app and VS Code stay untested.
4. **Criterion 15's length is a test of the mod's own (M), not a pytest test (P).** Only the
   mod's tests see the text that is really registered. The guide says "at most 4,500
   characters", which that test enforces, so the two cannot drift apart. Pytest checks the
   guide and the setting's description.
5. **A limit the spec does not name.** Claude Code's documentation says that a message a mod
   adds after `/compact` is lost if Claude Code is closed before the next message. The list
   itself is kept, and the note of rule 5 still names the numbers. _Planned:_ one sentence in
   the guide.
6. **An addition.** The section is left out when the model is not offered `ask_questions`,
   because of a deny rule or an agent chosen with its own `tools:` line. It would otherwise
   tell the model to use a tool it does not have.

None makes the spec impossible. Once agreed, 1 to 4 and 6 are corrected in the spec in the
commit that opens step 1.

## Steps

### 1. Check what each Claude Code version does

No file in the repository changes, apart from the spec's corrections. A throwaway mod and a
copy of the session driver, both outside the repository, run against a stand-in for the
model in Claude Code 2.1.299, 2.1.325 and the newest. They answer, for each version:

- `$.tool.register` with `isDeferred: false`, a call answered at `tool.call`, and
  `$.agent.list()` giving a subagent's name and description;
- `prompt.compose`: whether `tools` and the trait `teammate` are there;
- `prompt.submit`: whether `context` reaches the model, idle and in the middle of a turn;
- `$.store`: `get` and `set`. The call's `isVersioned` option is not in the program of
  2.1.299 or 2.1.325, so the mod does without it;
- `session.compact` and `$.session.append`;
- `ui.render` for `AbovePrompt`: `maxRows`, `bodyColumns` and the window's height;
- whether a hook on `ui.close` hears the person close the pane.

**Proof:** a table of the answers, for the implement round. Where 2.1.299 lacks something,
the mod does without it there. What is missing beyond what rule 8 already says is reported
before step 2.

### 2. The list and its numbers

- **Create** `hooks/mod/numbers.ts`: put numbers in order, and find the numbers a text names
  (rule 5's first point).
- **Create** `hooks/mod/questions.ts`: the list as plain data, with functions that add
  questions to a group, close them, find those a text names, and cut texts to rule 8's
  limits. They call nothing of Claude Code's.
    - Two numbers never collide, since each group has one count that only rises.
    - Each closed question gets a place in the order of closing. All but the last 20 keep
      only number and state.
    - Line breaks in a question become spaces, and control characters, which Claude Code
      refuses to draw, are taken out.
    - Closing a question that is already answered or withdrawn changes nothing, and the
      answer says so. In one call, the closings that are right are done and the others are
      refused, each with its reason.
- **Change** `hooks/mod/types.d.ts`: the types of a question, a group and the list.
- **Create** `hooks/mod/numbers.test.ts` and `hooks/mod/questions.test.ts`.
- **Proof:** criteria 6 and 12, the table of texts in criterion 5, and criterion 3 without a
  session: earlier numbers unchanged, and the new one unused, also when the list is older than
  the counts.

### 3. The two tools and the setting

- **Create** `hooks/mod/guidance.ts`: every text the model reads, namely both tools'
  descriptions and input schemas, and the section. One file, so that the wording can be read
  and changed in one place.
- **Create** `hooks/mod/asking.ts`:
    - the atom `questions`, kept with the conversation (`lasts: "transcript"`);
    - the highest counts in `$.store`, under the session's ID, looked up at each question. A
      copy stays in memory under the same ID, for when the store fails. Writes follow one
      another, so that an older count cannot replace a newer one;
    - both tools, registered when the mod starts and answered at `tool.call`. If registering
      fails, the rest of the mod still starts;
    - who asked: `asked_by`, or else the agent's name, or else its description;
    - the `prompt.compose` hook, which adds the section at the end. It is left out for a
      teammate, and where `ask_questions` is not offered.
- **Change** `hooks/mod/register.tsx`: all of this only with `questions` on.
- **Change** `.claude-plugin/plugin.json`: the setting `questions`, titled "Questions list",
  on by default. Its description names both tools, the section and the hidden note.
- **Change** `hooks/mod/testing.ts` and `hooks/mod/register.test.ts`: stand-ins for the tools
  and the store, and what is registered with each setting off, without a screen and outside a
  project.
- **Create** `hooks/mod/asking.test.ts` and `hooks/mod/guidance.test.ts`. The second holds the
  total length to 4,500 characters, and looks for each of rule 4's points in the section or
  the descriptions, and for the three a subagent needs in the descriptions alone.
- **Change** `tests/test_plugin_manifests.py`: the third setting and what its description
  names, and that nothing under `skills/` or `tcw/` names either tool.
- **Proof:** criteria 1, 4 and 15 in part, criterion 3 with a store and with one that fails,
  and criterion 14.

### 4. The note with the person's messages

- **Create** `hooks/mod/notes.ts`: the `prompt.submit` hook of rule 5, and, in
  `hooks/mod/guidance.ts`, the note's words.
- **Create** `hooks/mod/notes.test.ts`: numbers of open, assumed, closed and emptied
  questions, and of a group; no number; nothing open; a message sent during a turn; one from
  a program; and that the list is unchanged afterwards.
- **Proof:** criterion 5.

### 5. After compaction

- **Change** `hooks/mod/notes.ts`: the `session.compact` hook of rule 8. It adds one message
  after a compaction that took place in the main conversation. It adds none for a subagent's
  compaction, one done ahead of time, one that was skipped, or with nothing open or assumed.
- **Change** `hooks/mod/notes.test.ts`: each of those cases.
- **Proof:** the part of criterion 10 that unit tests can show.

### 6. The strip above the prompt

- **Create** `hooks/mod/strip.tsx`: rule 6, with the number of rows worked out by a function
  of its own from the rows allowed and the window's height. It draws nothing while one of
  Claude Code's surveys holds the place.
- **Create** `hooks/mod/strip.test.ts`: criterion 7's sizes, both kinds of display mode, the
  order, "assumed", the asker, the count not shown, and no rows with nothing to show.
- **Proof:** criterion 7, and criterion 4's names.

### 7. The command and the pane

- **Change** `hooks/mod/types.d.ts` and `hooks/mod/reading.ts`: a new place, `questions`, in
  the pane that TCW-270 built.
- **Change** `hooks/mod/texts.ts`: the list as one Markdown text, open questions first and
  then the assumed ones, each background with any open code block closed. A long list is cut
  into parts as a long document is.
- **Change** `hooks/mod/pane.tsx`: register `/tcw-questions`, and only with the setting on.
  Above the text stand links to the items the questions name and TCW knows, as an item's
  documents stand above its request. `r` is not offered here, as there is nothing to read
  again.
- **Change** `hooks/mod/strip.tsx`: draw nothing while the pane beside the chat shows the
  list, and draw again when the pane closes or goes to another place.
- **Change** `hooks/mod/pane.test.ts`, `hooks/mod/strip.test.ts` and
  `hooks/mod/register.test.ts`.
- **Proof:** criterion 8, and the pane's part of criterion 6.

### 8. The script for the measurement

- **Create** `evals/prose_questions.py`: for each session file named, print in order the
  person's messages, the agent's replies without their code blocks, the calls to both tools
  and the dialogs. A session's subagents have files of their own in a folder beside it. The
  script reads those too, and marks what comes from them, since a question a subagent lists
  counts as listed.
- **Create** `tests/test_prose_questions.py`, with a small made-up session.
- **Not done here:** the measurement itself, criterion 16. The lead session does it.

### 9. Check in real sessions

With a stand-in for the model, in 2.1.299, 2.1.325 and the newest, from the scripts of the
trial. A fault found gets a test that fails first, then its fix, in a commit of its own.

| Criterion | What is tried, and where                                                                                                                |
| --------- | --------------------------------------------------------------------------------------------------------------------------------------- |
| 1         | what a request to the model holds, with each setting off, under `claude -p` and outside a project                                       |
| 2         | both tools in three permission modes, with an "ask" rule and with a deny rule                                                           |
| 3, 9      | resuming both ways, compaction, going back, going back and restarting, `/clear`                                                         |
| 4         | two subagents at once with the main agent, one agent without the tools, and a teammate                                                  |
| 5         | the note, idle and while Claude is working                                                                                              |
| 7, 8      | 80x24, 160x50 and 40x12, in and out of fullscreen display mode, by keyboard; the strip coming back after the pane closes                |
| 10        | `/compact`, and a compaction in the middle of a turn                                                                                    |
| 11        | asking, the strip, the note, the pane and `/tcw-work-item` in 2.1.299 and 2.1.325, and the first version that does each of rule 8's two |
| 13        | how often the list is written to the session file                                                                                       |

To find the versions criterion 11 asks for, the older programs already on this machine are
tried, from 2.1.299 to 2.1.337. If the first version falls between two of them, the guide
names the later one.

### 10. Records

- With the `taxonomy-create` skill: add the term `open-question`, and link the Feature
  `claude-code-interface` to it. Its description now also names the questions, the strip, the
  tools, and what is added to Claude's instructions.
- With the `capabilities-create` skill: add `plugin/keep-open-questions-in-view`, and add the
  third setting to `plugin/turn-the-interface-off`.
- **Proof:** `tcw validate`, and the records match `capabilities.yaml`.

### 11. Documentation Sync

The entries of `tcw work docs` that fire, through the `documentation-sync` skill:

- **Guide-Topic-Change**, `docs/guide/ai-harness.md`: the list, `/tcw-questions`, answering by
  number, the third setting, and a row in the table of harnesses. It states openly the two
  tools, the section, the hidden note and the characters they take, and that a person's own
  hooks and "ask" rules do not see the calls. It gives the limits of 2.1.299 and the sentence
  of point 5 above, and says "three options" where it now says two are not yet set.
- **Public-API**, `README.md`: one sentence beside `/tcw-work-item`.
- **Contributor-Workflow-Change**, `CONTRIBUTING.md`: `evals/prose_questions.py`, under
  measuring the skill layer.
- **Public-API** and **Any-Code-Change**: one file each in `docs/release-notes/upcoming/` and
  `docs/changelogs/upcoming/`, named
  `TCW-271-keep-an-agent-s-unanswered-questions-in-view-in-claude-code.md`.
- **Change** `tests/test_plugin_manifests.py`: the guide names what criterion 15 asks for.
- **Not expected to fire:** Skill-Driven-Component, since no skill may name the tools
  (criterion 14); Configuration-Key-Change, since no TCW key changes; Jira-Change;
  Documentation-Layout-Change; Project-Setup-Change; and `examples/`.

### 12. The implement round

- Run the whole Python suite in the background with `python scripts/run_tests.py -j 8`, then
  `python scripts/test_mod.py`, `tcw validate` and `pnpm prettify:check`. Run the new Python
  tests on 3.11 as well, if it is installed.
- Write `implement/round-1.md`: the results, each criterion with how it was seen, step 1's
  table, what the spec and this plan got wrong, and that criterion 16 is open. The item stays
  at implement.

### 13. Joining a list from another conversation

- **Change** `hooks/mod/questions.ts`: a function that puts the waiting questions of one list into
  another. Into one that never gave a number they keep theirs, with the counts of their list.
  Otherwise each old number goes after the number of one new group. It marks which ones the agent
  has not been told, and from which session they came. Rule 8's size limit holds.
- **Change** `hooks/mod/types.d.ts`: when the list last changed, what the agent has not been told,
  and the session questions came from.
- **Change** `hooks/mod/questions.test.ts`.
- **Proof:** criterion 20 without a session.

### 14. The question file

- **Create** `hooks/mod/saved.ts`: the folder, reading and checking a file, writing it, which list
  to use on resuming, marking the end, and removing old files. All work on files is done one after
  another. What the mod knows of the conversation is an atom, not a variable: Claude Code empties it
  at `/clear` and `/resume`, which is how the mod notices another conversation, and keeps it when it
  loads the mod again.
- **Create** `hooks/mod/kept.ts`, out of `hooks/mod/asking.ts`: the list and the counts. One function changes the list, gives it the time, and has the
  file written before a tool answers.
- **Change** `hooks/mod/notes.ts`: before a person's message, the file is brought up to date.
- **Change** `hooks/mod/register.tsx`: one listener for the end of a session, which was in
  `hooks/mod/picker.tsx`, also serves the file, since a mod may have one. Rows of the conversation
  need no listener: the strip's drawing, a message and a tool's call are enough.
- **Change** `hooks/mod/strip.tsx`: drawing in another conversation than the last starts a timer that
  reads its file.
- **Change** `hooks/mod/register.tsx`: read the file at the start, and remove old files, that also
  with `questions` off.
- **Change** `hooks/mod/testing.ts`: a stand-in for the folder, which can fail, and one without a way
  to delete.
- **Create** `hooks/mod/saved.test.ts`.
- **Proof:** the parts of criteria 17, 18 and 21 to 24 that tests can show.

### 15. The row and the command

- **Change** `hooks/mod/saved.ts`: find the last session's questions, and bring them back.
- **Change** `hooks/mod/strip.tsx`, `hooks/mod/pane.tsx` and `hooks/mod/guidance.ts`: the row, the
  command's word `back`, and the note's words.
- **Change** `hooks/mod/strip.test.ts`, `hooks/mod/notes.test.ts` and `hooks/mod/saved.test.ts`.
- **Proof:** the parts of criteria 19 and 20 that tests can show.

### 16. Check in real sessions

With the stand-in for the model, in 2.1.299, 2.1.325 and the newest: criteria 17 to 19, 20's note, 21
and 22 in the newest, a folder that fails, an old file, and resuming outside fullscreen display mode.
Criteria 3, 7, 9 and 13 are tried again, since the code they rest on changed.

### 17. Records, documentation and the round

- The setting's description, and `tests/test_plugin_manifests.py` for criterion 25.
- `docs/guide/ai-harness.md`: where the files are, what they hold, when they go, how to stop it, and
  bringing questions back. The limits for older versions and for a reply that was cut off change.
- The capabilities `plugin/keep-open-questions-in-view` and `plugin/turn-the-interface-off`, the
  Vocabulary term `open-question`, whose numbers may now be brought into another session, and the
  Feature `claude-code-interface`, which now also keeps files.
- `README.md` if its sentence became untrue, and this item's release notes and changelog.
- The whole suite, `scripts/test_mod.py`, `tcw validate`, and `implement/round-1.md`.

### 18. Sessions that crashed or were killed

- **Create** `hooks/mod/sessions.ts`: ask `claude agents --json` which sessions are open, or say that it
  cannot be told.
- **Change** `hooks/mod/saved.ts`: a session is over when that list lacks it, and by its file where there is
  no list. The files are read before, and nothing else waits for the answer. The file is written with each
  message, so that its date says when the session was last used.
- **Change** `hooks/mod/testing.ts` and `hooks/mod/saved.test.ts`: a stand-in for `claude`.
- **Change** the guide, the capability, this item's release notes and changelog, and
  `tests/test_plugin_manifests.py`.
- **Proof:** criterion 26 in tests and in real sessions, and every earlier real session once more.

## Verification

What no test can show, and is recorded in the round as seen or not seen:

- everything in step 9's table, and step 16;
- not planned: a real model, the desktop app, VS Code, Windows, and teammates in terminal
  windows of their own.

### Every criterion and its step

| Criterion | 1    | 2   | 3       | 4       | 5    | 6    | 7    | 8    | 9   | 10   | 11    | 12  | 13  | 14  | 15    | 16           |
| --------- | ---- | --- | ------- | ------- | ---- | ---- | ---- | ---- | --- | ---- | ----- | --- | --- | --- | ----- | ------------ |
| Step      | 3, 9 | 9   | 2, 3, 9 | 3, 6, 9 | 4, 9 | 2, 7 | 6, 9 | 7, 9 | 9   | 5, 9 | 9, 11 | 2   | 9   | 3   | 3, 11 | 8, then lead |

| Criterion | 17     | 18     | 19             | 20         | 21     | 22         | 23     | 24     | 25  | 26  |
| --------- | ------ | ------ | -------------- | ---------- | ------ | ---------- | ------ | ------ | --- | --- |
| Step      | 14, 16 | 14, 16 | 14, 15, 16, 18 | 13, 15, 16 | 14, 16 | 14, 16, 18 | 14, 16 | 14, 16 | 17  | 18  |
