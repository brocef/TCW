# Plan — Browse work, taxonomy and capabilities, and complete skill arguments, in Claude Code

Rules 1 to 7 and criteria 1 to 16 are those of the spec. "The mod" is the code under `hooks/mod/`. An **atom** is a value the mod has Claude Code keep for the session. A **listener** is a function the mod registers with `on(...)` for an event. A **place** is something the pane can show, and the pane's **trail** is the places the person came through. The **list of items** is what `tcw work list` gave, kept by `items.ts`.

**Start from `main` after TCW-272 is merged,** in a worktree with its own virtual environment. This plan was written against the unfinished branch `tcw-272-progress` at `2fcde149e`. If a file named here has changed, read it again before the step.

Every step from 1 to 7 starts with tests that fail for the reason the step gives, and is one commit. `python scripts/test_mod.py` passes after each step that touches the mod, and `tcw` and the mod work after each.

## Settled in this plan

The spec leaves these open, or says two things that need joining.

- **A term's page also shows its parent.** Rule 5 does not list it, but rule 3 and criterion 7 say that a parent can be opened.
- **Enter in the field goes to the first entry,** as Down does. Claude Code draws a word for what Enter does beside a field that has the keyboard, so there has to be an answer.
- **Opening a term or a capability reads the list of terms when it was never read.** The page needs it for the names of terms and for the links that come in. The person has then opened one, so rule 6 holds.
- **Blockers.** The list shows a blocker that the list of items does not hold, as rule 3 says. TCW-272's footer does not count such a one as "blocked". So the list needs its own test, and does not use `holdsUp`.
- **A search narrows a tree.** A term is then indented once for each of its ancestors that is still shown. A term whose parent is of the other kind, or is not listed, stands at the margin.

## What the building changed

Found on 2026-12-23. The steps below stand as they were written; where they differ, this holds.

- **The drawing of a list is in `browse.tsx`,** not `lists.tsx`: an import of `./lists` could mean either file.
- **Only named functions may be given `$`,** by a rule of Claude Code. So `turns.ts` takes a function that does the read.
- **The field is not given back what is typed.** Each redraw with a new text replaced the letters typed since. It is given its text only when it would be empty: after Enter, and on the way back. Its key is then another one.
- **Claude Code keeps the keyboard's place in a pane by its number.** So no button may come or go before the entries. "read again" is always on the title's line, and names its key only while the key works; "whole window" stands after the entries.
- **The mod listens for `ui.focus`,** which 2.1.299 knows, to name only the keys that work where the keyboard is. Claude Code does not raise it for a move that the mod itself makes, so the mod notes those.
- **An entry's key holds its place** since implement round 2, as in `entry 2 <identifier>`. `$.ui.focus` waits only for a
  key that is not drawn yet, so after a changed list it needs a key that the old drawing did not have. The entry with the
  keyboard is in a variable of `browse.tsx`: in an atom, each press of Tab would draw the whole list again.
- **The field's key starts from the time at which the list was opened,** so that no opening shares it with an earlier one,
  also after `/reload-plugins` and `/clear`.
- **No test can answer `$.ui.scroll`.** That a letter scrolls the list to its start is seen in sessions only.
- **A long message hid the field and the entries in the box of six rows,** as when a parent is missing or there is no work
  store. Real sessions showed it. There the message is cut to one row at the top, and is whole after the entries.
- **The rules for the count, the words "links to" and a list that failed** are in the spec, with their date.

## What was tried while planning

With the spec's trial mod, changed, in simulated terminals with a stand-in for the model and for `tcw`, on 2026-12-23. This answers what the spec's notes had left open, so no step has to wait for a trial.

