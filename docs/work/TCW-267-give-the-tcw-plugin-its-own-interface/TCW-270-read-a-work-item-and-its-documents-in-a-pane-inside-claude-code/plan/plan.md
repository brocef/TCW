# Plan — Read a work item and its documents in a pane inside Claude Code

Rules 1 to 9 and criteria 1 to 15 are those of the spec. Steps 1 to 4 change the CLI
and are useful by themselves. Steps 5 to 9 add the mod. Step 9, the riskiest, comes last
and can be left out without touching the others. The tests pass after every step.

`python scripts/run_tests.py` is run after each of steps 1 to 5, and
`python scripts/test_mod.py` after each of steps 5 to 9.

## Steps

### 1. Move the list of an item's files to where the CLI can use it

- **Create** `tcw/work/files.py`. Move into it, from `tcw/serve/files.py`: `file_stages`,
  `_ItemOnly`, `_item_only`, `_handoffs`, `_present`, `contained`, `listing` and
  `verdicts`. They take the layout, the enabled stages and the external stages, in place
  of the web app's context. `listing` no longer works out `revision`, which only the web
  app needs.
- **Change** `tcw/serve/files.py` to call them and add `revision` itself, and
  `tcw/serve/work.py:462-463`, their only caller.
- **Proof:** `tests/serve/test_files.py` and `tests/serve/test_work_read.py` pass without a
  change: the web app's answers are the same.

### 2. `documents` in `tcw work show --json`

- **Change** `tcw/work/files.py`: add `documents(layout, enabled, external, slug)`, which
  turns `listing` into rule 7's flat list, with absolute paths and only files that exist.
- **Change** `_show` in `tcw/work/cli.py`, and the help text that describes its JSON.
- **Create** `tests/work/test_item_files.py`: one test for each case criterion 9 names, in
  both backends, comparing the result with the web app's list, and one with the work store
  in a second repository.
- **Change** `tests/work/test_cli_surface.py:50`, which lists the output's exact keys.

### 3. `tcw work path` without the backend, and its `--list`

- **Change** `_path` in `tcw/work/cli.py`: ask `backend.is_item_folder` in place of
  `backend.read`. When it says no, call `backend.read`, which gives today's error. Add
  `--list`, refused together with a stage, `--next` or `--handoff`. It prints one path a
  line, or with `--json` an object holding `documents`.
- **Create** `tests/work/test_path_without_backend.py`: with a Jira that refuses every
  connection, the folder, a stage's document, `--next`, `--handoff` and `--list` all exit 0,
  by key and by identifier. An item that does not exist still exits 4 when Jira answers.
- **Proof:** the first part of criterion 11.

### 4. `key` in the item's record

- **Change** `Item` in `tcw/work/model.py`: an optional `key`, `None` by default. **Change**
  `tcw/work/jira/backend.py:652` to fill it with `folder_key`. **Change** `item_record` in
  `tcw/work/record.py` to give it.
- **Change** `_show` in `tcw/work/cli.py` to leave it out of the text form.
- **Change** `_fallback` in `tcw/serve/work.py` to include it, by asking the backend's class
  for the key of a folder, so that no Jira rule enters the web app.
- **Change** `WorkItem` in `web/client/src/model/types.ts`, the fallback row in
  `web/client/src/model/work.ts`, and `web/client/src/test-fixtures.ts`. Run `pnpm build`,
  which updates `tcw/serve/dist/`.
- **Tests:** `tests/work/test_backend_contract.py` for both backends and a nested item, a
  comparison of the text form with its output before this step in
  `tests/work/test_cli_surface.py`, the fallback row in `tests/serve/test_work_read.py`, and
  `pnpm test`, `pnpm typecheck` and `pnpm check:build`.
- **Proof:** criterion 10.

### 5. An empty mod, its settings, and a way to test it

- **Create** `hooks/claude-code.json`, naming `./mod/register.tsx` and holding an empty
  `hooks` entry.
- **Create** `hooks/mod/register.tsx`: `register` returns at once when `interface` is off,
  and does nothing outside a TCW project (rule 2). **Create** `hooks/mod/project.ts` for
  that check, and `hooks/mod/register.test.ts`.
- **Change** `.claude-plugin/plugin.json`: point `hooks` to the new file, and add the
  settings `interface` and `titles-in-replies`, both on. If `$.state` values need a types
  file, it is `hooks/mod/types.d.ts`, named under `types`.
- **Create** `scripts/test_mod.py`. It copies `.claude-plugin/`, `hooks/` and `LICENSE` to a
  temporary folder, and runs `claude plugin validate` and `claude plugin test` there, with a
  settings folder of its own. It fails when either fails, or when validate lists
  `$.prompt.submit`, `$.prompt.fill` or `$.session.send`. It cannot run on the repository
  itself, because the command would also take the web app's tests.
- **Change** `.github/workflows/test.yml`: a job `mod` that installs one pinned version of
  `@anthropic-ai/claude-code` with npm and runs the script. The command needs no login.
