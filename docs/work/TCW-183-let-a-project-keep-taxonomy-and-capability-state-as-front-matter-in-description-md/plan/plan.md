# Plan — Let a project keep taxonomy and capability state as front matter in description.md

Spec: `../spec/spec.md` (cited below as "Design n" and "AC n").

**Working the lifecycle.** Every step below edits `tcw/`, so from the first
step on, the item is moved by hand (Jira status and folder files), not with the
`tcw` CLI, as `CLAUDE.md` requires; the implementation round says so. Move it
to `implement` with `tcw work advance` *before* step 1, while the CLI is still
the released code.

**One item, not split.** The steps share one new parameter (the layout) that
threads from the configuration through `object_folders`, the stores, rewrite,
validate and migrate; no part is useful or testable on its own before the
reading and writing steps land. Splitting would only add handoffs.

**Rule for every step.** Every function that gains a layout takes it as a
keyword parameter defaulting to `"state-file"`, so callers not yet changed,
and the existing tests, keep today's behaviour (Design 4.2a, AC 1). The full
suite (`pytest`, run bare, as CI runs it) passes at the end of every step.

## Steps

### 1. Front matter text, with offsets

- **Create** `tcw/front_matter.py`:
  - `parse(text) -> FrontMatter | None`, where `FrontMatter` holds `bom`
    (bool), `yaml_text`, `yaml_start`, `yaml_end` (offsets into `text`),
    `body_start`, and `body`. Rules of Design 2.2: optional UTF-8 BOM; first
    line exactly `---`; closing line exactly `---`; a trailing `\r` allowed on
    both; one line ending after the closing line is the separator. `None` when
    there is no front matter (first line not `---`, or no closing line).
  - `compose(yaml_text, body, *, bom=False) -> str` (Design 2.3): adds a final
    newline to `yaml_text` when missing.
  - `is_record_text(text) -> bool`: front matter present and its YAML is a
    mapping holding `tcw-version` (Design 3.2, 3.4). YAML errors count as
    `False` here; callers that need the error call `parse` and load it.
  - `has_document_marker(yaml_text) -> bool`: a line exactly `---` or `...`
    (Design 5.3).
- **Create** `tests/test_front_matter.py`: round trips with `\r\n` bodies, a
  leading blank line in the body, no final newline, an empty body, a BOM,
  Windows line endings throughout, unclosed and absent front matter, offsets
  pointing at the exact characters.
- **Done when** those tests pass. No other file changes. (AC 3, the format
  part.)

### 2. The setting

- **Change** `tcw/object_folders.py`: add `LAYOUTS = ("state-file",
  "front-matter")`, `DEFAULT_LAYOUT = "state-file"`, and
  `layout_of(config: dict) -> str`, which raises `ValueError` naming the key
  and both values for anything else (Design 1.1).
- **Change** `tcw/store/fs.py` `FsTreeStore.__init__` (`:1152-1188`): set
  `self.layout = layout_of(self._config())`, read from the project's shared
  file, like `self.config` (Design 1.2, Problem 7).
- **Change** `tcw/validate.py`: report a bad value as an error at
  `.tcw/tcw-config.yaml`, through the existing store-opening guard in
  `_run_check` (`:328`), which already catches `ValueError`.
- **Check, no change expected**: `tcw/config.py` refuses the key in personal
  layers because it is not in `PERSONAL_KEYS`; `tcw/config_keys.py` gives it no
  variable because it is not in `known_keys`. If either is not so, change it.
- **Create** `tests/test_record_layout_config.py`: AC 2 and AC 17.
- **Done when** AC 2 and AC 17 pass.

### 3. Which folders are records

