# Implement round 1

Worked in the git worktree `.claude/worktrees/impl-196` on branch `impl-196`,
made from `main` at `c780e91b`, with its own virtual environment
(`.venv`, `pip install -e '.[dev]'`); every `pytest` and `tcw` below was run
from that environment with the worktree as the current folder. Nothing under
`tcw/` changed, so the lifecycle was driven with the `tcw` CLI as usual; the
item's moves are the lead session's, from the primary checkout.

## What was done, by plan step

0. **Worktree and move to implement.** The lead session moved the item to
   `implement`; this round made the worktree, branch and virtual
   environment. `git pull --ff-only` was not run in the primary checkout: the
   lead asked that its working tree not be touched.
1. **The family test** (`f28195c4`): `tests/test_tcw_folder_layout.py`, six
   tests over a parent project at a repository's root and a child in
   `child/` naming it in `parents:`, each made with the two calls
   `tcw project new` makes (`init`, `ignore_personal_files`). Each claim was
   broken once and the matching test read red for the right reason:
   - parent's text written into the child's prompt file:
     `test_each_project_reads_only_its_own_prompt_file` failed, the child's
     stage prompt lacking `CHILD PROMPT TEXT`;
   - child's hook made to touch both its own marker and `ran-parent`:
     `test_a_move_runs_only_the_projects_own_hook` failed at
     `assert not (markers / "ran-parent").exists()`. (The plan's break, the
     child touching only `ran-parent`, failed one line earlier, on the
     missing `ran-child`, so it did not exercise the absence check; the
     stronger break was used and is the one recorded.)
   - child bound to a file inside its own folder: the `relative path` case
     failed with `0 errors, 0 warnings, 0 unresolved` and exit 0; a symlink
     pointing inside the child made the `symlink` case fail the same way;
   - `/prompts/` appended to `.tcw/.gitignore`:
     `test_the_folders_are_committed_by_default` failed, `git check-ignore`
     printing `.tcw/prompts/x.md` with exit 0.
2. **The example project** (`84d1c60c`): `git mv` of `spec.md` and
   `implement.md` to `.tcw/prompts/lifecycle/`, `create-work.md` to
   `.tcw/prompts/procedures/`, and `plan-context.sh` to `.tcw/hooks/`; the
   four bindings in `examples/unary/bookshelf/.tcw/tcw-config.yaml`; the
   script lists `.tcw/prompts/*/*.md` by path from `.tcw/prompts/`; the
   README's folder tree, rows 5, 7 and 8, and row 6, which now says the
   hooks folder also holds `plan-context.sh` and that none of the three
   scripts runs git; `tests/test_examples.py` names the new paths and
   expects `Prompt files in .tcw/prompts: lifecycle/implement.md
   lifecycle/spec.md procedures/create-work.md`. `test_prompt_files_under_prompts`
   is now `test_prompt_files_and_scripts_where_the_guide_recommends` and
   accepts a script only under `.tcw/hooks/`. Its check: with `generate:`
   pointed back at `sh .tcw/prompts/plan-context.sh` and the script copied
   there, it failed naming
   `tcw-config.yaml: generate sh .tcw/prompts/plan-context.sh`; both were
   restored. `ls examples/unary/bookshelf/.tcw/prompts` shows only
   `lifecycle` and `procedures`; the README grep for a path directly in
   `.tcw/prompts/` finds nothing.