- **Change** `tests/test_plugin_manifests.py`: `hooks/hooks.json` holds `hooks` alone with
  both shell hooks, `hooks/claude-code.json` holds `modules` and an empty `hooks`, only the
  Claude manifest names it, and `package.json` lists no `dependencies`.
- **Proof:** criteria 3 and 15, and by hand criteria 1 and 2, in the versions they name.

### 6. Read items through `tcw`

- **Create** `hooks/mod/tcw.ts`: run `tcw` with a list of arguments and a time limit of 30
  seconds, read its JSON, and turn each failure of rule 9 into its sentence.
- **Create** `hooks/mod/items.ts`: the list from `tcw work list --all --json`, read at
  session start and again after a Bash call that runs `tcw work` with `new`, `edit`,
  `advance`, `discard`, `move`, `rename` or `tickets adopt`, and the time it was read.
- **Create** `hooks/mod/tcw.test.ts` and `hooks/mod/items.test.ts`: every failure of rule 9,
  which commands cause a new read, and an hour of simulated time in which `tcw` is not run.
- **Proof:** the parts of criteria 12 and 13 that need no pane.

### 7. The command and the pane

- **Create** `hooks/mod/pane.tsx` for rule 5, `hooks/mod/parts.ts` for cutting a long
  document, and their tests. **Change** `hooks/mod/register.tsx` to register
  `/tcw-work-item` and draw the pane.
- The pane is opened beside the chat, and asked for again as a whole window when Claude Code
  seats it above the prompt.
- **Proof:** criteria 4, 5, 11, 12, 13 and 14. For 14, `parts.test.ts` puts the parts of a
  171,000-character document back together and compares them with the original.

### 8. The picker

- **Create** `hooks/mod/mentions.ts`: find mentions in a text as rule 6 defines them, and
  keep the conversation's list for rule 4. **Create** `hooks/mod/picker.tsx`. Tests for both
  cover a nested item's identifier, `TCW-27` beside `TCW-270`, code, tool output, 25
  mentions, a finished item, and a resumed session.
- **Proof:** criterion 6.

### 9. Titles and links in replies

- **Create** `hooks/mod/replies.tsx`, using `mentions.ts`, and its test: a table of replies
  and the text expected for each, from criterion 7. **Create** `hooks/mod/terminals.ts`, the
  list of terminals known to show links: iTerm2, Ghostty, Kitty, WezTerm and the VS Code
  terminal. Each stays on the list only if it was seen to work, or Claude Code's own
  documentation names it.
- **Check by hand** in a real terminal: copying from a changed reply, a reply of 500 lines
  while it is being written, and a click at 80x24.
- **If criterion 7 or 8 cannot be met,** take this step's files out, and tell the requester
  which one failed and why. Goal 3 is then not met, and that is for the requester to accept.
- **Proof:** criteria 7 and 8.

### 10. Records

- With the `taxonomy-create` skill, add the Feature `claude-code-interface`. With the
  `capabilities-create` skill, add `plugin/read-an-item-inside-claude-code` and
  `plugin/turn-the-interface-off`, and change `work/read-a-work-item`.
- **Proof:** `tcw validate`.

### 11. Documentation Sync

- `README.md`: the plugin runs code inside Claude Code, what it shows, and how to turn it
  off.
- `CONTRIBUTING.md`: `python scripts/test_mod.py`, and that it needs Claude Code.
- `docs/guide/ai-harness.md`: `/tcw-work-item`, the keys, both settings, and a row in the
  table of differences between harnesses.
- `docs/guide/work.md` and `docs/guide/cli.md`: `documents`, `key` and
  `tcw work path --list`.
- `docs/guide/jira.md`: `tcw work path` works without Jira.
- `skills/work/references/commands.md`: `tcw work path --list`.
- `docs/release-notes/upcoming/` and `docs/changelogs/upcoming/`: one file each, named
  `TCW-270-read-a-work-item-and-its-documents-in-a-pane-inside-claude-code.md`.
- No change expected: `examples/`, whose READMEs name none of these commands' output, the
  configuration references, since no TCW key is added, `docs/development/documentation.md`,
  since no new kind of Markdown file is added, and `docs/development/use-cases.md`, whose
  sentence on `tcw work path` becomes true.

## Verification

Recorded in the implement round, with the version of each program:

- Criteria 1 and 2 by installing the plugin in Claude Code 2.1.117, 2.1.207, 2.1.286 and
  the newest version, and in Codex, each with a settings folder of its own.
- Criteria 4 to 8 in iTerm2 at 80x24 and 160x50, with screenshots, and criterion 4 once in
  the desktop app.
- Criterion 12: watch for `tcw` processes in an idle session for 10 minutes.
- Windows: the mod's tests only, unless a machine is available.

### Every criterion and its step

| Criterion | 1   | 2   | 3   | 4   | 5   | 6   | 7   | 8   | 9   | 10  | 11   | 12   | 13   | 14  | 15  |
| --------- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | ---- | ---- | ---- | --- | --- |
| Step      | 5   | 5   | 5   | 7   | 7   | 8   | 9   | 9   | 2   | 4   | 3, 7 | 6, 7 | 6, 7 | 7   | 5   |

Criteria 1, 2, 3 and 15 are checked again after step 9.
