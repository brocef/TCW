## Added

- `tcw/labels.py`: the label rules every reader and writer shares (key and
  value checks, `parse_changes` for `--label` on `add` and `set`,
  `parse_filter`, `matches` and `row_matches` for the filter, and `usable`,
  which combining uses and which never raises).
- `tcw taxonomy set <path> --label K=V|K=`, backed by
  `TaxonomyStore.set_labels(target, changes) -> (FullId, wrote)`; a no-op is
  judged on what the stored labels say, so a hand-written file is not
  rewritten when its labels already match.
- `--label K=V` on `tcw taxonomy add` (`TaxonomyStore.add(labels=...)`); at an
  inherited path only the labels that differ are written.
- `--label K=V|K!=V|K` on `tcw taxonomy list` and `search`, parsed before any
  store is read.
- `labels` on every taxonomy record (after `kind`), and `labels-by-project` on
  grouped rows under `--scope down`/`all` with two or more members
  (`TreeRow.labels_by_project`, taxonomy only); `show` prints `labels:` and
  `labels by project:` blocks.
- `tcw validate` checks `labels` in the declaration that holds it.
- The server takes `labels` on `POST /api/taxonomy` and in a term PATCH's
  `fields`; `update_term(labels=...)` lays the changes over the stored labels
  in the same write, checked before the revision.
- Web client: `model/labels.ts` (matcher, facet options, row checks,
  change set), the term page's Labels and Labels by project fields, the
  `LabelsInput` editor, and the Labels facet.
- The tcw records: the term `tcw.taxonomy/label` and the capability
  `tcw.capabilities/taxonomy/label-a-term`.

## Changed

- `combine` in `tcw/store/base.py` combines `labels` key by key; a `null`
  value removes the key, and a malformed declaration contributes only its
  usable entries.
- `override_target` and `_write_target` moved from `FsCapabilitiesStore` to
  `FsTreeStore`, and `TaxonomyStore` declares `override_target`.
- `term_record` (and so every taxonomy record the CLI prints and the server
  answers) gains `labels`; `TAXONOMY_EDITABLE_FIELDS` gains `labels`.

## Internal

- `tests/fixtures/label-filter-cases.json` holds the filter cases both the
  Python and the TypeScript matchers are tested against.
- `tests/test_cli_help_standard.py` counts `taxonomy set` in the command
  surface (48 commands).
