# Implement round 1

This item changes TCW's own code, so it was worked in the worktree on branch
`fix/TCW-171` without driving the lifecycle through the `tcw` CLI; the lead
session moves the ticket.

## What was done

1. **Tests first.** Run against the unchanged code, every new test below
   failed for the reason the spec's Reproduction gives, except the migrate
   test, which the plan says passes before and is kept as a guard.
   - `tests/test_project_files.py`, section "TCW-171": unit tests of the new
     functions (`is_legacy_mapping`, `read_legacy_config`, `legacy_config`)
     and of `find_marker`'s three answers and `any_root_file`. Failed before
     with `AttributeError` (the functions did not exist) and, for
     `find_marker`, by stopping at another tool's file as `V3`.
   - `tests/test_project_lookup.py`:
     `test_another_tools_root_file_is_not_a_3x_project` (`theme: dark`,
     `- a`, `id: [x`; criteria 1, 8) failed before with the 3.x message, or
     with `whose .tcw/tcw-config.yaml cannot be read: config must be a
     mapping` / `invalid YAML`;
     `test_another_tools_root_file_as_a_parent_is_not_reported_as_3x`
     (criterion 3) failed with `.../other: is a TCW 3.x project ...`.
   - `tests/test_manifest_worktree.py`:
     `test_another_tools_root_file_where_a_worktrees_path_lands_is_passed_over`
     (reproduction 3, criterion 4, with the 3.x case kept) failed with exit 1
     and the 3.x message, or the "cannot be read" message for the list file.
   - `tests/test_project_files_cli.py`:
     `test_another_tools_root_file_in_a_subfolder_is_not_refused` (criterion
     5), `test_an_unreadable_root_file_in_a_subfolder_is_refused_by_name`
     (criterion 9, invalid YAML and non-UTF-8 bytes),
     `test_validate_ignores_another_tools_root_file` (criterion 6),
     `test_a_variable_naming_another_tools_folder` (criterion 7). Each failed
     before with the 3.x message or the leftover-file warning.
   - `tests/migrate/test_migrate_command.py`:
     `test_migrate_targets_a_folder_whose_root_file_has_no_id` (criterion
     10). Passed before; guards Design 4's `any_root_file`.
2. **The shared test** (`tcw/project_files.py`). `is_legacy_mapping(raw)`:
   a dict whose `id` is a non-empty string. `read_legacy_config(folder)`
   returns `("legacy" | "other" | "unreadable" | "absent", reason)`, reading
   with `tcw.store.yaml_source.load` and `UniqueKeyLoader` (imported inside
   the function so the module stays importable by everything).
   `legacy_config(folder)` is `read_legacy_config(folder)[0] == "legacy"`.
   **These are the functions TCW-169 and TCW-166 should call**:
   `legacy_config` for "does this folder hold a 3.x project", and
   `is_legacy_mapping` where the file's text is already parsed (as
   `_probe_text` does).
3. **Every place uses it.** `find_marker` gains `any_root_file` and a third
   kind, `UNREADABLE`; `refuse_legacy_project` refuses it with
   `unreadable_message` naming the file; `find_project_root` returns None for
   it. `tcw migrate` passes `any_root_file=True`. `_declares_a_project`,
   `_read_config`, the `TCW_PROJECT_<ID>` check, `tcw validate`'s
   leftover-file check and provisioning's clone check call `legacy_config`.
   `_probe` / `_probe_text`: a root file that is not a 3.x configuration,
   is invalid YAML, or cannot be read is `none`.
   Fixture `tests/test_run_in_folder.py::_three_x` gained `id: old`. The
   plan's grep found no other 3.x fixture without an `id` outside
   `tests/migrate/`.
4. **The unreadable message names its file.** `_Probe.file` is set on every
   `unreadable` probe; `_entry_answer` names `probe.file` relative to the
   folder. `grep -n "whose {SENTINEL} cannot be read" tcw/store/project.py`
   finds nothing.
