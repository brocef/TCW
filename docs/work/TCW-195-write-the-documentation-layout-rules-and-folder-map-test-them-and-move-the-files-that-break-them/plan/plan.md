# Plan — Write the documentation layout rules and folder map, test them, and move the files that break them

> **Decided by the user, 2026-12-11: TCW-192 no longer blocks this item.**
> Nothing here depends on what TCW-192 produces; the blocker only fixed the
> order of two items that both edit `README.md` and `docs/guide/*.md`. The two
> now run at the same time, and whichever merges into `main` second rebases
> onto the other and resolves the text conflicts. Where this spec or its plan
> says TCW-192 must be merged first, or that this item stops until it is,
> that no longer applies; sample blocks in the README and guides may still be
> the hand-written ones when this item runs, and this item leaves their
> content alone.

> **Answered by the user, 2026-12-11** (these replace the matching parts of
> the steps below):
>
> - Step 1, first question: `docs/guide/examples/commit-item-after-move.sh`
>   moves to `.tcw/hooks/`.
> - Step 1, second question: items move with `tcw work advance` from the
>   primary checkout throughout; Design 13.3's hand moves are not used.
> - Merge timing: the branch merges into `main` after review **and qa** have
>   both accepted, just before the move to `completed`, so that move's
>   `tcw validate` checks the merged files. qa runs in the worktree. This
>   replaces the "merge after review, before qa" order of Steps 13 and 14.
> - Learned on TCW-196 (2026-12-11): `tcw work advance` reads the item's
>   implement and review rounds from the primary checkout, so write them
>   there (through `tcw work path <item> implement --next`), not on the
>   worktree's branch; a round only on the branch makes a review verdict
>   count as stale. Code and documentation changes still go on the branch.
>   Rebase the branch onto `main` and merge with `--ff-only`.
> - This item adds `.claude/worktrees/` to `.gitignore` (in Step 9 or wherever
>   the coverage test first lists untracked files), so the worktrees the
>   implement stage asks for never show up as untracked files on a fresh clone.

This plan carries out the spec (`spec/spec.md` in this folder). "Design N" and
"criterion N" below refer to that spec's Design parts and acceptance criteria.
Line numbers are those of 2026-12-11 and will drift; every step finds its
lines by their content, not by number.

## Ground rules for the whole implement stage

- **Where the work happens.** All changes to the repository's files are made
  in a separate git worktree (a second checkout of the same repository, on its
  own branch, in its own folder), never in the primary checkout at
  `/Users/brian/Projects/TCW`. This is what the implement stage's own
  instructions require, and what Design 13 requires so that other sessions
  composing stage prompts in the primary checkout never see a half-finished
  move.
- **Where this item's own documents go.** The implement record, review rounds
  and handoffs for TCW-195 are written in the **primary checkout's** copy of
  this item's folder, because that is where `tcw work path` points and where
  the commit hook commits them. The worktree's branch never edits
  `docs/work/TCW-195-…/`, so merging it later cannot conflict with them. No
  `tcw work …` command is run from inside the worktree.
- **Commands in the worktree** use the worktree's own virtual environment (a
  private Python installation inside the worktree), run from the worktree's
  root: `.venv/bin/pytest`, `.venv/bin/tcw`. The suite is always run as CI runs
  it: bare `pytest`, never `python -m pytest`.
- **Each step ends with the whole suite passing** (`.venv/bin/pytest` from the
  worktree root), unless the step says otherwise and why. A step's commit is
  made only after that.
- **Files another item also changes.** TCW-192 (which blocks this item)
  rewrites sample output in `README.md` and `docs/guide/*.md`; Steps 5, 7, 8
  and 9 edit those files. TCW-196 edits `docs/guide/configuration.md`,
  `skills/configure/references/work.md` and
  `docs/capabilities/work/configure-the-work-lifecycle/description.md`; Steps 5
  and 8 edit the first and third. TCW-197 adds rules to
  `docs/development/documentation.md` (created in Step 4) and widens
  `owned_paths()` in `tests/test_docs_describe_3_0.py` (edited in Step 5). The
  `v5` branch edits `docs/use-cases.md` (moved in Step 6) and adds a guide at
  the top of `docs/` (see Step 14). Each of those steps says so.

## Steps

### Step 0 — Check that the work can start

No file changes.

1. In the primary checkout: `git -C /Users/brian/Projects/TCW pull --ff-only`.
   (On 2026-12-11 this failed with "Cannot fast-forward to multiple branches";
   if it still does, tell the user and carry on, as the stage text says.)
