## Changed

- `docs/guide/configuration.md`: "The `.tcw/` folder" gains a subsection,
  "Your own files in `.tcw/`", recommending `.tcw/prompts/` for `file:`
  bindings and `.tcw/hooks/` for `command:` and `generate:` scripts, with the
  suggested `lifecycle/` and `procedures/` subfolders, why the layout works
  (committed by default, paths read from the project's root, scripts run from
  it, nothing in TCW objects), that it is not required, and how it applies to
  projects in a family. The "Stages and their bindings" example binds
  `.tcw/prompts/lifecycle/spec-for-bugs.md`, `.tcw/hooks/spec-notes.sh` and
  `.tcw/hooks/notify-team.sh`; the git example copies its hook to
  `.tcw/hooks/commit-item-after-move.sh` and runs it from there; "Keeping it
  to yourself" runs a personal hook from `~/bin/tcw-commit-item.sh` and says
  where personal prompt files and scripts go (`.git/info/exclude`, linked
  worktrees, the user-wide file).
- `skills/configure/references/work.md`: binding examples use the two
  folders, and the "Binding kinds" table is one table again (the paragraph on
  where a `file:` path is read from had split it after the `file` row; it now
  follows the table and links to the guide). `skills/configure/references/personal.md`
  points to the guide's rules for personal files, and `skills/configure/SKILL.md`
  tells an agent to put new prompt files and scripts in the two folders and
  leave existing ones where they are unless asked.
- Capability records: `work/configure-the-work-lifecycle` names the two
  folders as recommended; `work/configure-procedures`' example binds
  `.tcw/prompts/procedures/unattended-work.md`.
- `docs/use-cases.md`: UC-3 records as a known gap that stage and procedure
  text can be shared within a family only by copying it or through a
  `generate:` script.
- `README.md`: the configuration guide's row mentions where to keep your own
  prompt files and hook scripts.

## Internal

- `examples/unary/bookshelf`: stage text moves to `.tcw/prompts/lifecycle/`,
  procedure text to `.tcw/prompts/procedures/`, and `plan-context.sh` to
  `.tcw/hooks/`; the script now lists `.tcw/prompts/*/*.md` by their path from
  `.tcw/prompts/`. Its configuration, README and tests follow.
- `tests/test_examples.py`: `test_prompt_files_under_prompts` is renamed
  `test_prompt_files_and_scripts_where_the_guide_recommends` and now requires
  every `command:` and `generate:` script to be under `.tcw/hooks/`.
- `tests/test_tcw_folder_layout.py`: new; checks, in a parent and a child
  project, that each reads only its own prompt file and runs only its own
  hook, that a child's `file:` cannot reach the parent's folder by a relative
  path or a symlink, that `tcw validate` accepts the folders, and that the
  `.tcw/.gitignore` `tcw project new` writes leaves them committed.
