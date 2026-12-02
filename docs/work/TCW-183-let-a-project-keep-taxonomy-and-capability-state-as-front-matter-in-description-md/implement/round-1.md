# Implement round 1

Written by hand: `tcw/` was under change for the whole stage, so the lifecycle
was worked without the `tcw` CLI (CLAUDE.md's exception), and this file stands
where `tcw work path … implement --next` would have put it.

## Steps done

| Plan step | What | Where |
| --- | --- | --- |
| 1 | Front matter split and composed with offsets, BOM, `\r\n` and the closing-line rules | `tcw/front_matter.py`; `tests/test_front_matter.py` (37) |
| 2 | `record-layout`, shared only, refused from personal files and variables, never inherited; shown by `tcw project config` with its built-in value | `tcw/object_folders.py` `layout_of`, `tcw/config.py`; `tests/test_record_layout_config.py` (16) |
| 3 | Which folders are records under each layout; the other layout and half-converted folders are still records, reported as unreadable | `tcw/object_folders.py` (`marker`, `_marked`, `walk`, `read_record`, removal blockers, shape and length problems); `tests/test_object_folders_layout.py` (22) |
| 4 | The store reads fields and description from one file under front matter | `tcw/store/fs.py`; `tests/test_record_layout_read.py` (18) |
| 5 | Writes: one file, body or fields kept byte for byte when only the other changes | `tcw/store/fs.py` `_record_writes`; `tests/test_record_layout_write.py` (11) |
| 6 | Rename, move and reference rewriting edit only the front matter's span, and links only in the body | `tcw/rewrite.py`, `tcw/move.py`; `tests/test_record_layout_move.py` (7) |
| 7 | Validate: YAML errors at the file's own line numbers, duplicate keys, non-mappings, the other layout, half converted, no front matter, and `front-matter` with a shared `tcw-version` older than 4.3 | `tcw/validate.py`; `tests/test_record_layout_validate.py` (15) |
| 8 | `tcw migrate`'s readers of related projects read either layout | `tcw/migrate/overrides.py`; 6 tests in `tests/migrate/test_migrate_overrides.py` |
| 9 | One scenario of 31 commands in a family under each layout gives the same codes and output; the web app's create and edit answers are the same | `tests/test_record_layout_parity.py` (2), `tests/serve/test_record_layout.py` (2) |
| 10 | `tcw project convert-records` | `tcw/convert_records.py`, registered in `tcw/project_cli.py`; `tests/test_convert_records.py` (17); the command lists in `tests/test_cli_help_standard.py` and `tests/test_cli_contract.py` |
| 11 | Ledger records | see "Records changed" |
| 12 | Documentation | see "Documentation entries" |

Every test that passed on its first run was mutation-checked: the rule it
claims to observe was broken, the test went red, and why it went red was read.
For step 10 that was the record write order (caught only once the stopped-run
test also compared every record's fields after finishing), the setting written
last, the version stamp, and the `---` refusal.

## Tests

Bare `pytest` from the checkout root, as CI runs it, on 2026-12-02: **8709
passed, 115 skipped, 2 failed** in 20 minutes. Both failures were
`tests/test_ownership_sweep.py`, which lists every function that writes a
store and every read of the current folder: `convert_records.py:apply` was
not listed, and `convert_records.py:run` read the current folder itself. `run`
now finds the project through `work/cli.py:project_root`, which is already
listed, and `apply` is listed as writing only the active project's stores.
After that fix, `tests/test_ownership_sweep.py`, `tests/test_convert_records.py`
and `tests/test_cli_contract.py`: 174 passed. The full suite was not run again
after that change; the review stage runs it.

## What the plan or spec got wrong

- **A state file is not reported as an extra file under `front-matter`**
  (plan step 3 had `fixed_files` change with the layout). Leaving both names
  fixed means a record still in the other layout is reported once, as a record
  in the other layout with `tcw project convert-records` named, rather than
  twice, also as a stray file.
- **`read_record` returns `(data, problem, file)`**, not `(data, problem)`:
  every caller needs the file a problem is about, which differs by layout and
  by problem (the state file, `description.md`, or the folder for a
  half-converted record).
- **`tcw/migrate/plan.py:103` is unchanged** (plan step 8 named it). It
  checks the state files the migration itself writes, which are always TCW 4
  state files; only `overrides.py` reads another project's records.
- **A state file rewritten by `rename` or `move` is still read with newline
  translation**, as today; only front-matter records are read byte for byte,
  because their body must keep its line endings.
- **Under `state-file`, a record folder's plain `description.md` is not
  something to convert.** The plan's refusal "a `description.md` with no
  front matter" applies only when the project is already `front-matter`;
  under `state-file` it is the ordinary description, and refusing it would
  refuse every project.
- **A round trip is byte-identical except two cases the spec allows**: a
  record with no `description.md` gains an empty one, and a state file with no
  final newline gains one, so that the closing `---` stands on its own line.
- **The version stamp cannot be seen before the release is cut.** The command
  stamps the running TCW's version, and this checkout still reports 4.2.0, so
  a conversion made from it leaves `tcw-version: 4.2.0` and `tcw validate`
  reports the setting as too new for it. The tests run with the version
  patched one minor ahead (`tests/recordlayout.py` `running_ahead`); once 4.3.0
  is cut this resolves without a change.
- **`tests/test_configuration_text_home.py` keeps its own list of every
  configuration key**, which the plan did not name; `record-layout` was added
  to it (33 keys to 34).
- **`taxonomy set`'s help said it writes "the entry's state file"**; it now
  names `description.md` under `front-matter`.

## Checks beyond the tests

- **A real conversion**: a clone of this repository with its 177 records
  converted to `front-matter` and back; `git diff` showed every record
  byte-identical and only `record-layout` added to `.tcw/tcw-config.yaml`.
- **A released 4.2**: `pipx run --spec tcw-cli==4.2.0 tcw taxonomy list` in
  the converted clone, with `tcw-version: 4.3.0`, refused with "was written by
  TCW 4.3 (tcw-version 4.3.0), newer than this TCW (4.2.0); upgrade TCW",
  exit 1.
- **The web app by eye**: `tcw serve` on the converted clone listed all 63
  terms and 114 capabilities. Editing a term's name and description saved
  both into its one `description.md`; changing a capability's status saved
  the front matter and left the body byte-identical.
- **The web client**: `pnpm check:build` passes; `pnpm test` 304 passed.

## Records changed

- New capabilities: `cli/keep-a-records-fields-as-front-matter`,
  `cli/convert-records-between-layouts` (Status `Supported`).
- Changed capabilities, each gaining the front-matter case:
  `cli/read-a-file-by-the-format-version-it-records`,
  `cli/group-objects-in-organising-folders`, `cli/validate-a-project`,
  `capabilities/add-a-capability`, `capabilities/override-inherited`,
  `capabilities/remove-a-capability`, `capabilities/validate-capabilities`,
  `taxonomy/add-a-term`, `taxonomy/browse-the-term-forest`,
  `taxonomy/label-a-term`, `taxonomy/override-an-inherited-term`,
  `taxonomy/remove-a-local-term`, `taxonomy/validate-the-taxonomy`.
- New term `record-layout`; changed terms `state-file`, `object-folder`,
  `organising-folder`, `format-version` (names `tcw project convert-records`
  as the second command that changes a version), `term`, `capability`.
- `tcw validate` on this repository: 0 errors, 0 warnings.

## Documentation entries

Fired and answered:

- `README.md` [Public-API]: the command in the command table, and a section on
  where a record's fields are kept.
- `docs/guide/<topic>.md` [Guide-Topic-Change]:
  `taxonomy-and-capabilities.md` (a new section on the two layouts, the
  format, the `---` caveat and converting) and `linking-and-validation.md`
  (links in the body only, line numbers, the marker per layout, the new
  findings). Also `docs/lifecycle/abstraction.md`.
- `skills/<component>/SKILL.md` [Skill-Driven-Component]: `taxonomy`,
  `capabilities`, and `skills/setup/references/capabilities.md`.
- `skills/configure/references/<document>.md` [Configuration-Key-Change]:
  `stores.md` (a `record-layout` section) and `personal.md` (shared only).
- `docs/use-cases.md` [Project-Setup-Change]: S-9 (the version stamp) and S-10
  (a `description.md` in an organising folder blocks conversion).
- `docs/release-notes/upcoming/` [Public-API] and `docs/changelogs/upcoming/`
  [Any-Code-Change]: one file each, named by the item's folder.

Not fired: `docs/guide/jira.md` [Jira-Change]; work items are unchanged.
