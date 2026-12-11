## Changed

- The nine `docs/migration-guide-*.md` upgrade guides moved to
  `docs/upgrading/`, keeping their file names. Each old path holds a pointer
  file with one link to the guide's new place, so released release notes,
  `docs/changelogs/v2.0.0.md`, the released skills (which name the 3.x to 4.0
  guide by its GitHub address on `main`) and outside links keep resolving; no
  released note was edited.
- `MIGRATION_GUIDE` in `tcw/store/base.py`, printed by the 2.x-leftover
  errors from `tcw/config.py`, `tcw/migrate/config.py`, `tcw/object_folders.py`,
  `tcw/store/fs.py` and `tcw/work/config.py`, is now
  `docs/upgrading/migration-guide-2.8-to-3.0.0.md`. The tests that check the
  message also check that the old path is gone. The four capability records
  that quote the message follow, as do the skills that name the 3.x to 4.0
  guide's path.

## Internal

- New `docs/development/documentation.md`: the rules for where each kind of
  Markdown file in this repository goes, and a folder map giving every
  Markdown file one category. New `tests/test_documentation_layout.py` fails
  when a Markdown file matches no row of the map or more than one, when a row
  matches no file, when a link in any Markdown file outside `docs/work/`
  points at nothing, or when a live file names a path moved by this change.
- This repository's prompt files moved from `docs/lifecycle/` and
  `docs/procedures/` to `.tcw/prompts/lifecycle/` and
  `.tcw/prompts/procedures/`, and its two hook scripts,
  `scripts/require_artifact.py` and
  `docs/guide/examples/commit-item-after-move.sh`, to `.tcw/hooks/`, with the
  bindings in `.tcw/tcw-config.yaml` changed in the same commit. A new test in
  `tests/test_repo_lifecycle.py` composes each stage's prompt and the
  `create-work` procedure offline and checks each carries every file it binds,
  per tag.
- README's Development section is now `CONTRIBUTING.md`; README keeps
  "Reporting problems" and "License" and links the new file. The release
  runbook and the use cases moved to `docs/development/`, and the retired
  phase plans and the 3.0 migration log to `docs/development/history/`.
- Two documentation entries were added (`CONTRIBUTING.md`,
  `docs/development/documentation.md`), and the use-cases entry follows the
  file. `.claude/worktrees/` is ignored.