2. `tcw work show TCW-192`: it must be at `completed`, and its changes must be
   on `main` (`git log main --oneline | grep TCW-192`). **If not, stop**: this
   item is blocked by it, and the spec assumes its rewritten sample output is
   already in `README.md` and the guides.
3. Note where TCW-196 and TCW-197 stand (`tcw work show`). If TCW-196 has
   landed, the six "example paths for a user's own project" exceptions of
   criterion 10 are gone, and Step 10 lists none of them. If TCW-197 has
   landed first (it should not, because it waits for this item's rules
   document), Step 4 merges with what it wrote.
4. `tcw work show TCW-195`: the item should be at `implement`. If it is still
   at `plan`, run `tcw work advance TCW-195` from the primary checkout, before
   any change to a file, as `AGENTS.md` asks.

**Done when:** TCW-192 is completed and on `main`, the item is at
`implement`, and the state of TCW-196 and TCW-197 is written in the implement
record.

### Step 1 — Ask the user two questions (checkpoint)

Ask in one message, and wait for the answers:

1. **The hook script.** "TCW-195 is ready to move
   `docs/guide/examples/commit-item-after-move.sh` to
   `.tcw/hooks/commit-item-after-move.sh`, which you approved on 2026-12-10.
   You also told the TCW-190 session to leave that script alone for now. May I
   move it?" (Design 5.) Record the answer in the implement record. Every
   later step that says "if the hook script moves" follows it.
2. **How the lifecycle is driven while TCW's code is changed.** Design 13.3
   says that once `tcw/` is edited (Step 8 changes `MIGRATION_GUIDE`), the
   lifecycle is worked by hand. The edit happens only in the worktree; the
   `tcw` command used for the lifecycle runs from the primary checkout, whose
   code is not changed until the merge. Recommend using the `tcw` command from
   the primary checkout as normal, since it is not the code being changed and
   a hand move skips the checks and the commit hook. If the user prefers the
   spec's hand moves, Steps 13 and 14 do each move in Jira by hand, to the
   status `work.stages` names, and run the skipped checks themselves (for
   `completed`: `tcw validate` from the primary checkout after the merge).

**Done when:** both answers are in the implement record.

### Step 2 — Make the worktree

