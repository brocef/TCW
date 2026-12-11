# Plan — Recommend .tcw/prompts/ and .tcw/hooks/ to TCW users for their own prompt files and hook scripts

Written against the spec as revised on 2026-12-11 (Design 5a, criterion 14).
Line numbers are today's on `main` at `48b41a68`. Steps 3 and 4 add lines to
`docs/guide/configuration.md`, so from step 4 on, find each place by the text
quoted here rather than by its number.

This item changes documentation, skill text, one example project and tests.
It changes nothing under `tcw/`, so the repository's rule against driving the
lifecycle with `tcw` while TCW's own code is being changed does not apply:
lifecycle moves are made with `tcw work advance` from the primary checkout as
usual.

## Step 0 — A worktree for the work, and the move to implement

The implement stage's rule for this repository is to do the work in a git
worktree (a second working folder of the same repository, on its own
branch) and merge into the primary checkout only after completion or when
asked.

1. From the primary checkout, move the item to `implement` before the first
   change: `tcw work advance TCW-196` (run `source ~/.bashrc` first, for the
   Jira credentials). The move's hook commits the item folder on `main`.
2. Make the worktree and its branch, following the existing
   `.claude/worktrees/<name>` and `impl-<number>` pattern (the folder is
   already ignored through `.git/info/exclude`):
   `git -C /Users/brian/Projects/TCW worktree add .claude/worktrees/impl-196 -b impl-196 main`.
3. Give it its own virtual environment (a private Python installation inside
   the worktree), as `AGENTS.md` "Working in a git worktree" says, from the
   worktree's root: `python -m venv .venv` then
   `.venv/bin/pip install -e '.[dev]'`. The shared editable install is left
   alone.
4. Run `.venv/bin/pytest` from the worktree's root (bare `pytest`, as CI
   runs it) and record that it passes before any change. If it does not,
   stop and report the failures: they are not this item's to fix.

From here on every file change is made in the worktree, and every `pytest`
and `tcw validate` is run there with `.venv/bin/`. The item's own folder
(review rounds, qa, comments) stays with the primary checkout, where
`tcw work` writes it.

**Done when:** the worktree exists on branch `impl-196`, `.venv/bin/tcw --version`
runs, the baseline suite passes, and the item's stage is `implement`.

## Step 1 — The family test (criterion 9)

Creates `tests/test_tcw_folder_layout.py`, beside `tests/test_git_example.py`.
It pins what the guide is about to claim, so it passes against today's code;
its value is that each assertion is shown to fail when its claim is broken.

Fixture `family(tmp_path, monkeypatch)`:

- `monkeypatch.setenv("TCW_NO_PERSONAL_CONFIG", "1")`, so the person running
  the tests adds nothing.
- `repo = tmp_path / "repo"`, `git init`. The parent project is `repo`
  itself; the child is `repo / "child"`.
- Each is made with `tcw.store.fs.init(["taxonomy", "capabilities", "work"], root, <id>)`
  followed by `tcw.store.fs.ignore_personal_files(root)`: the two calls
  `tcw project new` makes inside a repository (`tcw/cli.py:85-98`), so the
  `.tcw/.gitignore` is the one it writes.
- The child's `.tcw/tcw-config.yaml` gains `parents: [parent]` (the default
  `inherit`, `all`, which includes `config`), and the child gets a manifest
  `{"parent": ".."}` through `tests.projectfiles.write_manifest`, so finding
  the parent does not depend on the folder search.
- Each project's `work.stages.spec` gets
  `prompt: [{inherit: true}, {file: .tcw/prompts/x.md}]` and
  `post: [{command: sh .tcw/hooks/x.sh}]`. The prompt files hold distinct
  text (`PARENT PROMPT TEXT`, `CHILD PROMPT TEXT`); each script runs
  `touch '<tmp_path>/ran-<id>'`, an absolute path, so a parent's hook run for
  the child's item would leave its own marker.
- Commands run in process with the `tcw` fixture from `tests/objectcli.py`
  (`from tests.objectcli import tcw`). Each project gets one item with
  `tcw work new "<title>"` and a request on standard input; new items start
  at `request` (as `tests/test_examples.py:372` relies on), so one
  `tcw work advance` moves into `spec` and runs its `post` list.

