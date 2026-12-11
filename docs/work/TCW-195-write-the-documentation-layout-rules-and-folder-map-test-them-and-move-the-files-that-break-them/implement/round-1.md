# Implement round 1

Worked in the git worktree `.claude/worktrees/impl-195` on branch `impl-195`,
made from `main` at `bb6096bc`, with its own virtual environment (`.venv`,
`pip install -e '.[dev]'`); `.venv/bin/python -c "import tcw"` printed the
worktree's `tcw/__init__.py`. Every `pytest` and `tcw` below was run from that
environment with the worktree as the current folder. Nothing was changed in
the primary checkout except this round, which is left uncommitted for the
lead session (criterion 13: the work was done in a worktree).

The branch changes `tcw/` (comments in `tcw/store/base.py` and
`tcw/store/fs.py`, and `MIGRATION_GUIDE`). Only in the worktree: the `tcw`
the lead session drives the lifecycle with, from the primary checkout, is not
the code under change until the merge. As decided on 2026-12-11, the item's
moves are the lead session's, with `tcw work advance` from the primary
checkout; no move was made by hand and no `tcw work advance`, `discard`,
`new` or `edit` was run here.

## What was done, by plan step

0. **Preconditions.** `git pull --ff-only` in the primary checkout: "Already
   up to date". TCW-192 no longer blocks this item (user's decision,
   2026-12-11); its plan landed on `main` (`c21497fa`) during this round, its
   implementation has not. TCW-196 had landed on `main` before the worktree was
   made, so none of criterion 10's six "example paths for a user's own
   project" exceptions exist, and none is listed. TCW-197 has not landed.
   The item was already at `implement` (moved by the lead).
1. **Checkpoint questions.** Answered by the user on 2026-12-11 (plan's
   decision block): the hook script moves to `.tcw/hooks/`; items move with
   `tcw work advance` from the primary checkout, by the lead session only.
2. **Worktree.** As above. Baseline, bare `pytest` from the worktree root with
   `.venv/bin` first on PATH, before any change: **9104 passed, 115 skipped**
   (20 min 30 s).
3. **`f2f28ce4` Pin the composed prompts and check every link.**
   - `tests/test_repo_lifecycle.py`: a `SENTENCES` table, one sentence per
     bound file written beside its path; tests that each sentence occurs
     exactly once in its file, that the table names exactly the files the
     configuration binds, that `spec` (untagged and `bug`), `plan`,
     `implement` and `review`, composed offline with `stage_prompt`, carry the
     sentence of every file they bind, that `spec` carries `spec-bug.md` and
     not `spec.md` for a `bug` item and the reverse otherwise, and that the
     `create-work` procedure (`procedure_prompt`) carries its file. The item
     passed is a `SimpleNamespace` with `tags` and `slug`. No Jira access.
   - New `tests/test_documentation_layout.py` with the permanent link check
     over every Markdown file `git ls-files --cached --others
     --exclude-standard` lists outside `docs/work/`, and a check that each
     listed known-broken link still occurs. It found exactly the two links
     the spec predicted, in `phase-6-beyond.md`, to
     `../work/active/2026-06-19-cross-node-recursion-work-spec-2/` and
     `...-skill-layer-capabilities-process-work-spec-3/`. No folder under
     `docs/work/` holds either item (those 2026 work folders were deleted on
     completion; `git log` shows them only in history), so both are listed as
     known exceptions, keyed by file and target, with that reason.
   - Both new test groups passed on their first run, so each was broken:
     changing the `review.md` sentence to "# Review rules for some other
     repository" failed with `docs/lifecycle/review.md does not hold its
     sentence exactly once` and `review (tags []) does not carry
     docs/lifecycle/review.md`; a scratch `docs/guide/scratch-mutation.md`
     linking `no-such-file.md` failed with
     `docs/guide/scratch-mutation.md:1: no-such-file.md: no such file`. Both
     undone.
4. **`32540b30` The rules document and the folder-map parser.**
   `docs/development/documentation.md`: the four questions each file's place
   answers, the five decision steps from TCW-194's design, what "subject: this
   repository" means, the configuration reference as the one named exception,
   the rule for files TCW reads on this repository's behalf (`.tcw/prompts/`,
   `.tcw/hooks/`, and why `.tcw/hooks/` has no row), `## The folder map` with
   exactly the 35 rows of Design 2, and the explanations after it. The parser,
   whole-path matcher and coverage function, with unit tests on made-up input
   (missing heading, row without a backticked pattern, the three misplaced
   paths, whole-path matching, a `docs/**` row naming both patterns, a
   `nothing/**` row reported).
