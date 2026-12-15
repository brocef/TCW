# Plan — Another tool's root tcw-config.yaml in a checkout is taken for a TCW 3.x project

Spec: [`../spec/spec.md`](../spec/spec.md). Each step leaves the suite green
except Step 1, whose new tests are meant to fail until Step 3.

Order with other items: none required. TCW-169 edits `_entry_answer` and
TCW-166 moves the caller of `_declares_a_project`; whichever lands second
rebases. Landing this one first is preferred (spec, "Dependencies").

## Step 1 — Failing tests

Write the tests for acceptance criteria 1-10; run them and confirm each new
one fails on `main` for the reason the spec's Reproduction gives (the 3.x
message, or the `.tcw/tcw-config.yaml cannot be read` message), not for a
fixture error.

- `tests/test_project_lookup.py`:
  - `test_another_tools_root_file_is_not_a_3x_project` — parametrized over
    `theme: dark\n`, `- a\n` and `id: [x\n` (invalid YAML): a manifest entry
    placing `other` there; `project_folder` raises `ProjectGraphError`
    whose text contains `is not a TCW project` and neither `3.x` nor
    `cannot be read` (criteria 1, 8). Fails before: the message is the 3.x
    one or names `.tcw/tcw-config.yaml`.
  - `test_another_tools_root_file_as_a_parent_is_not_reported_as_3x` —
    `app` names `other` as an upstream parent; `texts(registry)` contains no
    `3.x` (criterion 3). Fails before for the list file (`_read_config`).
  - Keep `test_an_entry_placing_a_3x_project_says_so` as the unchanged case
    (criterion 2).
- `tests/test_manifest_worktree.py`:
  `test_another_tools_root_file_where_a_worktrees_path_lands_is_passed_over`
  — the fixture of Reproduction 3 (as in
  `test_a_3x_copy_where_a_worktrees_path_lands_is_reported_not_the_mains`,
  `:359`), with `k/e` a repository of its own holding only `tcw-config.yaml`;
  parametrized over `theme: dark\n` and `- a\n`; `tcw project path e` in
  `k/p` exits 0 printing `m/e` (criterion 4). Fails before: exit 1.
- `tests/test_project_files_cli.py`:
  - `test_another_tools_root_file_in_a_subfolder_is_not_refused` — criterion
    5: `project info` in `app/tools` exits 0.
  - `test_validate_ignores_another_tools_root_file` — criterion 6.
  - `test_a_variable_naming_another_tools_folder` — criterion 7, beside
    `test_ac13_a_variable_naming_a_3x_folder_says_so_once` (`:631`).
  - `test_an_unreadable_root_file_in_a_subfolder_is_refused_by_name` —
    criterion 9, parametrized over invalid YAML (`id: [x\n`) and bytes that
    are not UTF-8: `project info` in `app/tools` exits 1, the output names
    `tools/tcw-config.yaml` and says it cannot be read, and does not describe
    `app`. Fails before: the message is the 3.x refusal.
- `tests/migrate/` (beside the existing tests of the migrate command's
  target): `test_migrate_targets_a_folder_whose_root_file_has_no_id` —
  criterion 10: inside a 4.0 project `app`, `tools/tcw-config.yaml` holds
  `theme: dark`; `tcw migrate --dry-run` in `tools/` reports B15 and names
  `tools`, and nothing under `app/.tcw/` changes. Passes before (the old
  test already finds the folder); it guards that Step 3 keeps it.
- A unit test in `tests/test_project_files.py` for the new function (Step 2):
  true for `id: x`, `id: X Y` (not a valid ID, still 3.x); false for
  `theme: dark`, `id: 3`, `id: ""`, `- a`, invalid YAML, bytes that are not
  UTF-8, an absent file, and a folder named `.tcw`.

Done when: the new tests fail as described, and every existing test passes.

## Step 2 — The shared test

`tcw/project_files.py`: add, beside `LEGACY_SENTINEL`,

- `is_legacy_mapping(raw) -> bool`: `raw` is a `dict` whose `id` is a
  non-empty `str` (after `strip()`).
- `legacy_config(folder: Path) -> bool`: `folder.name != TCW_FOLDER`, and
  `folder / LEGACY_SENTINEL` is a file that reads as UTF-8, loads with
  `tcw.store.yaml_source.load` and `UniqueKeyLoader`, and passes
  `is_legacy_mapping`. Any `OSError`, `UnicodeDecodeError` or
  `yaml.YAMLError` gives False. (Import `yaml_source` inside the function if
  `project_files` must stay free of the store package at import time; check
  with `python -c "import tcw.project_files"` and the import-order tests.)

Done when: Step 1's unit test passes; nothing calls the function yet, so the
rest of the suite is unchanged.

## Step 3 — Every place uses it

Replace each existence check with `legacy_config` (spec Design 2):

