## Added

- `record-layout: state-file | front-matter`, a top-level shared key of
  `.tcw/tcw-config.yaml` (`tcw.object_folders.LAYOUT_KEY`, `LAYOUTS`,
  `DEFAULT_LAYOUT = "state-file"`, `LAYOUT_SINCE = "4.3.0"`, read by
  `layout_of`). Personal files and environment variables cannot set it, and it
  is never inherited: each store reads its own project's value. Its built-in
  value is in `tcw.config.built_in_values`, so `tcw project config` prints
  `record-layout: state-file` for a project that sets nothing. Work items
  always keep `tcw-work-item.yaml`.
- `tcw/front_matter.py`: one parser for a record's `description.md`.
  `parse(text)` returns a `FrontMatter` with the YAML text and its offsets and
  the body's start, or `None`; a leading byte-order mark and `\r\n` delimiter
  lines are accepted. `compose(yaml_text, body, bom=...)` writes the file back
  byte for byte; `is_record_text` (front matter holding `tcw-version`) and
  `has_document_marker` (a `---` or `...` line that would end it early).
- `tcw/convert_records.py`: `tcw project convert-records [--to state-file|front-matter] [--dry-run]`.
  `plan` reads every record of the project's own taxonomy and capabilities
  stores and collects refusals before `apply` writes anything; each record's
  new file is written before its old one is removed, and `record-layout` is
  written last. Towards `front-matter` it also sets the shared file's
  `tcw-version` to the running version when that is older than 4.3. Without
  `--to` it converts to the layout the key names, finishing an interrupted run.
  It refuses a record file that is a symbolic link or is spelled in other letter
  case, and `apply` stops at a file that changed since `plan` read it.
  Output on standard error only.
- `tcw/object_folders.py`: `marker(namespace, layout)` (the file that makes a
  folder an object: the state file, or `description.md` under
  `front-matter`), `read_record`, `fields_text`, `version_line_in`, and the
  messages `other_layout_message`, `HALF_CONVERTED` and
  `no_front_matter_message`, each naming `tcw project convert-records`.
- `tcw validate`: YAML errors, duplicate keys and non-mappings in front
  matter, at `description.md` with file line numbers; records in the other
  layout; half-converted folders; and `record-layout: front-matter` with a
  shared `tcw-version` older than 4.3.
- The tcw records: the term `tcw.taxonomy/record-layout` and the capabilities
  `tcw.capabilities/cli/keep-a-records-fields-as-front-matter` and
  `tcw.capabilities/cli/convert-records-between-layouts`.

## Changed

- `walk`, `object_paths`, `is_object`, `objects_below` and `folder_parent` in
  `tcw/object_folders.py` take a keyword `layout` (default `state-file`).
  Under `state-file`, a folder with no state file whose `description.md`
  carries front matter with `tcw-version` is read as an object in the other
  layout, so it is reported rather than taken for an organising folder.
  `removal_blockers` counts such a `description.md` as a child object in
  either layout, and under `front-matter` (its new keyword `layout`) every
  `description.md` outside a `resources/` folder, whatever its front matter
  holds, so `rm` never deletes a child record whose front matter is broken.
- A YAML error in front matter is reported at the file's own line numbers,
  counting the opening `---` as line 1, and names the file, by every reader:
  `read_record` for the store, `rename` and `move`; `tcw validate`'s own scan;
  and `tcw project convert-records`, each through
  `tcw.front_matter.on_file_lines`.
- `tcw/store/fs.py`: each store reads its layout from its own project
  (`layout`, `marker_name`), and every reader and writer of terms and
  capabilities goes through `_record_file`, `_body` and `_record_writes`, so
  under `front-matter` a write is the one `description.md`, a save of fields
  keeps the body byte for byte, and a save of the body keeps the fields.
  Inherited members are read by their own store's layout.
- Under `front-matter`, an override always has a `description.md`, so an
  orphaned override is reported only for a missing name or `Status`, and the
  web API sends `declaredDescription: ""` where `state-file` sends `null`.
- `tcw/rewrite.py` (`read_record_text`, `yaml_span`): field rewrites edit only
  the front matter span, and link rewrites only the body, in one write per
  file. `tcw/move.py` finds objects and rewrites a moved record's own `id`
  by the store's layout.
- `tcw validate`'s `tcw://` link check reads a front-matter record's body
  only.
- `tcw/migrate/overrides.py`: `member_layout` reads a related 4.x project's
  `record-layout`, and the readers of its records (`is_object`, `walk`, the
  original's fields) follow it. `tcw migrate` still writes state files.

## Internal

- `tests/recordlayout.py` (fixtures writing a project in either layout) and
  the parity, read, write, move, validate, config and web app suites under
  `tests/test_record_layout_*.py` and `tests/serve/test_record_layout.py`;
  `tests/test_front_matter.py`, `tests/test_convert_records.py`,
  `tests/test_object_folders_layout.py`.
