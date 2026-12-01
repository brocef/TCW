# Implement — round 1

The lifecycle was worked by hand: `tcw/` was being edited, so the `tcw` CLI
did not drive it (CLAUDE.md's exception).

## What was done, by plan step

1. `tcw/labels.py` and `tests/fixtures/label-filter-cases.json`, with
   `tests/test_labels.py` (43 tests), written first.
2. `combine` combines `labels` key by key; tests appended to
   `tests/test_combine.py` (9 failed before the change, pass after).
3. `Term.labels`; `labels` after `kind` in `term_record`; `show` prints a
   `labels:` block.
4. `tcw validate` reports bad labels at the state file that holds them.
5. `override_target` and `_write_target` moved from `FsCapabilitiesStore` to
   `FsTreeStore`; `TaxonomyStore` declares `override_target` and
   `set_labels`.
6. Store writes: `add(labels=)` (only differing labels at an inherited
   path), `set_labels` (no-op judged on the file's text), and
   `update_term(labels=)` checked before the revision, in one write.
7. CLI: `add --label`, the new `taxonomy set`, and `--label` filters on
   `list` and `search`, parsed before any store is read.
8. The filter in `list_rows`, and `labels-by-project` on grouped taxonomy
   rows with two or more members; `show` prints `labels by project:`.
9. Server: `labels` on create and in a term PATCH's `fields`.
10. Client model `web/client/src/model/labels.ts`, tested against the same
    case file as Python.
11. Client UI: the Labels and Labels by project fields, `LabelsInput`
    (reports bad rows through `RefusalContext`), label changes in the
    PATCH, and the Labels facet. Bundle rebuilt and staged.
    Mutation-checked: disabling the facet's match turned 4 tests red;
    disabling the refusal report turned 3 red; both restored.
12. Records: `tcw.taxonomy/label`, `tcw.capabilities/taxonomy/label-a-term`,
    and a paragraph in each of the eight `changed:` capabilities.
13. Documentation sync: README, `docs/guide/taxonomy-and-capabilities.md`
    (a Labels section), `cli.md`, `multi-repo.md`, `web-viewer.md`,
    `skills/taxonomy/SKILL.md`, the S-9 gap in `docs/use-cases.md`, and
    both upcoming entry files. `jira.md` and the configure references do
    not fire.

## Test results (run in this session)

- Bare `pytest`: 5 failed, 8424 passed, 115 skipped in 18m42s. All five were
  registries needing the new command or field (`test_cli_contract.py`
  ×2, `test_ownership_sweep.py` ×2, and the whole-record test in
  `test_taxonomy_cli_contract.py`). After updating them, those three files:
  120 passed.
- `pnpm test`: 18 files, 300 tests passed; `pnpm lint` clean;
  `tsc --noEmit` exit 0; Prettier clean on every changed web file;
  `pnpm check:build` exit 0.
- `tcw validate`: 0 errors, 0 warnings. `tcw capabilities drift` names
  nothing of this item.
- Flat view, scratch family (`demo-app` with child `kid`):
  `taxonomy list --scope down --json --label audience=public` from the top
  kept `invoice`, `kid`'s `refund`, and `report`, whose
  `labels-by-project` shows `kid` relabelled it `internal`.
- Older `tcw` (QA scenario 14), with a scratch build stamped 4.2.0 and the
  published 4.1.2: 4.1.2 refuses the term 4.2 created ("newer than this TCW
  (4.1.2); upgrade TCW", exit 1), and reads the relabelled 4.1.2-stamped
  term with no labels and no warning. This matches the release note.
- Browser walkthrough: **not done**. The Claude Chrome profile's extension
  was not connected; only the default profile was, which is not used.

## What the plan or spec got wrong

- Step 7 named the help-surface test but missed two other registries a new
  command and store writer must join: `COMMANDS` in
  `tests/test_cli_contract.py`, and `WRITER_CALLERS` plus the writer-name
  set in `tests/test_ownership_sweep.py`.
- Step 11's row check (`labelRowProblems`) went into `model/labels.ts`, not
  `content-views.tsx`: lint refuses a non-component export from a component
  file.
- The case file's same-key rule needed no change; the TypeScript matcher's
  mutation check confirmed the shared file catches a wrong rule.

## Records changed

- New: `tcw.taxonomy/label`, `tcw.capabilities/taxonomy/label-a-term`.
- Changed descriptions: `taxonomy/browse-the-term-forest`, `search-terms`,
  `read-a-term`, `add-a-term`, `override-an-inherited-term`,
  `validate-the-taxonomy`, `web`, `web/editing`.

## Rejections answered

None (first round).