- `tcw/project_files.py:95-114` (`find_marker`), spec Design 4: add the
  keyword `any_root_file: bool = False` and a third kind, `UNREADABLE`,
  beside `V4` and `V3`. With `any_root_file=True` the test is today's
  (`is_file()`). Otherwise, for a root file, return `V3` when
  `legacy_config(d)` is true, `UNREADABLE` when the file cannot be read, is
  not UTF-8, or is not valid YAML, and walk on when it parses but is not a
  3.x configuration. To tell the second case from the third, split
  `legacy_config` into a reader returning one of three answers
  (`"legacy"`, `"unreadable"`, `"other"`) and keep `legacy_config` as
  `== "legacy"`.
- `tcw/store/fs.py:327-346`: `find_project_root` returns None for
  `UNREADABLE` as for `V3`; `refuse_legacy_project` raises a `BackendError`
  for `UNREADABLE` whose text names the file
  (`f"{folder / LEGACY_SENTINEL} cannot be read: ..."`, with the reason).
  Update `find_project_root`'s docstring to say a root file that cannot be
  read stops the walk too.
- `tcw/migrate/cli.py:39`: `find_marker(any_root_file=True)`.
- `tcw/store/project.py:277` (`_declares_a_project`):
  `config.is_file() or legacy_config(root_of(config))`. Update its docstring
  to say "a 3.x configuration", not "a 3.x root `tcw-config.yaml`".
- `tcw/store/project.py:1235` (`_read_config`) and `:1431` (the
  `TCW_PROJECT_<ID>` check).
- `tcw/store/project.py:1955-1986`: in `_probe`, when the root file reads,
  call `_probe_text(..., legacy=True)`; there, a mapping that fails
  `is_legacy_mapping`, a non-mapping and invalid YAML all return
  `_Probe("none")`; a root file that cannot be read (the `else` branch at
  `:1966-1967`) returns `_Probe("none")` too.
- `tcw/validate.py:618` and `tcw/store/fs.py:4472`.

Leave `tcw/migrate/legacy.py:829` (`holds_project`) and
`tcw/migrate/family.py` (`read_member`, `declared_id`) alone (spec
Non-goals).

Update fixtures that write a 3.x project without an `id`:
`tests/test_run_in_folder.py:116-119` (`_three_x`) gets `id: old\n`. Find
any other with
`grep -rnE '"tcw-config\.yaml"\)?\.write_text\(|"tcw-config\.yaml": ' tests`
and check each hit whose text lacks `id:`; the helpers in
`tests/migrate/` write 3.x files with an `id` and need nothing.

Done when: every Step 1 test passes, and the full suite passes with bare
`pytest`.

## Step 4 — The unreadable message names its file

`tcw/store/project.py`: give `_Probe` a `file: Path | None = None` field,
set by `_probe_text` to the `path` it was given (and by `_probe`'s
`unreadable` branch to the file whose read failed); in `_entry_answer`
(`:2238-2239`) write `whose {probe.file.relative_to(folder).as_posix()}
cannot be read` instead of `whose {SENTINEL} cannot be read`. The text is
unchanged for every case that reaches it today; Step 1's criterion-8 test
already guards the root-file case.

Done when: the suite passes, and `grep -n "whose {SENTINEL} cannot be read"
tcw/store/project.py` finds nothing.

## Step 5 — Documentation Sync

Invoke the `documentation-sync` skill. Entries expected to fire:

- `docs/changelogs/upcoming/TCW-171-another-tool-s-root-tcw-config-yaml-in-a-checkout-is-taken-for-a-tcw-3-x-project.md`
  (Any-Code-Change): `## Fixed` — a root `tcw-config.yaml` counts as 3.x
  only with a string `id`; the places that share the test; `_Probe.file`.
- `docs/release-notes/upcoming/TCW-171-another-tool-s-root-tcw-config-yaml-in-a-checkout-is-taken-for-a-tcw-3-x-project.md`
  (Public-API): plain wording — another program's file named
  `tcw-config.yaml` is no longer mistaken for an old TCW project.
- `docs/development/use-cases.md` (Project-Setup-Change): S-10 gains the
  bullet from the spec's Use cases; S-9's first requirement says what marks a
  3.x project.
- Capability records (from `capabilities.yaml`):
  `docs/capabilities/cli/validate-a-project/description.md` (the warning
  line, `:30-31`) and
  `docs/capabilities/cli/migrate-a-tcw-3-x-project-to-tcw-4/description.md`
  (`:13-14`, what a 3.x project is).
- `docs/guide/` (Guide-Topic-Change): check the 3.x-to-4.0 migration guide
  (`docs/upgrading/migration-guide-3.X-to-4.0.0.md`) and any guide that
  defines a 3.x project as "a root `tcw-config.yaml`"
  (`grep -rn "root .*tcw-config.yaml\|tcw-config.yaml. at" docs/guide docs/upgrading`);
  add "naming its `id`" where it defines one.
- Not expected to fire: README, CONTRIBUTING, skills, configure references,
  examples, Jira guide — say so in the review if the skill agrees.

Done when: the skill's evaluation is recorded and `tcw validate` passes.

## Verification

- Run Reproduction 1-5 from the spec by hand against the built `tcw`, in
  throwaway folders, and compare with the expected lines.
- Not checkable by tests: whether real other tools write a root
  `tcw-config.yaml` with an `id` key. A search of public code is not part of
  this item; the spec accepts the risk.