1. `git -C /Users/brian/Projects/TCW worktree add .claude/worktrees/TCW-195 -b TCW-195 main`.
   (`.claude/worktrees/` is ignored by this checkout's `.git/info/exclude`,
   so the new folder does not show up as untracked Markdown in the primary
   checkout's tests.)
2. From `/Users/brian/Projects/TCW/.claude/worktrees/TCW-195`:
   `python -m venv .venv` and `.venv/bin/pip install -e '.[dev]'`.
3. Check that the worktree's code is what runs:
   `.venv/bin/python -c "import tcw; print(tcw.__file__)"` prints a path inside
   the worktree.
4. Run `.venv/bin/pytest` and keep the result as the starting point.

**Done when:** the import prints the worktree's path and the suite passes
there before any change. If the suite does not pass on an untouched `main`,
stop and tell the user: no later step can be judged against a red start.

### Step 3 — Tests that pin what moves, before anything moves

Files: `tests/test_repo_lifecycle.py`, `tests/test_documentation_layout.py`
(new), `docs/plan/phase-6-beyond.md`.

1. **Composed-prompt test (criterion 4)** in `tests/test_repo_lifecycle.py`,
   written against today's paths: load the configuration as the `config`
   fixture does (`TCW_NO_PERSONAL_CONFIG=1`); for each stage that binds a file
   (`spec`, `plan`, `implement`, `review`) call `stage_prompt`
   (`tcw/work/resolve.py`), and for `create-work` call `procedure_prompt`,
   with `project_root=REPO` and an item stand-in carrying only `tags` and
   `slug` (for example a `types.SimpleNamespace`). Keep a table of one
   sentence per bound file, copied from that file and checked to occur in it
   exactly once, written beside the file's path. Assert each stage's text
   contains the sentence of every file it binds. For `spec`, compose twice:
   tagged `bug` holds the `spec-bug.md` sentence and not the `spec.md` one;
   untagged, the reverse. Also assert the table names exactly the files the
   configuration binds, so a new binding cannot be left out of it. No network:
   if composing tries to reach Jira, the test is wrong, not the
   configuration. Mutation check: change one sentence in the table to text the
   file does not hold, confirm the test goes red naming that file, then undo.
2. **Permanent link check (Design 12)** in a new
   `tests/test_documentation_layout.py`: run `link_problems` (imported from
   `tests/test_docs_describe_3_0.py`) over every Markdown file listed by
   `git ls-files --cached --others --exclude-standard -- '*.md'`, outside
   `docs/work/`. Today it finds exactly two problems, both in
   `docs/plan/phase-6-beyond.md` (lines 10 and 16, links to
   `../work/active/2026-06-19-…` folders). Search `docs/work/` for each item by
   its title; repoint the link to the item's current folder if found;
   otherwise list it in the test as a known exception, keyed by file and
   link target (not line number), with the reason. Make the test report a
   listed exception that no longer occurs, so the list cannot go stale.
   Mutation check: add a link to a missing file in a scratch Markdown file,
   confirm red naming it, then delete the scratch file.

**Done when:** the suite passes, both mutation checks went red for the right
reason, and commit "TCW-195: pin the composed stage prompts and check every
link".

### Step 4 — The rules document and the folder-map parser

Files: `docs/development/documentation.md` (new),
`tests/test_documentation_layout.py`.

1. Write `docs/development/documentation.md` (Design 1): the five decision
   steps from TCW-194's `resources/design.md`, "Steps for deciding where a new
   file goes"; what "subject: this repository" means; the configuration
   reference under `skills/configure/references/` as the one named exception;
   the rule that anything used only by this repository's own TCW setup belongs
   in `.tcw/` (prompt files in `.tcw/prompts/`, `pre` and `post` scripts in
   `.tcw/hooks/`) and anything the plugin's and library's users need lives
   elsewhere; the note that `.tcw/hooks/` has no row because the map covers
   Markdown only, and what it holds (`require_artifact.py`, and
   `commit-item-after-move.sh` if Step 1 said move it; if not, that
   `docs/guide/examples/` is the hook script's place until a later item moves
   it); and `## The folder map`, holding exactly the table in Design 2 with its
   seven columns, followed by the explanations Design 2 gives after the table
   (why `docs/guide/**`, the per-skill rows, `examples/**`, `tests/**` and
   `evals/**`). Write paths that do not exist yet as code (in backticks), not as
   links, so the Step 3 link check stays green; Step 10 turns the ones that
   then exist into links where a link helps the reader.
2. In `tests/test_documentation_layout.py`, add the parts of Design 3 that do
   not depend on the moves:
   - a parser that finds the table under `## The folder map` and returns each
     row's backticked pattern from the first column;
   - a matcher on the whole path from the repository root, where `*` is any
     characters but `/` and `**` is any characters including `/`, and nothing
     else is special;
   - a function that, given the rows and a list of paths, returns the paths
     matching no row, the paths matching more than one (with the patterns),
     and the rows matching no path.
   Unit tests, on made-up input: a map with no `## The folder map` heading
   fails naming the missing heading; a row whose first column has no
   backticked pattern fails naming that row; with the real map's rows,
   `docs/stray.md`, `docs/migration-guide-4.X-to-5.0.0.md` and
   `skills/new-skill/references/x.md` each match no row; `README.md` matches
   and `tests/cli/README.md` does not match the `README.md` row; adding a row
   `docs/**` makes `docs/guide/cli.md` match two rows, naming both patterns; a
   row `nothing/**` is reported as matching no path.
   The repository-wide checks (every real file matches one row; every row
   matches a real file) are **not** added yet: they can only pass once the
   files are moved (Step 10).

TCW-197 later adds its ownership rules to this document; leave its headings
to it.

**Done when:** the suite passes, including the new unit tests, and commit
"TCW-195: write the documentation layout rules and the folder-map parser".

### Step 5 — Move this repository's prompt files and hook scripts into `.tcw/` (one commit)

This is the step Design 13.2 requires to be one commit: the configuration's
bindings and `pre` commands change together with the files they name.

Moves, each with `git mv` (Design 4, 5a, and 5 if Step 1 said yes):

- `docs/lifecycle/{abstraction,harness,implementation,review}.md` →
  `.tcw/prompts/lifecycle/`
- `docs/lifecycle/templates/{spec,spec-bug}.md` →
  `.tcw/prompts/lifecycle/templates/`
- `docs/procedures/create-work.md` → `.tcw/prompts/procedures/create-work.md`
- `scripts/require_artifact.py` → `.tcw/hooks/require_artifact.py`
- if moving: `docs/guide/examples/commit-item-after-move.sh` →
  `.tcw/hooks/commit-item-after-move.sh`

Then remove the emptied folders `docs/lifecycle/`, `docs/procedures/` (and
`docs/guide/examples/` if the hook script moved).

References changed in the same step:

- `.tcw/tcw-config.yaml`: the seven `file:` bindings; the three
  `python scripts/require_artifact.py …` commands become
  `python .tcw/hooks/require_artifact.py …`; if moving, the `post:` command at
  the `&commit-after-move` anchor becomes
  `sh .tcw/hooks/commit-item-after-move.sh`.
- Links inside the moved prompt files (Design 10.4): `harness.md`'s
  `../../skills/work/SKILL.md` → `../../../skills/work/SKILL.md`; the spec
  templates' link to the use-cases document points at
  `../../../../docs/use-cases.md` for now (Step 6 changes it again) and its
  visible text shows the same path. Their `../abstraction.md` links still
  resolve.
- `AGENTS.md`: the stage table, the prime-directive link, and if moving the
  hook sentence.
- `README.md`: the documentation-index row for the abstraction rules, and the
  three links in "How work is tracked here" (these lines move to
  `CONTRIBUTING.md` in Step 9). TCW-192 also edits `README.md`.
- `docs/use-cases.md`: its links to `lifecycle/…` files, and, if moving, the
  two lines naming the hook script's path.
- `docs/guide/configuration.md`: if moving, the link target at the hook
  script example (link target only; TCW-196 rewrites that section).
- Comments: `tcw/store/base.py:3`, `tcw/store/fs.py:7`,
  `tests/recordlayout.py:6`, `tests/test_falsification_rule.py:69`.
- Tests reading these files by path: `tests/test_docs_describe_3_0.py`
  (`owned_paths()`, `test_the_scans_read_exactly_the_owned_documents`,
  `ABSTRACTION`, the heading list near line 332, the reads near lines 355 and
  476, and, if moving, the hook script in `test_a_new_document_exists`);
  `tests/test_falsification_rule.py:74`; `tests/test_repo_lifecycle.py`
  (`TEMPLATES`, `test_every_hook_script_exists`, and the Step 3 sentence
  table's paths); `tests/test_require_artifact.py` (docstring and `SCRIPT`);
  if moving, `tests/test_git_example.py` (docstring and `SCRIPT`).
- Not changed: `tests/test_migration_guide.py` lines 222, 224 and 797-799, the
  two frozen configurations, the 2.8 to 3.0 guide and the migration log
  (Non-goals; Design 5 and 5a).

**Done when:** the suite passes in the worktree, which includes Step 3's
composed-prompt test (each stage still carries each file's sentence, per tag),
`test_every_bound_file_exists_and_is_not_empty`,
`test_every_hook_script_exists`, `tests/test_require_artifact.py` (with
`test_no_spec_refuses_the_move`) and, if moving, `tests/test_git_example.py`;
`.venv/bin/tcw work lifecycle` (from the worktree root) shows
`python .tcw/hooks/require_artifact.py spec` as `plan`'s `pre`, both
`require_artifact.py` commands as `implement`'s, and, if moving,
`sh .tcw/hooks/commit-item-after-move.sh` as every `post:`; Step 3's link check
is green; and everything above is **one** commit, "TCW-195: move this
repository's stage prompts and hook scripts into .tcw/", whose
`git show --stat` lists `.tcw/tcw-config.yaml` and the renamed files
(criterion 13).

### Step 6 — Move the contributor documents

Files: `git mv docs/releasing.md docs/development/releasing.md`;
`git mv docs/use-cases.md docs/development/use-cases.md`.

References:

- `.tcw/tcw-config.yaml`: the documentation entry `path: docs/use-cases.md`
  becomes `docs/development/use-cases.md`; `tests/test_repo_lifecycle.py`'s
  `DOCUMENTATION` set follows.
- `AGENTS.md`: the use-cases link.
- `README.md`: the `docs/releasing.md` link in "Releasing".
- The spec templates in `.tcw/prompts/lifecycle/templates/`: the use-cases link
  becomes `../../../../docs/development/use-cases.md`, visible text included
  (Design 10.4). Other prose naming `use-cases.md` without a path stays.
- Links inside the moved use-cases document, recomputed one folder deeper
  (`../CLAUDE.md` → `../../CLAUDE.md`, `guide/…` → `../guide/…`, links to the
  prompt files and the upgrade guides). The `v5` branch also edits this file;
  git follows the rename when `v5` merges.
- Any other link to either file that `git grep` finds outside `docs/work/`,
  `docs/changelogs/` and `docs/release-notes/`.

**Done when:** the suite passes (the link check proves every link resolves),
`.venv/bin/tcw validate` passes from the worktree root, and commit
"TCW-195: move the release runbook and the use cases into docs/development/".

### Step 7 — Move the history

Files: `git mv docs/plan docs/development/history/plan` (six files);
`git mv docs/tcw-3.0-migration-log.md docs/development/history/tcw-3.0-migration-log.md`.

References:

- Links inside the phase plans, one folder deeper: `../lifecycle/…` to the new
  prompt-file paths, `../../AGENTS.md` → `../../../AGENTS.md`, and any other
  link the link check reports. Links between the phase plans stay as written.
- The migration log's link to the 2.8 to 3.0 guide, recomputed (Step 8 changes
  it again).
- Step 3's link-check exceptions, if any remain, now name
  `docs/development/history/plan/phase-6-beyond.md`.
- `tests/test_documented_cli_surface.py` `ARCHIVAL`: `docs/plan/` and
  `docs/tcw-3.0-migration-log.md` are replaced by `docs/development/history/`.
- `README.md`: the `docs/plan/` link in "How work is tracked here" points at
  the new folder (it moves to `CONTRIBUTING.md` in Step 9); "Further Reading"
  drops its `docs/plan/` line (Design 9).

**Done when:** the suite passes (in particular
`tests/test_documented_cli_surface.py`, which would fail if the history were
no longer treated as archival), and commit "TCW-195: move the phase plans and
the 3.0 migration log into docs/development/history/".

### Step 8 — Move the upgrade guides, then leave a pointer at every old path (two commits)

**Why two commits.** `git log --follow` finds a rename only where the old path
was deleted. If the commit that moves a guide also writes a pointer file at
the old path, git sees a changed file and a new file, and the moved guide's
history stops at the move, failing criterion 3. So the move and the pointers
are separate commits; the suite is run and must pass only after the second.

**8a, commit 1 — the move.** `git mv` all nine `docs/migration-guide-*.md` to
`docs/upgrading/`, keeping their names. In the same commit:

- Links inside the moved guides, one folder deeper: `guide/…` → `../guide/…`,
  `../README.md` → `../../README.md`, `../skills/…` → `../../skills/…`, and
  any other the link check reports. Links between guides stay as written.
- `tcw/store/base.py`: `MIGRATION_GUIDE = "docs/upgrading/migration-guide-2.8-to-3.0.0.md"`.
  This is the item's one change to TCW's code. From here on, the lifecycle is
  driven as Step 1's second answer decided.
- The tests that assert the message (Design 8): each asserts the new path and
  that `docs/migration-guide-2.8-to-3.0.0.md` no longer appears in the
  message: `tests/config/test_personal_merge.py`,
  `tests/migrate/test_migrate_config.py`,
  `tests/test_capabilities_cli_contract.py`, `tests/test_object_folders.py`,
  `tests/test_validate_command.py`, `tests/work/test_cli_config.py`,
  `tests/work/test_fs_backend.py`, `tests/work/test_nested_items.py`,
  `tests/work/test_validate_work.py` (two places). Note that
  `"docs/migration-guide-2.8-to-3.0.0.md"` is a substring of nothing in the
  new path, so "not in" is a real check.
- `GUIDE_REL` in `tests/test_migration_guide.py` and
  `tests/test_migration_guide_4_0.py`, and the latter's docstring (line 10).
- `tests/test_documented_cli_surface.py` `ARCHIVAL`: add `docs/upgrading/`;
  keep `docs/migration-guide-`, which the pointer files will still match.
- `README.md`'s documentation index links, and
  `tests/test_docs_describe_3_0.py`'s
  `test_the_documentation_index_links_the_guides_it_must` list, both to the
  new paths. TCW-192 also edits `README.md`.
- Links in the guides that stay (Design 10.5): `docs/guide/cli.md` (two),
  `configuration.md` (two), `jira.md` (two), `linking-and-validation.md`,
  `multi-repo.md`. TCW-192 also edits these files; TCW-196 also edits
  `configuration.md`.
- The fourteen capability records: the ten whose link target changes
  (`get-a-suggestion-for-a-mistyped-command`, `list-connected-projects`,
  `provision-declared-stores`, `rely-on-one-output-contract`,
  `scaffold-the-doc-trees`, `read-a-work-item`,
  `browse-capabilities-by-status`, `manage-blocking-relations`,
  `show-the-effective-configuration`, `browse-the-term-forest`), and the four
  whose quoted message changes (`validate-a-project`,
  `validate-capabilities`, `configure-the-work-lifecycle`,
  `override-the-team-configuration-for-myself`; these are the four declared in
  this item's `capabilities.yaml`). TCW-196 also edits
  `configure-the-work-lifecycle`.
- Text naming the 3.x to 4.0 guide's path, GitHub address included:
  `skills/setup/references/project.md`, `skills/work/SKILL.md`,
  `skills/configure/references/projects.md`.
- The migration log's link (from Step 7) to its new target.
- Not changed: every `docs/release-notes/v*.md` and `docs/changelogs/v*.md`;
  `tests/test_upcoming_entries.py`; `tests/test_docs_describe_4_0.py:143`
  (made-up text in a test of the 3.x-vocabulary allowance, which matches the
  guide's file name, not its folder).

At this commit the link check fails on the released notes' links to the old
paths. That is expected and is fixed by the next commit; say so in the commit
message.

**8b, commit 2 — the pointers.** At each of the nine old paths, a new file
holding one sentence and one link to `upgrading/<same name>`, for example:
"This guide has moved to [docs/upgrading/migration-guide-2.8-to-3.0.0.md](upgrading/migration-guide-2.8-to-3.0.0.md)."

**Done when:** after 8b the suite passes, including the link check over the
released notes; `git log --follow --oneline docs/upgrading/<each guide>`
lists commits from before 8a; `git diff main -- 'docs/release-notes/v*.md' 'docs/changelogs/v*.md'`
prints nothing; and `.venv/bin/tcw validate` in a scratch project with
`- builtin: true` under a stage's `prompt:` names
`docs/upgrading/migration-guide-2.8-to-3.0.0.md`. Commit messages: "TCW-195:
move the upgrade guides into docs/upgrading/" and "TCW-195: leave a pointer at
each old upgrade-guide path".

### Step 9 — `CONTRIBUTING.md`, and the README without its Development section

Files: `CONTRIBUTING.md` (new), `README.md`, `.tcw/tcw-config.yaml`,
`tests/test_repo_lifecycle.py`.

1. Move README's "Setting up", "Running the tests", "How work is tracked
   here", "Measuring the skill layer" and "Releasing" into a new
   `CONTRIBUTING.md`, in that order, text unchanged except link targets
   recomputed for the file's place (it sits at the root, as README does, so
   most do not change). TCW-192 also edits `README.md`.
2. In `README.md`: delete `## Development`; "Reporting problems" and "License"
   become `## Reporting problems` and `## License`; add `## Contributing` with
   one paragraph linking `CONTRIBUTING.md`; update the "Contents" list to the
   new headings.
3. `.tcw/tcw-config.yaml` documentation entries (Design 11): `README.md`'s
   description drops "and contributor setup" and says contributor material is
   in `CONTRIBUTING.md`; new entry `CONTRIBUTING.md`, trigger
   `Contributor-Workflow-Change`; new entry
   `docs/development/documentation.md`, trigger
   `Documentation-Layout-Change`, with the descriptions Design 11 gives.
   `tests/test_repo_lifecycle.py`'s `DOCUMENTATION` set gains both.

**Done when:** the suite passes (in particular
`test_every_contents_link_points_at_a_readme_heading` and the link check),
`.venv/bin/tcw validate` passes, `.venv/bin/tcw work docs` from the worktree
lists the two new entries, and commit "TCW-195: move contributor material
from the README into CONTRIBUTING.md".

### Step 10 — Turn on the repository-wide checks

File: `tests/test_documentation_layout.py`, `docs/development/documentation.md`.

1. **Every Markdown file matches exactly one row** (Design 3, rule 1), over the
   `git ls-files --cached --others --exclude-standard -- '*.md'` listing,
   `CLAUDE.md` included. A failure names the file, or the file and both
   patterns.
2. **Every row matches at least one file** (Design 3, rule 2).
3. **No live file names a moved path** (criterion 10): run the criterion's
   `git grep` pattern, outside the folders it lists, and fail on any hit that
   is not a listed exception. The exceptions are matched by the text of the
   line, each with its reason: `tests/test_migration_guide.py`'s four
   assertions about the 2.8 to 3.0 guide's text,
   `tests/test_capabilities_cli_contract.py`'s made-up `docs/plan/x.md`, and,
   only if TCW-196 has not landed, the six user-project example paths. A listed
   exception that matches no line fails the test (so it cannot go stale).
4. In `docs/development/documentation.md`, turn the code-formatted paths from
   Step 4 that now exist into links where that helps the reader.
5. Mutation checks for criterion 2, each undone afterward, with the output
   kept for the implement record: create an unstaged `docs/stray.md`, then
   `docs/migration-guide-4.X-to-5.0.0.md`, then
   `skills/new-skill/references/x.md`, and confirm each fails naming the file;
   add a row `` `docs/**` `` to the map and confirm the failure names both
   patterns; add a row `` `nothing/**` `` and confirm the failure names the row.
   Also add a line naming `docs/lifecycle/abstraction.md` to a scratch file,
   and confirm check 3 fails on it.

**Done when:** the suite passes, every mutation went red for the stated reason
and is undone, and commit "TCW-195: check that every Markdown file has
exactly one place in the folder map".

### Step 11 — Release-notes and changelog entries, and the documentation sync

Files: `docs/release-notes/upcoming/TCW-195-write-the-documentation-layout-rules-and-folder-map-test-them-and-move-the-files-that-break-them.md`,
`docs/changelogs/upcoming/TCW-195-write-the-documentation-layout-rules-and-folder-map-test-them-and-move-the-files-that-break-them.md`
(both new, named by the item's folder name), plus any file the sync below
finds stale.

1. Release notes (Design 14), plain language: the upgrade guides moved to
   `docs/upgrading/`; the old addresses still lead there; the message that
   names the 2.8 to 3.0 guide prints its new path.
2. Changelog: the same under `## Changed`; under `## Internal`, the prompt
   files into `.tcw/prompts/`, `require_artifact.py` (and, if moved, the
   commit hook) into `.tcw/hooks/`, the new `CONTRIBUTING.md`,
   `docs/development/` with its rules document, history and folder-map test.
3. Invoke the `documentation-sync` skill and work through the block below.

**Done when:** `tests/test_upcoming_entries.py` and the whole suite pass, and
commit "TCW-195: release notes, changelog and documentation sync".

## Documentation Sync

Each documentation entry in `.tcw/tcw-config.yaml`, evaluated for this change:

| Entry | Fires? | What to do |
| --- | --- | --- |
| `README.md` (Public-API) | Yes | Restructured in Step 9; guide and abstraction links in Steps 5, 7, 8. Its own description changes (Step 9). Check the whole file reads correctly afterward. |
| `docs/guide/jira.md` (Jira-Change) | No | Nothing about Jira changes. Its two upgrade-guide links are repointed in Step 8 as plain link fixes. |
| `docs/guide/<topic>.md` (Guide-Topic-Change) | Only as link fixes | No guide's topic changes. `cli.md`, `configuration.md`, `linking-and-validation.md` and `multi-repo.md` get new link targets (Steps 5 and 8). |
| `docs/release-notes/upcoming/<folder>.md` (Public-API) | Yes | Step 11. |
| `docs/changelogs/upcoming/<folder>.md` (Any-Code-Change) | Yes | Step 11. |
| `examples/<setup>/README.md` (Public-API) | No | No example names a moved path (checked with `git grep` on 2026-12-11); Step 10's check would catch one. |
| `skills/<component>/SKILL.md` (Skill-Driven-Component) | Text only | `skills/work/SKILL.md` names the 3.x to 4.0 guide's path (Step 8). No component's behavior changes. |
| `skills/configure/references/<document>.md` (Configuration-Key-Change) | No | No configuration key changes. `projects.md`'s guide path is updated in Step 8 as text naming a moved file. |
| `docs/use-cases.md` → `docs/development/use-cases.md` (Project-Setup-Change) | No | No setup's behavior changes (spec, "Use cases"). The file moves (Step 6) and its links follow. |
| New: `CONTRIBUTING.md` (Contributor-Workflow-Change) | Created here | Step 9. |
| New: `docs/development/documentation.md` (Documentation-Layout-Change) | Created here | Steps 4 and 10. |

## Step 12 — Final check in the worktree

No file changes.

1. `.venv/bin/pytest` from the worktree root, bare: passes (criterion 12).
2. `.venv/bin/tcw validate`: passes (criterion 11).
3. Criterion 3: `git ls-files docs/lifecycle docs/procedures docs/plan` prints
   nothing; `docs/releasing.md`, `docs/use-cases.md`,
   `docs/tcw-3.0-migration-log.md` and `scripts/require_artifact.py` do not
   exist; `git log --follow --oneline` on each moved file shows commits from
   before its move.
4. Criterion 6: `git diff main -- 'docs/release-notes/v*.md' 'docs/changelogs/v*.md'`
   prints nothing; `ls docs/*.md` lists only the nine pointer files.
5. Criterion 13: `git show --stat` of Step 5's commit lists
   `.tcw/tcw-config.yaml` and the renamed files.
6. `git diff main --stat -- docs/work` prints nothing (the branch did not touch
   any item folder).

**Done when:** all six hold; the results go in the implement record.

## Step 13 — Implement record and review

In the **primary checkout's** item folder, write the implement record the
implement stage asks for: the branch and worktree used (criterion 13), Step 0
and Step 1's answers, each step's commit, the mutation-check results, and
anything not done. Then move the item to `review` as Step 1's second answer
decided (`tcw work advance TCW-195` from the primary checkout, or by hand).
Reviewers read the change with `git diff main...TCW-195`.

**Done when:** the record is written and the item is at `review`.

## Step 14 — Merge (checkpoint)

Only after review accepts, and with the user's go-ahead (the implement stage
says to merge only after completion or on explicit request, and the QA plan's
environment is a checkout after the merge, so the merge must come before
`qa`):

1. In the worktree: `git rebase main`. Expected conflicts: `README.md` and
   `docs/guide/*.md` (TCW-192, if it gained commits since Step 2),
   `docs/guide/configuration.md`,
   `docs/capabilities/work/configure-the-work-lifecycle/description.md` and
   `skills/configure/references/work.md` (TCW-196), `.tcw/tcw-config.yaml`
   (any other item). Resolve each by keeping both changes. If TCW-196 has
   landed meanwhile, drop its six exceptions from Step 10's list (the stale
   check will name them).
2. `.venv/bin/pytest` passes on the rebased branch; Step 5's change is still
   one commit.
3. In the primary checkout: `git -C /Users/brian/Projects/TCW merge --ff-only TCW-195`.
   Then run `pytest` there, and `tcw work stage prompt spec TCW-195`,
   `… plan …`, `… implement …`, `… review …` and `tcw work procedure create-work`
   to confirm every bound file is found.
4. Remove the worktree (`git -C /Users/brian/Projects/TCW worktree remove .claude/worktrees/TCW-195`)
   and the branch, after the merge is confirmed.

Do not push; pushing and releasing stay with the user's release process.

**Done when:** `main` holds the change, the suite passes in the primary
checkout, every stage prompt composes there, and the worktree is gone.

## Verification that the tests cannot do

- **QA scenarios 1, 2 and 3** (links followed on GitHub, the nine old
  addresses showing their pointer pages, old release notes reaching the
  guides) can only be checked once the change is pushed to GitHub. Before the
  push, the link check covers the same links locally.
- **Other sessions in the primary checkout.** Nothing automated proves no
  session composed a prompt during the merge. The merge is one fast-forward;
  Step 14.3 composes every stage afterward to confirm the result.
- **The `v5` branch.** When `v5` merges after this item, its new
  `docs/migration-guide-4.X-to-5.0.0.md` will fail Step 10's coverage check by
  design; it belongs in `docs/upgrading/`, with links into it updated. This is
  for whoever merges `v5`; record it in the implement record so it is not lost.
- **Readability of the rules document** for a new contributor is a judgment;
  the reviewer reads it against the decision steps in TCW-194's design.

## Self-review against the acceptance criteria

| Criterion | Step |
| --- | --- |
| 1 rules document with the map | 4, 10 |
| 2 coverage test, its failures | 4 (unit cases), 10 (repository-wide checks and mutation runs) |
| 3 nothing left at old paths, history kept | 5, 6, 7, 8 (two commits for `--follow`), 12.3 |
| 4 composed-prompt test | 3 (written), 5 (paths updated, passes after the move) |
| 5 hook script moved, or not | 1 (decision), 5 |
| 6 pointer files, released notes unchanged | 8b, 12.4 |
| 7 message path and its tests | 8a |
| 8 CONTRIBUTING.md and README | 9 |
| 9 link check | 3 (written), every later step keeps it green |
| 10 no live file names a moved path | 10.3, 14.1 |
| 11 documentation entries, `tcw validate` | 6, 9, 12.2 |
| 12 whole suite as CI runs it | every step, 12.1, 14.2 |
| 13 one commit, in a worktree | 2, 5, 12.5, 13 |
| 14 release notes and changelog | 11 |
| 15 `require_artifact.py` bindings, refusal kept, rule written | 4 (rule), 5 (move and checks) |

Every step traces to at least one criterion: Step 0 and Step 1 to the blocker
and to criterion 5; Step 2 to criterion 13; Steps 12 to 14 to criteria 3, 6,
12 and 13 and to Design 13. Names used throughout: the worktree is
`.claude/worktrees/TCW-195` on branch `TCW-195`; the new test file is
`tests/test_documentation_layout.py`.