| Question                                                                                                 | Answer                                                                                                                                                                                                                                    |
| -------------------------------------------------------------------------------------------------------- | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Does the field work in the part of the pane that stays in place, while the entries scroll by themselves? | Yes, in 2.1.337 and 2.1.357 at 80x24, and in 2.1.357 at 160x50. Page Down scrolls from the field, Down goes to the first entry and shows it, and `$.ui.focus` finds an entry far down. Before 2.1.337 nothing is drawn, as TCW-270 found. |
| What does the list do when a letter is typed after scrolling?                                            | It stays scrolled, so the first matches are out of sight. A call of `$.ui.scroll` to the start in `onInput` corrects that.                                                                                                                |
| Beside the chat, after Escape on an entry, does `/tcw-browse` give the field the keyboard again?         | Yes, in 2.1.357 at 160x50 and in the box of 2.1.299.                                                                                                                                                                                      |
| Are the atoms empty when an argument is typed right after `/clear`?                                      | Yes in 2.1.337 and 2.1.357, while the mod's variables stay. So the list must come from the atom, and `readItemsIfNone` starts the read.                                                                                                   |
| Escape on the rows, and a slow list, in 2.1.325                                                          | As in the other versions.                                                                                                                                                                                                                 |
| What else changes when `tcw` lists the links?                                                            | In a throwaway copy, the whole suite had one failure that came from it: the test that compares a whole record.                                                                                                                            |

**Still not tried:** the desktop app and VS Code (step 8), the skills for planning, driving and autonomous work (step 8), and Windows, which stays untried.

## What the builder must know of Claude Code

- **Two listeners without a matcher for one event stop the whole mod,** and so does an event 2.1.299 does not know. This item adds one listener without a matcher, `prompt.autocomplete`, and one matched on `tcw-browse` for `command.run`. Do not listen for `ui.key`.
- **A drawing may not change an atom.** A press, a letter typed or a command may.
- **`$.ui.focus` waits for an element that is not drawn yet,** for a short time. It answers `{ deny }` when it cannot, which is no fault: the person presses Tab.
- **`overflowY`** may be used only where `isFixed` in `pane.tsx` is true.

## Steps

### 1. `tcw` lists the links of terms

- **Change** `tcw/tree_scope.py`: `term_record` ends with `vocabulary` and `relatesTo`, after `labels`. `term_detail` no longer adds them itself, so its output keeps its keys and their order. `RECORDS` gives the same record to `list`, to `search` and to the lists of `tcw serve`, so nothing else changes. The schema number stays 2.
- **Change** `tests/test_taxonomy_cli_contract.py`, the failing tests first:
    - `test_list_and_search_print_one_path_per_line` compares a whole record. It gets `"vocabulary": []` and `"relatesTo": []`;
    - a new test gives a Feature a vocabulary and a term a `relatesTo` (`write_state`, as the test for `rm` does), and compares `list --json` and `search --json` with `show --json`;
    - the output without `--json` stays one identifier for each line.
- **Change** `tests/test_scope_trees.py`, with `build_family`. The projects are separate repositories. `shared` gets a Feature that links to its `invoice`, and a term nested under `invoice`. `desktop` gets its own `invoice`. For each `--scope`, of `list` and of `search`, every record's two fields equal those of `show --json <full identifier>`. Under `up` in `desktop`, `invoice` is listed once, as `desktop`'s, while the link and the parent still name `shared.taxonomy/invoice`. This is the shape that step 5 reads.
- **Change** `tests/serve/test_scope.py`: a test for terms like `test_ac33_the_capability_list_holds_the_cli_records_in_order`. Each term of `GET /api/taxonomy` holds the whole record of the CLI, links included, and still has `relates_to`, which the web app reads. The web app does not change.
- **Change the documentation of this output:** in `docs/guide/cli.md`, "Object Keys", a term also carries `vocabulary` and `relatesTo`, the full identifiers of the terms it links to. In `skills/taxonomy/SKILL.md`, the sentence that lists the keys of a record. `docs/guide/web-viewer.md` says that a list has the CLI's keys, and stays true.
- **Proof:** these tests, then `tests/serve`, `tests/test_examples.py` and `tests/test_taxonomy_labels.py`. Criterion 6, and the `tcw` part of 7.

### 2. Prepare the shared parts

Nothing a person sees changes.