5. **`98b8d641` Prompt files and hook scripts into `.tcw/`, in one commit.**
   `git mv` of the six `docs/lifecycle/` files to `.tcw/prompts/lifecycle/`,
   `docs/procedures/create-work.md` to `.tcw/prompts/procedures/`,
   `scripts/require_artifact.py` and
   `docs/guide/examples/commit-item-after-move.sh` to `.tcw/hooks/`; the three
   emptied folders removed. In the same commit: the seven `file:` bindings,
   the three `require_artifact.py` commands and the `&commit-after-move`
   command in `.tcw/tcw-config.yaml`; `harness.md`'s link to the work skill;
   the spec templates' use-cases link, visible text included; `AGENTS.md`
   (stage table, hook sentence, prime-directive link); `README.md`;
   `docs/use-cases.md` (links, visible text, and the hook path);
   `docs/guide/configuration.md` (the hook link, visible text included); the
   comments in `tcw/store/base.py`, `tcw/store/fs.py`,
   `tests/recordlayout.py`, `tests/test_falsification_rule.py`; and the tests
   that read these files by path. `git show --stat 98b8d641` lists
   `.tcw/tcw-config.yaml` and every renamed file. `tcw work lifecycle` shows
   `python .tcw/hooks/require_artifact.py spec` as `plan`'s `pre`, both
   `require_artifact.py` commands as `implement`'s, and
   `sh .tcw/hooks/commit-item-after-move.sh` as every `post:`.
6. **`b74cfef1` Release runbook and use cases into `docs/development/`.**
   The documentation entry's path and `DOCUMENTATION` follow; `AGENTS.md`'s
   and the README's links; the spec templates' use-cases link (now
   `../../../../docs/development/use-cases.md`, visible text included); the
   use-cases document's own links, one folder deeper. `tcw validate`: 0
   errors.
7. **`6cc69bd4` Phase plans and the 3.0 migration log into
   `docs/development/history/`.** Links recomputed; `ARCHIVAL` gains
   `docs/development/history/` in place of `docs/plan/` and the log's own
   path; README's design-history link repointed and its Further Reading
   `docs/plan/` line dropped.
8. **`dfeab8b1` and `2a394178` Upgrade guides, then pointers.** All nine
   guides `git mv`'d to `docs/upgrading/`; their links one folder deeper;
   `MIGRATION_GUIDE` is `docs/upgrading/migration-guide-2.8-to-3.0.0.md`; the
   message tests assert the new path, and the substring ones
   (`test_personal_merge`, `test_migrate_config`, `test_validate_command`,
   `test_cli_config`, `test_validate_work`, `test_capabilities_cli_contract`)
   now also assert the old path is absent (the others compare the whole
   message, which already excludes it); `GUIDE_REL` in both guide tests and
   the 4.0 guide test's docstring; `ARCHIVAL` gains `docs/upgrading/` and
   keeps `docs/migration-guide-` for the pointers; README's index and its
   test; the guides that stay; the fourteen capability records; the three
   skills; the migration log's link. The second commit writes one pointer
   file at each old path ("This guide has moved to [docs/upgrading/<name>](upgrading/<name>).").
   `git log --follow` on each moved guide lists 3 to 39 commits, all from
   before the move. `git diff main...impl-195` over `docs/release-notes/v*.md`
   and `docs/changelogs/v*.md` prints nothing. `tcw validate` in a scratch
   project with `- builtin: true` under `spec.prompt` prints "…See
   docs/upgrading/migration-guide-2.8-to-3.0.0.md".
9. **`b16cd9be` CONTRIBUTING.md.** README's five contributor subsections moved
   to `CONTRIBUTING.md` in order, text unchanged, as `##` sections under a
   short title and introduction; README has `## Contributing` (one paragraph,
   links the file), `## Reporting problems` and `## License`, and its
   Contents list follows. The `README.md` entry's description and the two new
   entries (Design 11), with `DOCUMENTATION` following. `tcw work docs` lists
   both new entries; `tcw validate`: 0 errors.