- **Change** `tcw/object_folders.py`:
  - `fixed_files(namespace, *, layout)`: `{DESCRIPTION}` under
    `front-matter`.
  - `walk(..., layout=...)` and `is_object(..., layout=...)`: the marker of
    Design 3.1; under `state-file`, a folder with no state file whose
    `description.md` passes `front_matter.is_record_text` is an object (the
    other-layout case of 3.2); under `front-matter`, a folder holding a state
    file is an object. Both use one private `_marker(folder, namespace,
    layout)` so they agree (Design 3.1 note).
  - `objects_below`, `folder_parent`: pass the layout through.
  - New `read_record(folder, namespace, *, layout, load=None) -> (mapping |
    None, problem | None)`, the layout-aware twin of `read_state`
    (`:427`): returns Design 3.2's messages for the other layout and for a
    half-converted folder, Design 3.3's "has no front matter" as a problem,
    and `version_problem` on the front matter's mapping (Design 2.4). It lets
    YAML errors propagate, as `read_state` does, so callers keep today's
    "stays listed" handling (Design 3.3, Problem 6a).
  - `removal_blockers`: also counts any `description.md` below the folder for
    which `front_matter.is_record_text` holds, whatever the layout
    (Design 3.4).
  - `shape_problems`, `length_problems`: take the layout and name the marker
    in their messages; a `description.md` at the root under `front-matter`
    is the root-state row (Design 3.1).
- **Create** `tests/test_object_folders_layout.py`: AC 8, AC 18, and the
  classification half of AC 7 (other layout both ways, half converted both
  ways) at the `walk`/`is_object`/`read_record` level.
- **Done when** those tests and the full suite pass (callers still pass no
  layout).

### 4. Reading records through the store

- **Change** `tcw/store/fs.py`, passing `self.layout` everywhere it reads:
  - `_state` (`:1435`) → `read_record`; `_entry_readable` (`:1424`) guards
    `description.md` under `front-matter` (Problem 6b);
  - `_declared_description` (`:1820`) → the front matter's body, never `None`
    under `front-matter` (Design 2.6);
  - `_listable` (`:1448`): unchanged logic, now over `read_record`;
  - `_entry_texts` (`:1624`), `_object_modified` (`:2173`),
    `_capability_resources` (`:154`), both `_validation_resources`
    (`:2858`, `:3667`): `description.md` alone under `front-matter`
    (Design 4.3);
  - `own_paths`, `has_own`, `_object_dirs`, `_local_slugs`, `_is_capability`,
    `_holder`, `_inside`, `_shape_findings`: pass the layout to `walk`,
    `is_object` and the shape checks;
  - `_View.unreadable_problem` (`:2268`) and the check locations at `:2798`,
    `:2843`, `:3590`, `:3641`: name the member store's marker file;
  - wherever a chain is combined (`_View`, `_compose_body` `:3056`,
    `_chain_texts` `:2145`), read each member with **that member's**
    `layout` (Design 4.1).
- **Change** `tcw/validate.py` `_resource_folders` (`:404-416`): pass each
  store's layout to `walk`.
- **Create** `tests/test_record_layout_read.py`, writing front-matter fixtures
  by hand (no writer exists yet): AC 5 (`list` half), AC 6, AC 7 (`list`,
  `show` half), AC 9, AC 10.
- **Done when** those tests and the full suite pass.

### 5. Writing records

- **Change** `tcw/object_folders.py`: `existing_version_line` gains a
  `text`-based form used on the front matter's YAML text only (Design 2.3);
  `state_text` unchanged for state files.
- **Change** `tcw/store/fs.py`:
  - `_write_meta` (`:2157`) and `_write_entry` (`:2196`): under
    `front-matter`, compose and write `description.md` alone through
    `_write_files`; `_write_meta` keeps the current body byte for byte, and a
    BOM already in the file (Design 2.3, 2.6).
  - `set_labels` (`:2582-2586`): the "nothing changed" test uses the marker
    (Problem 6c).
- **Create** `tests/test_record_layout_write.py`: AC 3 (add, edit of a field
  keeping a tricky body and a BOM).
- **Done when** those tests and the full suite pass.

### 6. Moves and reference rewriting

- **Change** `tcw/rewrite.py`:
  - `_records` (`:96`) yields, per record, the file and, under
    `front-matter`, the front matter's span;
  - `rewrite_yaml` and `rewrite_own_id` (`:232`, `:289`) edit inside that span,
    offsets shifted by `yaml_start` (Design 2.5);
  - `rewrite_references` (`:338-380`): apply the field rewrite and then the
    link rewrite to the same text of one file, writing it once
    (Design 4.5); `rewrite_links` reads the body only for a front-matter
    record;
  - `unreadable_records` (`:458`): read through `read_record` with each
    store's layout, reporting every Design 3.2/3.3 case (Design 4.6);
  - `field_problems` (`:425`): load the front matter's YAML, not the file.
  - `store_roots` (`:73`) also returns each root's layout.