- **Change** `hooks/mod/types.d.ts`, `tcw.ts` and `items.ts`: `ListedItem` gains `priority` and `tags`. `blockedBy` is there from TCW-272 and is the one field for blockers, so `/tcw-browse`, the suggestions, the footer and the view share one list of items. `correctItem` copies the two new fields too, and the atom's shape becomes `items-3`. Export `pathOf`.
- **Create** `hooks/mod/turns.ts`, with the rule that `items.ts` holds now: reads run one after another, and all who ask during one share the one that follows it. **Change** `items.ts` to use it.
- **Change** `hooks/mod/tcw.ts`: an answer that failed carries the exit code, when there was one.
- **Change** `hooks/mod/types.d.ts` and `reading.ts`: the new places.

    ```ts
    | { kind: "list"; of: "work" | "taxonomy" | "capabilities"; find: string; opened: string | null }
    | { kind: "term"; ref: string }
    | { kind: "capability"; ref: string }
    ```

    - **How they are kept apart from work items:** `idOf` takes every place with an `id` for a work item. These places never have an `id`. `ref` is a term's or a capability's full identifier. So `copyOf`, `settled`, `turnViewTo` and the reading of items pass over them as they are.
    - `at()` keeps "reading…" and the problem when both places belong to the same item. Two places without an `id` would count as the same. A new `subjectOf(place)` names what a place shows (the item, the list, the term), and `at()` compares that.
    - `readPlace` and `readAgain` decide by the kind of place. Today `readAgain` reads the list of items for every place without an `id`, which would be wrong for terms.
    - A list's `find` and `opened` are in the trail. So `b` brings both back, and a new `/tcw-browse` starts without them.

- **Create** `hooks/mod/tools.tsx`: the pane's shared buttons (`b`, `r`, `w`, `n`, `p`) and the sentence for a pane without the keyboard, taken out of `pane.tsx` unchanged. The new drawings use them, and `pane.tsx` only gets one branch for each new kind of place.
- **Change** `hooks/mod/testing.ts` and `testing-view.ts`:
    - the stand-in for `tcw` tells `work list` from `taxonomy list`. Several helpers look only at the second word;
    - `forget` can empty the new atoms of step 5;
    - helpers that type in a field (`ui.input` with `kind: "change"`) and that note each `$.ui.focus` and `$.ui.scroll`.
- **Tests first:** `items.test.ts` (the two fields, also after an item was read alone), a new `turns.test.ts`, and in `pane.test.ts` a place that follows one of another subject and keeps neither its problem nor "reading…". `mentions.test.ts` builds an item by hand and needs the fields.
- **Proof:** all other tests pass with no more change than the new fields.

### 3. What a list holds

- **Create** `hooks/mod/lists.ts`, which calls nothing of Claude Code's. Its main function takes the kind of list, its data and the text of **Find**. It answers the groups, each with a title, its whole number of entries, and its entries. It also answers how many match, how many there are, how many are not drawn, and how many finished items were left out. An entry has its lines uncut, its depth, and the place it opens.
    - _Work:_ groups in the order of `STAGES` in `commands.ts`, and an unknown stage last under its own name. In a group: highest, high, medium, low, lowest, then none. Equal ones keep `tcw`'s order. The second line follows rule 3, with the blockers that are not finished or not listed. Finished items (`isFinished`) are left out while nothing is typed.
    - _The search:_ every word typed must be in the entry's lines, its group's title or its identifier, in capitals or not. It looks at the uncut lines.
    - _The limit:_ 100 entries over all groups.
- **Create** `hooks/mod/lists.test.ts` for the work list: the order of stages and of priorities; criterion 2's item with its two tags and two blockers; a blocker of another project; an item without a key; a word of a completed item's title; `review skills`; every item finished; and 1,000 items of which 400 match.
- **Create** `tests/test_mod_stages.py`: it reads `STAGES` from `commands.ts` and the priorities from `lists.ts`, and compares both with `STAGES` and `PRIORITIES` in `tcw/work/model.py`. It also checks that the stages with instructions are all but the two finished ones, which step 6 relies on. If TCW-272 has such a test by then, extend that one.
- **Proof:** rules 3 and 4 for work, criterion 16, and the counting in 9.

### 4. `/tcw-browse`, with the work list