10. **`a6d84837` The repository-wide checks.** Every Markdown file matches
    exactly one row, every row matches a file, and no live file names a
    moved path (criterion 10's pattern through `git grep --untracked`,
    outside the history folders, the frozen configurations and the test file
    itself), with five listed exceptions matched by file and line text, each
    with its reason, and a stale-exception check. `.claude/worktrees/` added
    to `.gitignore`. Links added in the rules document to the paths that now
    exist. Mutation runs, each undone:
    - unstaged `docs/stray.md`: `docs/stray.md: matches no row of the folder
      map in docs/development/documentation.md`;
    - unstaged `docs/migration-guide-4.X-to-5.0.0.md`: the same message for
      that file;
    - unstaged `skills/new-skill/references/x.md`: the same message for that
      file;
    - a `docs/**` row: `docs/capabilities/capabilities/add-a-capability/description.md:
      matches more than one row: docs/capabilities/**, docs/**` (and every
      other file under `docs/`);
    - a `nothing/**` row: `rows of the folder map that match no file:
      ['nothing/**']`;
    - an untracked `scratch-moved.txt` naming `docs/lifecycle/abstraction.md`:
      `lines naming a moved path: scratch-moved.txt: See
      docs/lifecycle/abstraction.md.`
11. **`b789dfd3` Release notes, changelog, documentation sync.** The two
    entry files named by the item's folder name, and one wording fix in
    `docs/guide/configuration.md` (below).

## Tests

Run just now, bare `pytest` from the worktree root with `.venv/bin` first on
PATH, at `b789dfd3`: **9142 passed, 115 skipped in 1152.75s**, exit 0 (38 more
than the baseline: the new tests). `.venv/bin/tcw validate` from the worktree
root: `0 errors, 0 warnings, 0 unresolved`.

Step 12's checks: `git ls-files docs/lifecycle docs/procedures docs/plan`
prints nothing; `docs/releasing.md`, `docs/use-cases.md`,
`docs/tcw-3.0-migration-log.md` and `scripts/require_artifact.py` do not
exist; `git log --follow` on each moved file shows its history from before the
move; `ls docs/*.md` lists only the nine pointer files; `git diff
main...impl-195 -- docs/work` prints nothing.

## Documentation entries

- `README.md` [Public-API]: fired. Restructured (Step 9); its links follow
  the moves (Steps 5, 7, 8); its entry's description updated.
- `docs/guide/jira.md` [Jira-Change]: does not fire. Its two upgrade-guide
  links were repointed as link fixes.
- `docs/guide/<topic>.md` [Guide-Topic-Change]: link fixes only in `cli.md`,
  `configuration.md`, `jira.md`, `linking-and-validation.md`,
  `multi-repo.md`. In `configuration.md`'s "The commit hook" the sentence
  "copy it into your own repository as `.tcw/hooks/commit-item-after-move.sh`"
  now followed a link showing that same path, so it reads "copy it into your
  own repository at the same path, `.tcw/hooks/`".
- `docs/release-notes/upcoming/<folder>.md` [Public-API]: fired; written.
- `docs/changelogs/upcoming/<folder>.md` [Any-Code-Change]: fired; written.
- `examples/<setup>/README.md` [Public-API]: does not fire; no example names
  a moved path (the criterion 10 check covers `examples/`).
- `skills/<component>/SKILL.md` [Skill-Driven-Component]: no component
  changed; `skills/work/SKILL.md`'s text naming the 3.x to 4.0 guide's path
  was updated.
- `skills/configure/references/<document>.md` [Configuration-Key-Change]: no
  key changed; `projects.md`'s guide path updated as text.
- `docs/development/use-cases.md` [Project-Setup-Change]: does not fire; the
  file moved and its links follow.
- New `CONTRIBUTING.md` [Contributor-Workflow-Change] and
  `docs/development/documentation.md` [Documentation-Layout-Change]: created
  by this change.

## What the plan or spec got wrong

- **Worktree and branch names.** The plan names `.claude/worktrees/TCW-195`
  on branch `TCW-195`; the lead session asked for `impl-195` for both.