- **Change** `tcw/move.py` `_own_id` (`:489-495`), `_folder_warning`
  (`:515-516`), and the `walk`/`is_object`/`objects_below`/`folder_parent`
  calls (`:106`, `:254`, `:276`, `:509`): use the layout.
- **Create** `tests/test_record_layout_move.py`: a move under `front-matter`
  where one record references the moved object in a field **and** links it
  in its body (both rewritten); a move refused because a half-converted or
  other-layout record exists (AC 7's move half, Design 4.6).
- **Done when** those tests and the full suite pass.

### 7. Validate

- **Change** `tcw/validate.py` `_file_findings` (`:423-482`): under
  `front-matter`, for each object folder's `description.md` (from `walk`),
  parse the front matter with `_UniqueKeyLoader`, report errors at the file
  with line numbers counted from the opening `---` (line 1), and set
  `yaml_syntax_error` exactly as for a state file (Design 8.1); the `tcw://`
  link pass (`:484`) reads the body only.
- **Change** `tcw/validate.py`: the 6.2 finding — `record-layout:
  front-matter` with a shared `tcw-version` older than the version this
  change ships in (a constant beside `LAYOUTS`) is an error naming
  `tcw project convert-records`.
- **Extend** `tests/test_record_layout_read.py` (or a new
  `tests/test_record_layout_validate.py`): AC 5 (validate half), AC 7
  (validate half), AC 15 (validate half).
- **Done when** those tests and the full suite pass.

### 8. `tcw migrate`'s readers of related projects

- **Change** `tcw/migrate/overrides.py` (`:112`, `:221`, `:264`) and
  `tcw/migrate/plan.py` (`:103`): read a related 4.x project's records with
  that project's layout (`layout_of` its shared file). The writers for the
  project being migrated are not changed.
- **Extend** `tests/migrate/test_migrate_overrides.py`: AC 20.
- **Done when** the migrate suite passes with the new case.

### 9. Parity across layouts, including the web app

- **Create** `tests/test_record_layout_parity.py`: one scenario (add, show,
  list, set, label set and clear twice, override, reset, rm, move/rename,
  with a capability that has `prependedDocs`) run under both layouts,
  comparing exit codes, standard output, and standard error with paths
  replaced by id-paths (AC 4).
- **Create** `tests/serve/test_record_layout.py`: the web app's create and
  edit for a term and a capability under both layouts give equal JSON, with
  `declaredDescription` `null` and `""` counted equal (AC 4). No server or
  client change is expected (Problem 9); if the test shows one is needed, make
  it in `tcw/serve/records.py` and say so in the round.
- **Done when** both pass. Any difference they find is fixed in the step it
  belongs to.

### 10. `tcw project convert-records`

- **Create** `tcw/convert_records.py` with `plan(project_root, to) ->
  Conversion` (reads both stores, returns the per-record writes and removes,
  or the refusals of Design 5.3) and `apply(conversion)` (Design 5.4-5.6):
  - refusals listed together, before any write (5.3): unreadable records,
    half-converted folders with different mappings, organising folders or a
    root holding `description.md`, document markers in state text, an
    uneditable shared file;
  - per record: the state text moves verbatim (a missing final newline
    added); writes through `fs._atomic_write_all`; to front matter, write
    `description.md` then remove the state file; to state file, write the
    state file then rewrite `description.md` to the body;
  - half-converted folders with equal mappings are finished (5.5);
  - the setting last, with `tcw/store/config_edit.py` `SetTop` edits of
    `record-layout` and, towards `front-matter` only and when older,
    `tcw-version` (5.6). If `config_edit` refuses to edit `tcw-version`,
    use the same path `tcw/migrate` uses to restamp it and say so in the
    round;
  - output of 5.7, `--dry-run` printing `would …` lines.
- **Change** `tcw/project_cli.py` `add_subparser` (`:51`): register
  `convert-records` with `--to {state-file,front-matter}` and `--dry-run`,
  with help and examples in the style of `provision` (`:53-60`).
- **Create** `tests/test_convert_records.py`: AC 11 (with the parent's stores
  in a third repository, as AC 9), AC 12, AC 13 (a failing write simulated by
  patching `_atomic_write_all` to raise on the n-th call), AC 14 (patching
  `tcw.__version__`), AC 15 (the command half), AC 16, AC 19.
- **Done when** those tests and the full suite pass, including
  `test_documented_cli_surface.py`, `test_cli_help_standard.py` and
  `test_cli_contract.py`, which check every command's help and documentation
  (update the documents they name for the new command).

### 11. The ledger records

Write the records `capabilities.yaml` declares, in `docs/capabilities` and
`docs/taxonomy`, by editing the files directly (the CLI is the code under
change):

- new `cli/keep-a-records-fields-as-front-matter` and
  `cli/convert-records-between-layouts` (Status `Supported`, Subject
  `tcw.taxonomy/record-layout`), and the term `record-layout`;
- the changed records each gain the front-matter case: the
  `format-version` term names `tcw project convert-records` as a migration
  (Design 6.1), `state-file` / `object-folder` / `organising-folder` name the
  marker per layout, and each capability listed under `changed:` says what it
  does under `front-matter`.
- **Done when** `tcw validate` (run from this checkout's code) passes and
  `tcw work advance --dry-run` at review would find every declared record
  changed.

### 12. Documentation Sync

Run the `documentation-sync` skill; the entries expected to fire:

- `README.md` [Public-API]: the setting and `tcw project convert-records`, in
  the taxonomy and capabilities section.
- `docs/guide/taxonomy-and-capabilities.md` [Guide-Topic-Change]: the two
  layouts, the front matter format, the `---` inside a value caveat (Risks),
  converting (`:47`, `:88`, `:150-153`, `:250`, `:276`, `:306`, `:337`,
  `:342`).
- `docs/guide/linking-and-validation.md` [Guide-Topic-Change]: the marker per
  layout and the new findings (`:89`, `:197-199`, `:258-277`, `:307-313`).
- `docs/lifecycle/abstraction.md:100-103`: an object folder's fixed files per
  layout.
- `skills/capabilities/SKILL.md` (`:31`, `:120`, `:158`, `:184`, `:192`),
  `skills/taxonomy/SKILL.md` (`:78`, `:100`, `:110`, `:191`, `:220`),
  `skills/setup/references/capabilities.md:31-32`
  [Skill-Driven-Component]: both layouts.
- `skills/configure/references/stores.md` (near `:74-84`) and
  `skills/configure/references/personal.md` (the shared/personal table near
  `:216-218`) [Configuration-Key-Change]: `record-layout`, shared only.
- `docs/use-cases.md` [Project-Setup-Change]: S-9 gains a requirement that a
  front-matter project's shared file is stamped so older TCWs refuse it;
  S-10 notes organising folders must not hold `description.md` before
  converting.
- `docs/release-notes/upcoming/TCW-183-let-a-project-keep-taxonomy-and-capability-state-as-front-matter-in-description-md.md`
  [Public-API] and the same name under `docs/changelogs/upcoming/`
  [Any-Code-Change].
- Not firing: `docs/guide/jira.md` (no Jira change).

## Verification

Beyond the tests:

1. **The suite as CI runs it**: bare `pytest` from the checkout root, and the
   web client's tests (`pnpm` in `web/client`), green.
2. **QA plan scenario 8 by hand**: in a scratch project converted to
   `front-matter`, run a released 4.2 `tcw` (installed with
   `pipx run --spec tcw-cli==4.2.0 tcw taxonomy list`) and confirm it refuses
   with "newer than this TCW … upgrade TCW". The tests patch `__version__`;
   only this proves a real older release behaves as the spec says.
3. **The web app by eye**: `tcw serve` in a front-matter scratch project; open,
   edit and save a term and a capability, and confirm the file on disk is one
   `description.md` with the edit in place.
4. **A real conversion**: convert a copy of this repository's own
   `docs/taxonomy` and `docs/capabilities` (in a scratch clone, not this
   checkout) to `front-matter` and back, and confirm `git diff` shows only the
   files AC 11 allows (records with no `description.md`, state files with no
   final newline).