- **Create** `hooks/mod/lists.tsx`, which draws a list. In the order drawn, which is also the order of Tab:
    1. the title with "20 of 224 · read at 11:20" and "reading…", then the problem;
    2. the shared buttons, and one line that names the keys: Down, Tab, Enter, Page Up and Page Down, Escape;
    3. **Find**, with the key `find` and `autoFocus`. No button may stand between it and the first entry;
    4. the groups. An entry is a plain button. Its lines are cut at the pane's `bodyColumns` less the three that `progress.tsx` already keeps free, and at 300 characters;
    5. "300 more: type a word", then "204 finished: type a word to find them".

    With `isFixed`, 1 to 3 stay in place. In the box above the prompt, which has six rows in older versions, 2 is drawn after 5, so that entries are in sight.

- **What the keys do:**
    - a letter typed puts the text in the place's `find` and scrolls to the start;
    - Enter on an entry keeps its key in `opened`, then opens it with `goTo`;
    - `b` to a list with `opened` calls `$.ui.focus` for that key, and does **not** call `scrollToTop`, which every other move does.
- **Change** `hooks/mod/pane.tsx` and `register.tsx`: the command `tcw-browse`, registered in `start()` with `immediate: true` and the hint `[work]`. It opens the work list, reads it again (`refreshItems`), and does not wait for that. Another word opens nothing and names what there is. **Change** `texts.ts` for the title.
- **Change** `hooks/mod/register.test.ts`: `/tcw-browse` is among the commands registered, and the programs started are the same as before.
- **Create** `hooks/mod/browse.test.ts`: criterion 2; criterion 3 up to Escape; TCW-270's page of an item, opened from the list; 100 drawn and "300 more"; `tcw` failing with and without a last list; a slow `tcw`; no item at all, and `tcw` failing for a project without a work store; no `tcw` in 10 minutes of the simulated clock; and `interface` off, `claude -p` and outside a project.
- **Proof:** rules 1, 2, 4 and 6 for work; the parts of criteria 1, 2, 3, 8, 9, 10 and 11 that tests can show.

### 5. Terms and capabilities

- **Change** `hooks/mod/tcw.ts`, and **create** `hooks/mod/records.ts`:
    - an atom for each of the two lists, with its rows, the time, the problem and the ID of the active project, which `tcw` gives in `projects` with the relation `current`. A third atom holds the last 20 terms and capabilities read, as the pane does for items;
    - a list is read with `--scope up`. On exit code 7 the plain command follows. Its rows are kept with the time, beside the first command's message. Any other failure keeps the last rows;
    - one entry is read with `tcw taxonomy show --json -- <full identifier>`, or the same for `capabilities`. This needs no `--scope`, and also works for the project's own when a parent is missing (tried);
    - missing links, as from an older `tcw`, count as none.
- **Change** `hooks/mod/lists.ts`:
    - **links and parents of overridden terms:** one function, `termAt(list, id)`, finds a term by its **path**, the part after `.taxonomy/`. Never compare whole identifiers of terms. It gives a link's name, an entry's indent, the incoming links and what a press opens. Two links to one path are one. A link to a term that is not listed shows the last part of its path, and opens by its own identifier;
    - _terms:_ "Vocabulary", then "Features". A term is followed by its children, wherever `tcw` lists them. Each term appears once, also if parents form a circle;
    - _capabilities:_ grouped by the first part of the path, in the order each part first appears, with inherited ones in the same group. The status comes first, padded, or "no status";
    - "from" and the owner, when the owner is known not to be the active project.
- **Create** `hooks/mod/record.tsx`, the page of a term or a capability:
    - a term: name; kind, owner and time; labels; **Parent**, **Links to** and **Linked from**, whose entries open; then the description, in parts if it is long (`partsOf`);
    - a capability: name; status, owner and time; its fields, where **Feature** and each **Subject** open; then its text;
    - while it is read, or when that failed, what the list knows of it, under `tcw`'s message.