- **Precondition on TCW-192** (Step 0.2) and the Step 1 checkpoint were
  replaced by the user's decisions of 2026-12-11, as the decision blocks at the
  top of the spec and plan record.
- **A suite run after every step.** The plan asks for the whole suite at the
  end of each step. With one run taking about 20 minutes, each step was
  checked with the test files it touches (and `tcw validate` where the plan
  asks), and the whole suite was run as CI runs it at the start and at the
  end. Nothing failed in the end run that a per-step run had missed.
- **Step 5 broke the phase plans' links before Step 7 moved them.** The plan
  says the phase plans' `../lifecycle/…` links are recomputed in Step 7, but
  Step 3's link check fails as soon as Step 5 moves the files, so Step 5 also
  repointed them (to `../../.tcw/prompts/lifecycle/…`), and Step 7 recomputed
  them one level deeper again. Only link targets changed; the history's text
  still names `docs/lifecycle/…`, which criterion 10 allows there.
- **The two known-broken links were recomputed** when `phase-6-beyond.md`
  moved, to `../../../work/active/…`, keeping what they meant; the exceptions
  name the new file and targets.
- **Criterion 10's check excludes its own test file.** The listed exception
  texts (for example `Planning doc: docs/plan/x.md`) are themselves lines
  naming a moved path, so `tests/test_documentation_layout.py` is excluded
  from the search, with that reason in the code. The check uses `git grep
  --untracked`, so a new unstaged file is caught (the scratch-file mutation
  above), which plain `git grep` would miss.
- **A blanket replacement over-reached once, and was corrected before the
  commit was kept.** Replacing `docs/migration-guide-` repository-wide in
  Step 8a also rewrote three lines of the migration log's text (not links),
  the pointer rows of the folder map and its tests, and `ARCHIVAL`'s pointer
  entry. The log's text and the map were restored (history is moved
  unedited, Non-goals), and `ARCHIVAL` was set to `docs/upgrading/` plus
  `docs/migration-guide-`, as the spec says.
- **Visible link text naming an old path was updated, not only targets**, in
  `docs/use-cases.md` (now `docs/development/use-cases.md`, five
  `lifecycle/…` links) and `docs/guide/configuration.md` (the hook script),
  for the reason Design 10.4 gives for the spec templates: a reader would
  otherwise be told a place that does not exist.
- **`AGENTS.md`'s stage table** keeps its content but its column padding no
  longer lines up, since the paths are longer. Formatting is not checked in CI
  (spec, Risks); left as is rather than reformatting the whole table.
- **CONTRIBUTING.md's sections are `##`, not `###`**: they are the top level
  of the new file. A one-line title and introduction were added, since the
  original "This section is for working on TCW itself." no longer fit.

## Records changed

- Capability records, declared in this item's `capabilities.yaml` (message
  quote changes): `cli/validate-a-project`,
  `capabilities/validate-capabilities`, `work/configure-the-work-lifecycle`,
  `cli/override-the-team-configuration-for-myself`.
- Capability records with only a link target changed (not declared, Design
  10.5): `get-a-suggestion-for-a-mistyped-command`, `list-connected-projects`,
  `provision-declared-stores`, `rely-on-one-output-contract`,
  `scaffold-the-doc-trees`, `read-a-work-item`, `browse-capabilities-by-status`,
  `manage-blocking-relations`, `show-the-effective-configuration`,
  `browse-the-term-forest`.
- No taxonomy changes.

## For the items that follow

- **The `v5` branch** adds `docs/migration-guide-4.X-to-5.0.0.md` at the top
  of `docs/`. When it merges after this item, `test_every_markdown_file_matches_exactly_one_row`
  fails on it by design: move it to `docs/upgrading/` and update the links
  into it. `v5`'s edits to `docs/use-cases.md` follow the rename to
  `docs/development/use-cases.md`.
- **TCW-192** edits `README.md` and the guides; whichever of the two merges
  second rebases. README's `## Development` is now `CONTRIBUTING.md`.
- **TCW-199** adds skills with `references/` folders: each needs its own row
  in the folder map (`skills/<name>/references/*.md`), or the coverage test
  names its files.
- **TCW-197** adds its rules to `docs/development/documentation.md`.

## Rejections answered

None: this is the first round.