Tests, each named for its claim:

1. `test_each_project_reads_only_its_own_prompt_file`: the child's
   `tcw work stage prompt spec <item>` holds `CHILD PROMPT TEXT` and not
   `PARENT PROMPT TEXT`; the parent's holds its own and not the child's.
2. `test_a_move_runs_only_the_projects_own_hook`: advancing the child's item
   exits 0, `ran-child` exists and `ran-parent` does not; then advancing the
   parent's item makes `ran-parent`, which shows the marker can appear, so
   its absence before was not a test that could never fail.
3. `test_a_child_file_binding_cannot_reach_its_parent`, with two cases:
   the child's binding becomes `file: ../.tcw/prompts/x.md`; or
   `child/.tcw/prompts/link.md` is a symlink to the parent's
   `.tcw/prompts/x.md` and the binding is `file: .tcw/prompts/link.md`. In
   each, `tcw validate` in the child exits non-zero and its output holds
   `resolves outside` (the loader's message, `tcw/config.py:840-846`).
4. `test_both_projects_validate_with_the_folders_present`: `tcw validate`
   exits 0 in each project, with no `resolves outside` in its output.
5. `test_the_folders_are_committed_by_default`: in each project,
   `git -C <root> check-ignore .tcw/prompts/x.md .tcw/hooks/x.sh` exits 1
   and prints nothing; and `git -C <root> check-ignore .tcw/tcw-config.local.yaml`
   exits 0, which shows the ignore file was written and is being read.

Check each assertion by breaking its claim once, watching it fail, reading
why, and putting it back: put the parent's text in the child's file (test 1);
make the child's script touch `ran-parent` (test 2); bind the child to a file
inside its own folder (test 3); add a `.tcw/prompts/` line to
`.tcw/.gitignore` (test 5). Record the four results in the implement round.

**Done when:** `.venv/bin/pytest tests/test_tcw_folder_layout.py` passes and
the four deliberate breaks each made the matching test fail.

## Step 2 — The example project follows the advice (criterion 14, Design 5a)

One step, because the files, their configuration and the tests that name
them must change together for the suite to pass.

1. Move the files with `git mv`, under `examples/unary/bookshelf/`:
   `.tcw/prompts/spec.md` → `.tcw/prompts/lifecycle/spec.md`;
   `.tcw/prompts/implement.md` → `.tcw/prompts/lifecycle/implement.md`;
   `.tcw/prompts/create-work.md` → `.tcw/prompts/procedures/create-work.md`;
   `.tcw/prompts/plan-context.sh` → `.tcw/hooks/plan-context.sh`.
2. `examples/unary/bookshelf/.tcw/tcw-config.yaml`: `:28`
   `file: .tcw/prompts/lifecycle/spec.md`; `:40`
   `generate: sh .tcw/hooks/plan-context.sh`; `:46`
   `file: .tcw/prompts/lifecycle/implement.md`; `:67`
   `file: .tcw/prompts/procedures/create-work.md`.
3. `examples/unary/bookshelf/.tcw/hooks/plan-context.sh`: loop over
   `"$TCW_CONFIG_DIR"/.tcw/prompts/*/*.md` and print each path with the
   `"$TCW_CONFIG_DIR"/.tcw/prompts/` prefix removed
   (`${f#"$TCW_CONFIG_DIR"/.tcw/prompts/}`), so it prints
   `Prompt files in .tcw/prompts: lifecycle/implement.md lifecycle/spec.md procedures/create-work.md`.
   Update its comment ("names the prompt files found there, by their path
   from `.tcw/prompts/`"). It runs no git, so `test_hooks_run_no_git`, which
   now also scans it, still passes.
4. `examples/unary/README.md`: the folder tree at `:13-14` shows
   `prompts/lifecycle/` and `prompts/procedures/`, and describes `hooks/` as
   the scripts TCW runs (hooks, and the script whose output joins the plan
   instructions); row 5 (`:108-113`), row 7 (`:152`) and row 8 (`:163`) name
   the new paths.
5. `tests/test_examples.py`: `:344` reads `.tcw/prompts/lifecycle/spec.md`;
   `:349-350` expects the new output above; `:358` looks for
   `.tcw/prompts/lifecycle/spec.md`; `:397` reads
   `.tcw/prompts/procedures/create-work.md`; the comment at `:414` names
   `.tcw/prompts/lifecycle/implement.md`.
6. Tighten `test_prompt_files_under_prompts` (`tests/test_examples.py:186-206`)
   and rename it `test_prompt_files_and_scripts_where_the_guide_recommends`:
   a `file:` still must start with `.tcw/prompts/`; a `command:` or
   `generate:` must be `sh .tcw/hooks/<script>` with the script present. The
   `.tcw/prompts/` alternative is removed from the check and the docstring.
7. Check the tightened test: point `:40` back at
   `sh .tcw/prompts/plan-context.sh` with the script copied there, see the
   test fail naming that binding, and restore both.

**Done when:** `.venv/bin/pytest tests/test_examples.py` passes, the step 7
break made the tightened test fail, `ls examples/unary/bookshelf/.tcw/prompts`
shows only `lifecycle` and `procedures`, and
`grep -n "\.tcw/prompts/[a-z-]*\.\(md\|sh\)" examples/unary/README.md` finds
nothing (no path directly in `.tcw/prompts/` is left).

## Step 3 — The advice in the guide (criteria 1, 2 and 6)

Changes `docs/guide/configuration.md`, section "The `.tcw/` folder" (`:29-56`).

1. The list at `:37-46` gains a last bullet: your own prompt files and hook
   scripts, if you keep them here as recommended below.
2. At the end of the section, after the migration-guide paragraph (`:55-56`),
   a new subsection, `### Your own files in .tcw/`, written in plain
   language, saying in order:
   - `.tcw/prompts/` is the recommended place for text files bound with
     `file:` (extra stage instructions, procedure text, templates);
     `.tcw/hooks/` for the scripts TCW runs: commands in `pre` and `post`
     lists, and `generate:` scripts, which TCW already treats as hooks (they
     receive the `TCW_HOOK_*` variables, link to "How hooks run", and
     `work.hooks` limits apply);
   - a suggested layout, not a rule: `.tcw/prompts/lifecycle/` for stage text
     (`lifecycle/templates/` for outlines) and `.tcw/prompts/procedures/` for
     procedure text, as the example project `examples/unary/bookshelf` does.
     Do not say TCW's own repository uses it: that becomes true only when
     TCW-195 lands, and TCW-195 adds the sentence;
   - why: keeping them there shows a reader that changing them changes how
     TCW and the project's agents behave, apart from documentation only
     people read; a project's `.tcw/` folder is for the people developing
     that project and its related projects (parents, siblings, children),
     not for people who install TCW and use it as a tool;
   - the four facts of Design 2, one sentence each: committed by default
     (the `.tcw/.gitignore` TCW writes ignores only the personal files, and
     for a migrated project the migration progress file); `file:` read from
     the project's root, so written `file: .tcw/prompts/…`; scripts run from
     the project's root, so `command: sh .tcw/hooks/notify-team.sh` works as
     written; nothing in TCW objects to extra files there;
   - a recommendation only: a `file:` may name any file inside the project,
     and a command may run anything, inside the project or not; existing
     projects keep working unchanged; where to keep these files is the
     maintainer's choice;
   - `tcw project new` does not create the two folders (git does not record
     an empty folder);
   - TCW itself never creates, reads or lists anything under these two
     names, only the files a project's configuration names;
   - projects in a family: one sentence linking to
     [What a project takes from its parents](#what-a-project-takes-from-its-parents)
     for the rule that stage and procedure bindings never cross a parent
     link, without restating it; then that each project keeps its own two
     folders (a monorepo included); that a child's `file:` cannot name a file
     in its parent's folder, nor through a symlink, because the path must
     stay inside the project and symlinks are followed; and that text shared
     by several projects is either copied, or printed by a `generate:`
     script that reads the shared file by a relative path such as
     `../../.tcw/prompts/shared.md`, since scripts are not confined;
   - personal files: one sentence pointing to "Keeping it to yourself"
     (step 4).
3. Run `.venv/bin/pytest tests/test_doc_vocabulary.py tests/test_possessive_wording.py tests/test_shipped_text.py tests/test_documented_cli_surface.py`
   (the checks that read guide text) and fix any wording they report.

**Done when:** the subsection holds every point above (checked against
criteria 1, 2 and 6 one by one), the link anchor resolves to the heading
"What a project takes from its parents", and the four test files pass.

## Step 4 — The guide's examples and personal text (criteria 3, 4 and 5)

Changes `docs/guide/configuration.md` only.

1. "Stages and their bindings" example (today `:282`, `:284`, `:290`):
   `file: .tcw/prompts/lifecycle/spec-for-bugs.md`,
   `generate: .tcw/hooks/spec-notes.sh`, `command: sh .tcw/hooks/notify-team.sh`.
   `command: test -f docs/plan-approved` stays (Design 5).
2. The git example, "The commit hook" (today `:426-430`): keep the sentence
   and link saying TCW's repository ships the script as
   `docs/guide/examples/commit-item-after-move.sh` (the file is still there;
   TCW-195 changes the link if it moves it), and tell the reader to copy it
   into their own repository as `.tcw/hooks/commit-item-after-move.sh`.
3. Every `post:` command in the example's team configuration blocks (today
   `:502` and `:534`) becomes `sh .tcw/hooks/commit-item-after-move.sh`.
4. "Keeping it to yourself" (today `:561-583`): the personal block's command
   (today `:579`) becomes `sh ~/bin/tcw-commit-item.sh`, followed by one
   sentence: a personal hook's script lives outside the project, because a
   command is not confined to it, so it works from every checkout and
   worktree and is never committed. Then the Design 3 points, in this order:
   keep a personal file out of `.tcw/prompts/` and `.tcw/hooks/`; if it must
   sit inside the project, list it in `.git/info/exclude` (never committed,
   and shared by every linked worktree of the repository) rather than in
   `.tcw/.gitignore`, which would commit the person's file name into the
   team's file; a linked worktree with no personal file of its own uses the
   main checkout's but reads its `file:` paths and runs its commands from the
   worktree, so an untracked file must exist there too; a `file:` in the
   user-wide file is read from that file's own folder, the place for a
   person's text that applies to every project.
5. Run `.venv/bin/pytest tests/test_git_example.py` (it compares the
   script with the guide's `sh` block and loads the first `yaml` block;
   neither depends on the folder named) and the four text checks of step 3.

**Done when:** those tests pass, `grep -n "scripts/tcw-commit-item\|scripts/notify-team\|bin/spec-notes\|docs/lifecycle/spec-for-bugs" docs/guide/configuration.md`
finds nothing, and the link to `examples/commit-item-after-move.sh` resolves
to an existing file
(`test -f docs/guide/examples/commit-item-after-move.sh`).

## Step 5 — The `configure` skill (criteria 3, 5, 10 and 11)

1. `skills/configure/references/work.md`:
   - `:163` → `command: sh .tcw/hooks/notify-team.sh`;
   - `:203` → `file: .tcw/prompts/lifecycle/planning-rules.md`;
   - the "Binding kinds" table: remove the paragraph at `:237-240` from
     between the `file` row and the `generate` row, so the five rows are one
     table, and put it back directly below the table, naming
     `file: .tcw/prompts/lifecycle/planning-rules.md`; follow it with one
     sentence and a link to the guide's new subsection
     (`../../../docs/guide/configuration.md#your-own-files-in-tcw`) for where
     to keep prompt files and scripts;
   - `:257` → `file: .tcw/prompts/lifecycle/spec-bug.md`;
   - `:441` → `file: .tcw/prompts/procedures/search.md`;
   - `:160`, `command: test -f docs/plan-approved`, stays.
2. `skills/configure/references/personal.md`: after the worktree paragraph
   ending at `:43`, one sentence and a link to the guide's "Keeping it to
   yourself" (`../../../docs/guide/configuration.md#keeping-it-to-yourself`):
   keep personal prompt files and scripts out of `.tcw/prompts/` and
   `.tcw/hooks/`, using `.git/info/exclude` if one must sit inside the
   project. No copy of the guide's text.
3. `skills/configure/SKILL.md`: after the table of references (`:24-31`),
   one sentence: when a change needs a new prompt file or hook script, put it
   in `.tcw/prompts/` or `.tcw/hooks/`, and keep a project's existing bound
   files where they are unless the user asks to move them.
4. Check the table: every line from the "Binding kinds" header row to the
   blank line after it starts with `|`, and the `generate`, `skill` and
   `command` rows follow the `file` row directly.
5. Run `.venv/bin/pytest tests/test_configuration_text_home.py tests/test_doc_vocabulary.py tests/test_possessive_wording.py tests/test_shipped_text.py tests/test_dynamic_skill_marker.py`.

**Done when:** those tests pass, the table check in 4 holds, and the two
anchors in 1 and 2 match headings in the guide (GitHub's anchor for
"Your own files in `.tcw/`" is `your-own-files-in-tcw`; check it against
the heading as written).

## Step 6 — The capability records (criterion 7)

1. `docs/capabilities/work/configure-the-work-lifecycle/description.md`: after
   the paragraph on binding kinds (`:5`), one sentence: TCW recommends, and
   never requires, keeping the files my bindings name in `.tcw/prompts/` and
   the scripts they run in `.tcw/hooks/`.
2. `docs/capabilities/work/configure-procedures/description.md:9` →
   `- file: .tcw/prompts/procedures/unattended-work.md`.
3. Run `.venv/bin/tcw validate` from the worktree's root.

**Done when:** `tcw validate` exits 0, and the item's `capabilities.yaml`
(already written, naming both records as changed) matches what changed.

## Step 7 — The UC-3 known gap (criterion 12)

`docs/use-cases.md:272`, UC-3's "**Known gaps**: none recorded.", becomes one
gap: stage and procedure text cannot be shared within a family except by
copying it or by a `generate:` script that reads the shared file (bindings
never cross a parent link, and a `file:` must stay inside its project).

**Done when:** UC-3's "Known gaps" names it, in plain language.

## Documentation Sync

One block, at the end of the code and text changes. Invoke the
`documentation-sync` skill, evaluate every entry from `tcw work docs`, and
record each verdict in the implement round. Expected:

- `docs/guide/<topic>.md` (Guide-Topic-Change): fires; done in steps 3-4.
- `README.md` (Public-API): fires. The configuration-guide row (`:392`) adds
  "where to keep your own prompt files and hook scripts" to its "Covers"
  cell. The new text (about 240 characters) fits inside the column's width
  (526), so trim that row's padding to keep the table aligned.
- `docs/release-notes/upcoming/TCW-196-recommend-tcw-prompts-and-tcw-hooks-to-tcw-users-for-their-own-prompt-files-and-hook-scripts.md`
  (Public-API): new file, no `#` title, under `## Improvements`: TCW now
  recommends `.tcw/prompts/` for your own prompt files and `.tcw/hooks/` for
  your hook and `generate:` scripts; the example project shows the layout;
  nothing needs changing in an existing project.
- `docs/changelogs/upcoming/` file of the same name (Any-Code-Change): under
  `## Changed`, the guide's `.tcw/` section and its examples, the
  `configure` skill's references and sentence, the two capability records,
  the repaired "Binding kinds" table; under `## Internal`, the example
  project's moved files and script, the tightened and renamed example test,
  and `tests/test_tcw_folder_layout.py`. Do not edit TCW-191's file.
- `examples/<setup>/README.md` (Public-API): fires; done in step 2.
  `examples/README.md` names no prompt file and is unchanged.
- `skills/configure/references/<document>.md` (Configuration-Key-Change):
  no key changes, so it does not strictly fire; the files are edited in
  step 5 anyway.
- `docs/use-cases.md` (Project-Setup-Change): fires; done in step 7.
- `skills/<component>/SKILL.md` (Skill-Driven-Component): does not fire; no
  component's commands change. `skills/configure/SKILL.md` is edited for
  Design 6a in step 5.
- `docs/guide/jira.md` (Jira-Change): does not fire.

Then run `.venv/bin/pytest tests/test_upcoming_entries.py`.

**Done when:** both upcoming files exist under the headings named, the README
row says it, and every entry has a recorded verdict.

## Verification

Run from the worktree's root after the Documentation Sync block:

1. Criterion 3, exactly as the spec writes it, with
   `<key-refs>` = `skills/configure/references/work.md skills/configure/references/personal.md`:
   every file exists and the `grep` exits 1.
2. Criterion 13: `git diff --stat main -- tcw/` prints nothing, and the full
   suite passes as CI runs it: `.venv/bin/pytest`, bare.
3. `.venv/bin/tcw validate` exits 0.
4. Criterion 14's checks (step 2) still hold.

What the tests cannot check, and how it is checked instead:

- The guide's wording against criteria 1, 2, 5 and 6, and the skill sentence
  against criterion 10: read each criterion against the text, point by point,
  and quote the sentence that satisfies each one in the implement round.
- The rendered "Binding kinds" table (criterion 11): view
  `skills/configure/references/work.md` rendered (on the branch's GitHub page
  after merge, or any Markdown preview) and confirm one table of five rows.
- Whether an agent, given the `configure` skill, puts new files in the two
  folders and leaves existing ones alone (QA plan scenario 5): no test can
  show it. It is checked at qa by running the scenario.
- That an existing project with prompt files under `docs/` still prints the
  same stage prompts: this repository is one. At qa, compare
  `tcw work stage prompt spec TCW-196` from the primary checkout before and
  after the merge.

## Step 8 — Merge, only after completion or when asked

Once review and qa have accepted the work (or earlier only if the user says
so), and before the move to `completed` so that its `tcw validate` runs
against the merged files:

1. If `main` moved on (TCW-195 also edits `docs/guide/configuration.md` and
   restructures `README.md`), rebase `impl-196` on it in the worktree and
   rerun `.venv/bin/pytest`.
2. Merge into the primary checkout:
   `git -C /Users/brian/Projects/TCW merge --ff-only impl-196`, and run bare
   `pytest` there.
3. Remove the worktree (`git -C /Users/brian/Projects/TCW worktree remove .claude/worktrees/impl-196`)
   and delete the branch.

Pushing is not part of this item. Nothing here closes a GitHub issue; the item
came from TCW-194, not an issue.

**Done when:** `main` holds the change, the suite passes on it, and the
worktree is gone.

## What TCW-195 and TCW-197 will need to adjust afterwards

TCW-196 is implemented first and depends on neither.

- **TCW-195**, if it moves `commit-item-after-move.sh` to `.tcw/hooks/`: the
  guide's "The commit hook" link and the sentence "TCW's repository ships it
  as …" point at the new place; the copy path the guide tells users to use
  is already the same name and folder. TCW-195 may then add to the new
  subsection that TCW's own repository uses the suggested layout. Its move of
  `docs/use-cases.md` to `docs/development/use-cases.md` carries the new UC-3
  gap with it. Its `README.md` restructuring must keep the configuration
  row's new words.
- **TCW-197**: its D4 repair of the "Binding kinds" table is already done by
  step 5; the TCW-197 plan should drop or mark it. Its ownership rules may
  later trim the reference's one sentence and link, which this item kept to
  exactly that so there is nothing to remove.

## Self-review against the acceptance criteria

| Criterion | Step |
| --- | --- |
| 1 advice, recommendation, folders not created, confinement, two names, subfolders, who `.tcw/` is for, maintainer's choice | 3 |
| 2 the four facts | 3 (text), 1 (tests 3-5 exercise them) |
| 3 no old paths in the guide, key references and record | 4, 5, 6; Verification 1 |
| 4 git example, personal block, link resolves | 4 |
| 5 personal text in the guide, one sentence and link in `personal.md` | 4, 5 |
| 6 family text and link | 3; 1 (tests 1-3) |
| 7 capability records, `tcw validate` | 6 |
| 8 release notes, changelog, README row | Documentation Sync |
| 9 family test | 1 |
| 10 `SKILL.md` sentence | 5 |
| 11 one unbroken table | 5 |
| 12 UC-3 gap | 7 |
| 13 nothing under `tcw/`, full suite | Verification 2 |
| 14 example project, README, tightened test | 2 |

Every step traces to a criterion; steps 0 and 8 are the worktree rule of this
repository's implement stage. No step names a new operation, so the
abstraction test has nothing to rule on: where a project keeps its files is
a fact the repository owns, the same with either backend.