- **Change** `pane.tsx`, `reading.ts` and `lists.tsx`: `/tcw-browse` takes the three words, and its hint names them. A wrong word is answered with the three. An empty list, and a work list that failed, name the other two commands.
- **Tests:** extend `lists.test.ts` and `browse.test.ts`, and create `records.test.ts`: criterion 4 with `b` twice; 5, with `partial`; 7 with the JSON that step 1's test showed, and with exit code 7; 8, 10 and 11 for these two lists; a circle of parents; a link to a term not listed; an older `tcw`; a late answer after the person went elsewhere; and no `tcw` for either list before it is opened.
- **Proof:** rules 3, 5 and 6; criteria 4, 5, 7, 8, 10 and 11, and the last sentence of 14, without a real session.

### 6. Suggestions

- **Create** `hooks/mod/suggest.ts`:
    - `suggestionsFor(text, start, token, list)`, which calls nothing of Claude Code's. It reads the command and the words before `start`, and looks both up in rule 7's table, written as data. A first word that is no stage of the command gives nothing after it. After `inbox` nothing comes, after `postmortem` only completed items, and after any other stage only unfinished ones. For `extras-autonomous-work` every word before must be an item by `itemNamed`;
    - an item matches as rule 7 says. The key's number is what follows its last `-`. A word already typed in full is left out: an item's key or path, a stage or a list;
    - a row for an item writes the key, or `pathOf` without one. Its label is the key or the folder's name. Its description is "stage · title", cut at 60 characters. At most 30 rows are given. A row for a stage writes it with a space;
    - `suggestArguments(on)`, the one listener for `prompt.autocomplete`. It gives the rows of `next(e)` first, then its own.
- **When typing begins after `/clear`:** on any argument of a command that takes items, also while the stage is typed, the listener calls `readItemsIfNone` and does not wait for the read. It reads the list from the atom each time, never from a variable, since variables outlive `/clear`. A failed read is not repeated for each letter: `readItemsIfNone` already refuses that.
- **Change** `hooks/mod/register.tsx`: `suggestArguments(on)`, after the check of `interface`. It does nothing while `isActive()` is false.
- **Create** `hooks/mod/suggest.test.ts`: a table with each row of rule 7 and each sentence of criterion 13; both backends' names; the slow list and `forget("items")` of criterion 14; 30 letters after a failed read, which start `tcw` no more; and another command, left as it was.
- **Proof:** rule 7; criteria 13 and 14, and 12 without a real session.

### 7. The combined change

- Read the whole difference to `main` once, for what the steps left behind.
- `python scripts/test_mod.py` refuses a mod that calls `$.prompt.submit`, `$.prompt.fill` or `$.session.send`. It must pass with its list of refused calls unchanged.
- **Proof:** criterion 15's tests.

### 8. Check in real sessions

In simulated terminals, with a local server that stands in for the model, and temporary `HOME` and `CLAUDE_CONFIG_DIR`. **Never a real model or the requester's own `~/.claude`.** The driver is `drv.py` and `base.py` in the folder of the spec's trial. If that is gone, write one: a pseudo-terminal, a screen emulator such as `pyte`, and an HTTP server that answers as the model. The programs are the npm packages `@anthropic-ai/claude-code-<system>`. The mod is loaded with `--plugin-dir` from a copy of this checkout, with its real skills. Versions: 2.1.299, 2.1.325 and the newest. A fault found gets a test that fails first, then its fix, in a commit of its own.

`tcw` is this checkout's, in throwaway projects on files, among them two repositories of which one inherits from the other. For the Jira cases, a stand-in prints lists saved from this repository.

| Criterion | What is tried                                                                                                                                                                                                                               |
| --------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| 1         | `interface` off, `claude -p`, and outside a project, with a `tcw` that notes each start                                                                                                                                                     |
| 2 to 5    | 80x24 and 160x50, keyboard only, with this repository's real lists; in 2.1.299 also the box of six rows                                                                                                                                     |
| 7, 8      | the two repositories, then with the parent moved away; a project without items; one without a work store. `tcw` looks in the folders beside a project, so move the parent far off                                                           |
| 9         | 1,000 items, 400 matching: the time from a letter to its drawing, at 160x50                                                                                                                                                                 |
| 10, 14    | a `tcw` that fails, and one that takes 20 seconds; an argument typed at once after the start and after `/clear`                                                                                                                             |
| 11        | 10 minutes idle with each list open, with a `tcw` that notes each start; then `r`                                                                                                                                                           |
| 12, 13    | each command of rule 7 with the real skills, Tab, Down and Enter, Escape, and Enter with none chosen: the stand-in for the model got nothing, or exactly the text typed. A nested item on files, whose written path goes to `tcw work show` |
| 15        | TCW-270's criteria 4, 6 and 15 again; `/tcw-questions` and `/tcw-progress`, since step 2 moved their buttons                                                                                                                                |