5. **Documentation** (entries from `tcw work docs`): changelog and release
   notes entry files under `upcoming/`; `docs/development/use-cases.md` (S-9
   says what marks a 3.x project, and its stale `project_files.py` line
   numbers were refreshed; S-10 has the new bullet);
   `docs/guide/configuration.md` (a 3.x configuration names its `id`); the
   two capability records named in `capabilities.yaml`. Not fired: README,
   CONTRIBUTING, skills (none defines a 3.x project), configure references
   (no key changed), examples, the Jira guide, the documentation layout.
   `docs/guide/linking-and-validation.md`'s table row for the warning still
   reads correctly. `docs/upgrading/migration-guide-3.X-to-4.0.0.md` was
   checked: it describes 3.x projects that do have an `id`, so nothing
   changed there.
6. **By hand**, with the worktree's `tcw` in a throwaway folder:
   reproductions 1, 2 (3.x case), 4, 5 and 9 give the expected answers
   (`which is not a TCW project: it holds files and no .tcw/tcw-config.yaml`;
   `project info` in `tools/` names `app`; no leftover-file warning;
   `.../tools/tcw-config.yaml cannot be read; repair it, or remove it if it
   is not a TCW configuration: invalid YAML: ...`; the 3.x file is still
   reported with `tcw migrate`).

## Test result

Whole suite, run once from the worktree root as CI runs it
(`.venv/bin/pytest -q -p no:cacheprovider -rf`):
`9423 passed, 118 skipped in 1692.82s (0:28:12)`, no FAILED lines. The
refusal's wording was reordered while that run was in progress, so the one
test that reads it was run again afterwards:
`tests/test_project_files_cli.py -k unreadable_root`: 2 passed.

`tcw validate` in the worktree: `0 errors, 0 warnings, 0 unresolved`.

## What the plan or spec got wrong

- The plan's `legacy_config` gave three answers; a fourth, `absent`, was
  needed so the unit test and `find_marker` can tell no file from another
  tool's file without a second `is_file()` (both walk on, but only the
  reader knows which).
- The plan said the `unreadable` refusal reads `{file} cannot be read:
  {reason}`. A YAML error's reason spans several lines with a caret, so the
  advice put after it was lost; the message is `{file} cannot be read;
  repair it, or remove it if it is not a TCW configuration: {reason}`.
- The plan did not mention `docs/development/use-cases.md`'s line numbers
  into `tcw/project_files.py` (`:119`, `:150`, `:157`), which the new
  functions shifted; they now read `:196`, `:227`, `:234`.
- A duplicate key in the root file (`id: a\nid: b`) is `unreadable`, since
  the duplicate-key loader raises a YAML error; the spec's Design 1 implies
  this but does not list it. A unit test covers it.

## Records changed

- `tcw.capabilities/cli/validate-a-project` — the leftover-file warning is
  for a 3.x file naming an `id`.
- `tcw.capabilities/cli/migrate-a-tcw-3-x-project-to-tcw-4` — what a 3.x
  project is, and that `tcw migrate` still reads a root file without one.

## Rejections answered

None; this is the first round.

## Autonomous decisions

From the spec:

- Should `tcw migrate`'s own search use the new test? / Opus advisor: no,
  keep the old test (any root file) so B15 can still be reported and migrate
  never runs on an enclosing project / Codex: same / chosen: keep the old
  test behind `any_root_file=True` (Design 4) / why: both advisors agreed,
  and passing over a folder migrate was asked to convert would convert the
  wrong project.
- What should the working-folder walk do with a root file that cannot be read
  or parsed? / Opus advisor: stop and refuse, naming the file / Codex: no
  separate answer / chosen: as Opus said (Design 4) / why: a damaged file may
  be a 3.x project, and walking past it would act on the wrong project.

Made in this round:

- Where does the refusal's advice go? / after the reason, as the plan wrote;
  before it / chosen: before / why: a YAML reason is several lines ending in
  a caret, and the advice after it was hard to find.
- Is a root file whose `id` is only spaces a 3.x configuration? / yes (a
  non-empty string); no / chosen: no (`strip()` before the test, as the plan
  said) / why: 3.x refused an empty `id`, and spaces are no more an ID.
- Is a root file that exists but cannot be read (permissions) `none` in the
  related-project probe? / as the spec says, `none`; keep `unreadable` /
  chosen: `none`, per Design 2 / why: the spec decided it; only the working
  folder's walk refuses an unreadable root file.