3. **The guide's advice** (`1704db2c`): `docs/guide/configuration.md`, a last
   bullet in the list of what `.tcw/` holds, and a new subsection
   `### Your own files in .tcw/` after the migration paragraph. How it meets
   the criteria:
   - criterion 1: "TCW recommends keeping them in two folders inside
     `.tcw/`" (`.tcw/prompts/` for `file:`, `.tcw/hooks/` for `pre`/`post`
     commands and `generate:` scripts); "A layout ... as a suggestion and not
     a rule, is `.tcw/prompts/lifecycle/` ... and `.tcw/prompts/procedures/`";
     "**It is a recommendation, not a rule.**"; "`tcw project new` does not
     create the two folders"; "A `file:` may name any file inside the
     project's folder, and a command may run anything, inside the project or
     outside it"; "TCW itself never creates, reads or lists anything under
     `.tcw/prompts/` or `.tcw/hooks/`"; "A project's `.tcw/` folder is for the
     people developing that project and the projects related to it ... not
     for people who install TCW and use it as a tool"; "Where to keep these
     files is the choice of the people who maintain the project";
   - criterion 2: the four bold facts under "Why there" (committed by
     default; the paths are short, read from the project's root; scripts run
     from the project's root; nothing in TCW objects);
   - criterion 6: "**Projects in a family.**" links to
     `#what-a-project-takes-from-its-parents` without restating it, and says
     each project keeps its own folders (a monorepo included), a child's
     `file:` cannot name a parent's file nor reach it through a symlink, and
     shared text is copied or printed by a `generate:` script reading
     `../../.tcw/prompts/shared.md`.
   The four text-check files of the plan passed (960 tests).
4. **The guide's examples and personal text** (same commit): the
   "Stages and their bindings" example binds
   `.tcw/prompts/lifecycle/spec-for-bugs.md`, `.tcw/hooks/spec-notes.sh` and
   `.tcw/hooks/notify-team.sh` (`test -f docs/plan-approved` stays); "The
   commit hook" keeps the link to `docs/guide/examples/commit-item-after-move.sh`
   (the file exists) and tells the reader to copy it to
   `.tcw/hooks/commit-item-after-move.sh`; both team blocks run
   `sh .tcw/hooks/commit-item-after-move.sh`; the personal block runs
   `sh ~/bin/tcw-commit-item.sh`, followed by the sentence on why, then the
   Design 3 points with `.git/info/exclude` before `.tcw/.gitignore`
   (criterion 5). `tests/test_git_example.py` and the text checks passed
   (972 tests). The plan's grep for the old paths finds nothing.
5. **The `configure` skill** (`ae55276c`): `references/work.md` examples
   bind `.tcw/hooks/notify-team.sh`, `.tcw/prompts/lifecycle/planning-rules.md`,
   `.tcw/prompts/lifecycle/spec-bug.md` and `.tcw/prompts/procedures/search.md`;
   the "Binding kinds" table is one five-row table again, re-padded so every
   column lines up, with the paragraph on `file:` paths below it, naming the
   new path and linking to the guide's `#your-own-files-in-tcw`;
   `references/personal.md` gains one sentence and a link to
   `#keeping-it-to-yourself`; `SKILL.md` gains the Design 6a sentence after
   its table (criterion 10: "When a change needs a new prompt file or hook
   script, put it in `.tcw/prompts/` ... or `.tcw/hooks/` ..., and keep a
   project's existing bound files where they are unless the user asks to
   move them"). Table check (criterion 11): every line from the header row
   to the blank line starts with `|`, rows in order blob, file, generate,
   skill, command. The plan's five test files passed (333 tests).
6. **Capability records** (`cdfb7799`): `configure-the-work-lifecycle` gains
   a paragraph saying TCW recommends, and never requires, the two folders,
   and never creates or reads anything there except what the configuration
   names; `configure-procedures` binds
   `.tcw/prompts/procedures/unattended-work.md`. `tcw validate`: `0 errors,
   0 warnings, 0 unresolved`. They match the item's `capabilities.yaml`
   (two changed, none new or removed); no other record contradicts them.
7. **UC-3 known gap** (`cdfb7799`): `docs/use-cases.md` UC-3's "Known gaps"
   now records that stage and procedure text can be shared within a family
   only by copying it or through a `generate:` script.

## Documentation entries

Answered in `a2232b5d` and the steps above, after the `documentation-sync`
procedure:

- `README.md` [Public-API]: fired; the configuration guide's row now begins
  "where to keep your own prompt files and hook scripts", padding trimmed so
  the table stays aligned (every line of it is still 599 characters).
- `docs/guide/jira.md` [Jira-Change]: does not fire; no Jira behavior changed.
- `docs/guide/<topic>.md` [Guide-Topic-Change]: fired; steps 3 and 4.
- `docs/release-notes/upcoming/<folder>.md` [Public-API]: fired; new file
  under `## Improvements`.
- `docs/changelogs/upcoming/<folder>.md` [Any-Code-Change]: fired; new file
  under `## Changed` and `## Internal`. TCW-191's file is not edited.
- `examples/<setup>/README.md` [Public-API]: fired; `examples/unary/README.md`
  in step 2. `examples/README.md` names no prompt file and is unchanged.
- `skills/<component>/SKILL.md` [Skill-Driven-Component]: does not fire; no
  component's commands, model or lifecycle changed. `skills/configure/SKILL.md`
  was edited for Design 6a.
- `skills/configure/references/<document>.md` [Configuration-Key-Change]:
  no key changed, so it does not strictly fire; `work.md` and `personal.md`
  were edited in step 5.
- `docs/use-cases.md` [Project-Setup-Change]: fired; step 7.

`tests/test_upcoming_entries.py`: 9 passed, 4 skipped.

## Tests

- Criterion 3's check, as the spec writes it, with `<key-refs>` =
  `skills/configure/references/work.md skills/configure/references/personal.md`:
  every file exists, and the `grep` exits 1.
- Criterion 13: `git diff --stat main -- tcw/` prints nothing.
- Full suite, bare `pytest` from the worktree's root with `.venv/bin` first
  on `PATH`: `9102 passed, 115 skipped in 1225.66s (0:20:25)`, exit 0, at `a2232b5d` (run with `-p no:cacheprovider`, which only stops pytest writing its cache folder).
- `tcw validate` from the worktree's root: `0 errors, 0 warnings,
  0 unresolved`, exit 0.

The baseline run before any change did not give a usable answer: it took 19
minutes and ran while steps 1-4 were being made, so it saw files moved
partway through and reported 11 failures, all in tests reading the bookshelf
example's moved files (for example `test_05_stage_prompt_bindings`:
`FileNotFoundError`). The full run above, on the finished branch with
nothing changing, is the one this round relies on.

## What the plan or spec got wrong

- **`personal.md` cannot name `.git/info/exclude`.** The plan's step 5.2
  asked the personal-configuration reference to say "using
  `.git/info/exclude` if one must sit inside the project".
  `tests/test_shipped_text.py::test_no_shipped_text_names_git` forbids git
  words in any shipped skill text (TCW-74), and failed on that sentence
  (`committed`, `git`, `worktree`). The sentence now says the same without
  naming git: keep personal prompt files and scripts out of the two folders,
  and the guide's "Keeping it to yourself" says where they go, how to keep
  one inside the project out of version control without naming it in the
  team's files, and what a second working folder of the project needs. The
  guide, which is not shipped skill text, names `.git/info/exclude`. Adding
  an exception to `GIT_ALLOWED` was the alternative; it was not taken,
  because the rule exists so that skills never assume git, and the link
  carries the detail. Criterion 5 ("one sentence on them with a link to that
  text, not a copy") still holds.
- **Step 1's break for test 2** (the child's hook touching only
  `ran-parent`) failed on the missing `ran-child` before reaching the
  absence check; a break touching both markers was used instead (step 1).
- **Step 2's README changes** were a little wider than listed: row 6 also
  changed, since the hooks folder now holds a third script, and its "Neither
  hook runs git" became "None of these scripts runs git".
- **The "Binding kinds" table** was re-padded, not only rejoined: its `Kind`
  column was six characters wide, narrower than `` `generate` ``.

## Records changed

- `docs/capabilities/work/configure-the-work-lifecycle/description.md`
- `docs/capabilities/work/configure-procedures/description.md`

No taxonomy record changed.

## For the items that follow

- **TCW-200** (TCW-197's part): the "Binding kinds" table in
  `skills/configure/references/work.md` is already repaired here, with the
  paragraph about `file:` paths moved below it. TCW-200 should expect it
  repaired and not repeat the change.
- **TCW-195**: if it moves `commit-item-after-move.sh`, the guide's "The
  commit hook" link and its "TCW's repository ships it as ..." sentence
  follow; the copy path users are told to use already matches. It may add to
  "Your own files in `.tcw/`" that TCW's own repository uses the suggested
  layout. Its `README.md` restructuring must keep the configuration row's
  new words.

## Rejections answered

None: this is the first round.