**Waits for Brian:** the desktop app and VS Code open windows. Ask the lead session first. Without a yes, the round and the guide say that both were not tried. With one: the three lists, the field, `b`, and suggestions, once in each.

### 9. Records

- With the `capabilities-create` skill: add `plugin/browse-records-inside-claude-code` and `plugin/complete-skill-arguments`. In `taxonomy/browse-the-term-forest`, `--json` also gives each entry's `vocabulary` and `relatesTo`.
- With the `taxonomy-create` skill: the Feature `claude-code-interface` also covers lists of work items, terms and capabilities, and suggestions. It links to the terms for a taxonomy term and a capability.
- **Proof:** `tcw validate`, and the records match `capabilities.yaml`.

### 10. Documentation Sync

The entries of `tcw work docs` that fire, through the `documentation-sync` skill:

- **Guide-Topic-Change**, `docs/guide/ai-harness.md`: a section on `/tcw-browse` and the suggestions, in the contents too. It gives the keys, what each command suggests, that nothing is suggested before the first letter, when the lists are read, and the small box of versions before 2.1.334. Also a row in the table of harnesses. `docs/guide/cli.md` was done in step 1.
- **Skill-Driven-Component**, `skills/taxonomy/SKILL.md`: done in step 1.
- **Public-API**, `README.md`: the sentence about `/tcw-work-item` also names `/tcw-browse`. TCW-267's plan did not expect this, but its other children added theirs there.
- **Public-API** and **Any-Code-Change**: one file each in `docs/release-notes/upcoming/` and `docs/changelogs/upcoming/`, named by this item's folder. The changelog names the two fields in `tcw taxonomy list --json` and `search --json`, and in `GET /api/taxonomy`.
- **Change** `.claude-plugin/plugin.json`: the description of `interface` names only `/tcw-work-item`, and gets `/tcw-browse` and the suggestions.
- **Change** `tests/test_plugin_manifests.py`: the guide and that description name `/tcw-browse`, and the guide names every command of rule 7.
- **Not expected to fire:** Contributor-Workflow-Change, Documentation-Layout-Change, Jira-Change, Configuration-Key-Change, Project-Setup-Change (the spec adds no setup) and `examples/`.

### 11. The implement round

- Run `python scripts/run_tests.py -j 8` in the background, then `python scripts/test_mod.py`, `tcw validate`, `claude plugin validate` and `pnpm prettify:check`.
- Break each rule on purpose in a copy, one at a time, and see a test fail.
- Write `implement/round-1.md`: the results, each criterion with how it was seen, what the spec and this plan got wrong, and what was not tried.

## Verification

What no test can show, and the round records as seen or not seen: step 8. Not planned: a real model, and Windows.

### Every criterion and its step

| Criterion | 1       | 2       | 3       | 4    | 5    | 6   | 7       | 8       |
| --------- | ------- | ------- | ------- | ---- | ---- | --- | ------- | ------- |
| Step      | 4, 6, 8 | 3, 4, 8 | 3, 4, 8 | 5, 8 | 5, 8 | 1   | 1, 5, 8 | 4, 5, 8 |

| Criterion | 9       | 10      | 11      | 12   | 13   | 14      | 15   | 16  |
| --------- | ------- | ------- | ------- | ---- | ---- | ------- | ---- | --- |
| Step      | 3, 4, 8 | 4, 5, 8 | 4, 5, 8 | 6, 8 | 6, 8 | 5, 6, 8 | 7, 8 | 3   |
