# Plan — Let taxonomy records carry arbitrary metadata, and filter taxonomy lists by it

The spec is `../spec/spec.md`. "D" numbers are its Design rules and "AC"
numbers its acceptance criteria. Each step leaves `pytest` green, and from
step 10 on, `pnpm test` as well. The steps go from the bottom up:

- shared rules (1–2);
- reading (3–4);
- the one interface move (5);
- writing (6–7);
- filtering (8);
- the server (9);
- the browser (10–11);
- the records ledger (12);
- documentation (13).

The web viewer comes last, as the review advised, and builds on finished
store and CLI work.

**How tests run.** CI runs bare `pytest` and `pnpm check:build` only
(`.github/workflows/test.yml:76, 104`). CI does **not** run `pnpm test`,
`pnpm lint` or a type check, so those are run locally at every web step and
in Verification.

**The web checks used throughout:** `pnpm test`, `pnpm lint`,
`pnpm exec tsc --noEmit`, and `pnpm exec prettier --check <the files this
item adds or changes under web/ and tests/fixtures/>`.

`pnpm typecheck` is **not** used. It runs `prettier --check .` over the
whole repository, which fails on main today in 1941 files, this item's own
documents among them.

## Step 1 — The shared label rules, and their case file

Creates:

- `tcw/labels.py`. It names no axis, and holds:
  - `LABELS_KEY = "labels"`.
  - `value_problem(key, value) -> str | None`: D2's rules for one entry. The
    key must be text matching `KEY_PATTERN` (`tcw/project_files.py:52`).
    The value must be `None`, or non-empty text with no line break. For
    `True`/`False`, numbers and dates the message ends "quote it to keep it
    as text".
  - `labels_problems(raw) -> list[str]`: `raw` is `None`, or a mapping
    whose every entry passes `value_problem`.
  - `parse_changes(texts, *, allow_clear) -> dict[str, str | None]`: the
    `K=V` list given to `add` and `set`. `K=` gives `None` only when
    `allow_clear` (that is, for `set`). Raises `UsageError` (exit 2) for:
    no `=`, a bad key, a value with a line break, or a repeated key (D4.3).
  - `Filter` (a frozen dataclass) and `parse_filter(texts) -> Filter`, for
    D6.1–D6.3 and D6.7. It checks `!=` before `=`, so `a!=b` is never read
    as the key `a!` with the value `b`. Raises `UsageError` on each
    malformed form.
  - `matches(labels: dict, f: Filter) -> bool`, which applies D6.4:
    - the `K=V` terms are grouped by key: any value in a group matches, and
      every group must match;
    - every `K!=V` and every `K` term must hold.
  - `row_matches(labels, entries, f) -> bool`: D6.5's rule for grouped
    rows. True when `matches(labels, f)` holds, or when `matches` holds for
    any one entry's labels.
  - `usable(raw) -> dict[str, str | None]`: D3's tolerant read. A `raw`
    that is not a mapping gives `{}`. An entry whose key is not text, or
    whose value is neither text nor `None`, is skipped.
- `tests/fixtures/label-filter-cases.json`: one object,
  `{"match": [...], "malformed": [...]}`.
  - Each `match` case is `{"labels": {..}, "entries": [{..}, ..],
    "filter": ["K=V", ..], "keep": bool}`. Each `entries` element is a
    labels object, one per `labels-by-project` entry, and is `[]` for an
    ungrouped row.
  - Each `malformed` case is `{"filter": [..]}`. It covers every row of AC 7 and AC 8, and AC 9's two-project
  rows. Step 10's client test reads this same file.
- `tests/test_labels.py`:
  - one parametrized test per case in the JSON file;
  - tests for `value_problem`, `labels_problems`, `parse_changes`
    (including `allow_clear=False` refusing `K=`) and `usable`.

Done when `pytest tests/test_labels.py` passes. Covers the unit half of
AC 4, 7, 8 and 13.

## Step 2 — Key-by-key combining in `combine`

Changes `tcw/store/base.py`. In `combine`, in the loop at lines 514-523,
`LABELS_KEY` is handled before the generic branch:

- Each chain member's value goes through `labels.usable(...)` (D3), so it
  never raises.
- Its entries are laid over a running dict: `None` pops the key, and text
  sets it.
- `declared_by["labels"]` is the member that contributed the last usable
  entry.
- The result goes into `fields["labels"]` **only when non-empty**. Records
  read it with `.get("labels") or {}`.

The generic branch, including "a top-level `None` removes the key", is left
unchanged for every other key. The exception names `labels` alone (Risks).

**A side effect on capabilities, accepted and recorded.** `capabilities`
`check` runs `_field_findings` on the combined fields (`fs.py:3520-3522`).
From this step on, a capability file holding `labels: []`, `{}` or `[a]`
no longer reports `unknown field 'labels'`, because the combined result is
empty and the key is dropped. A file holding `labels: {a: x}` still
reports it. The changelog's Changed section says so, and the capabilities
follow-up's notes gain it (step 13).

Tests: new cases in `tests/test_combine.py`:

- a parent with `{audience: public, tier: core}` and a child with
  `{audience: internal}` gives `{audience: internal, tier: core}`;
- a child with `{tier: None}` drops `tier`;
- a child with `labels: None`, `{}` or `[a]` keeps both labels (AC 23,
  store half);
- a parent with `{a: 3}` gives no `a` (AC 24, store half);
- the same test run with `axis="capabilities"` and with `"taxonomy"`
  gives equal results (AC 15).

Done when these and the existing `test_combine.py` and
`test_scope_rows.py` pass.

## Step 3 — `Term.labels`, the records and `show`

Changes:

- `tcw/store/base.py`: `Term` gains `labels: dict[str, str] =
  field(default_factory=dict)`.
- `tcw/store/fs.py`: `FsTaxonomyStore._record` (`fs.py:2360-2391`) sets
  `labels=dict(sorted((fields.get("labels") or {}).items()))`, dropping
  `None` values. Because `declaration()` uses the same `_record`, the
  partial read in `own` (D6.5) gets the override's own labels.
- `tcw/tree_scope.py`: `term_record` (`:58-62`) adds `"labels":
  dict(term.labels)` after `"kind"`. `term_detail` inherits it.
- `tcw/taxonomy/cli.py`, `_show`: after the `kind:` line, `labels:` and
  one `  key: value` line per label (D5.2).

The web server's term records come from `jsonable` (`records.py:31-43`),
which uses `asdict`. They now carry `labels` too, with the same value as
`term_record`. No server change is needed for reads.

Tests: new file `tests/test_taxonomy_labels.py`, using the CLI runner
pattern of `tests/test_taxonomy_cli_contract.py:22-40`, and terms written
by hand with `tests/statefiles.py`:

- AC 11: every list and search record has `labels`, `{}` when there are
  none, and the schema is 2;
- AC 12: the text of `show`.

Existing JSON-equality tests that list every key of a term record will
fail. Each is updated to expect `"labels": {}` in this step, and each one
updated is named in the changelog's Internal section. To find them:
`pytest -x`, then `grep -rln '"kind"' tests/`.

Done when the whole `pytest` passes.

## Step 4 — Validation (D7)

Changes `tcw/store/fs.py`, `_term_findings` (`fs.py:2699-2733`). When
`fields` (the own declaration) is not `None` and holds `labels`, it
reports each `labels.labels_problems(fields["labels"])` message as an
`error` Finding at the term's state file.

An inherited term is not checked, which is the existing early return at
`:2718-2721`.

Tests, in `tests/test_taxonomy_labels.py`:

- AC 13: one test per bad shape, plus the "quote it" message for `yes`;
- AC 24: a parent holding `labels: [a]` reports in the parent's
  `tcw validate`, while in the child `tcw taxonomy list --scope up --json`
  exits 0 with `"labels": {}` for that term.

Done when `pytest` passes.

## Step 5 — Move `override_target` to the shared tree store

This is the riskiest step: it changes code that `capabilities set` and
`reset` use today. So it comes alone, with no new behavior, after the
reading work.

Changes:

- `tcw/store/fs.py`:
  - move `FsCapabilitiesStore.override_target` (`:3009-3035`) and
    `_write_target` (`:3349-3363`) to `FsTreeStore`, unchanged except that
    the `"capabilities"` literal becomes `self.COMPONENT`, and the "no such
    capability: {target.id_path}" text (`fs.py:3362`) becomes
    `self._no_such(target.id_path)`, which gives the capabilities wording
    byte for byte;
  - `_not_inherited` (`:2231`), `_source_ids` (`:1761`) and `_target_parts`
    (`:2005`) are already on the shared class or at module level.
- `tcw/store/base.py`:
  - move the abstract `override_target` from `CapabilitiesStore`
    (`:1354-1362`) to a place both ABCs share;
  - if they have no common base class, declare it on `TaxonomyStore` too,
    with the same docstring.
- `tcw/locate.py:188-196`: the `find_tree_writable` docstring no longer
  says "which only a capabilities store has".

Tests:

- every existing capabilities test passes unchanged, which is AC 16's
  guard: `pytest tests/test_capabilities*.py tests/test_overrides_by_path.py
  tests/test_override_references.py`;
- new, in `tests/test_taxonomy_labels.py`: `FsTaxonomyStore.override_target`
  resolves each D4.2 case in a parent and child family built with
  `tests/inherit.py:34` (`demo_inheriting_core`):
  - the own path;
  - an inherited path;
  - the parent's full identifier, which gives the child's own identifier;
  - a non-source project, which is `Refused`;
  - the own identifier with nothing there, which is `NotFound`.

Done when the whole `pytest` passes and no capabilities test file was
edited.

## Step 6 — Store writes: `add`, `set_labels`, `update_term`

Changes `tcw/store/base.py`: the `TaxonomyStore` interface gains:

- `add(..., labels: dict | None = None)`;
- `set_labels(target, changes: dict[str, str | None]) -> tuple[FullId, bool]`;
- `update_term(..., labels=_UNSET)`;
- `TAXONOMY_EDITABLE_FIELDS` (`:1774`) gains `"labels"`.

Changes `tcw/store/fs.py`:

- `add` (`fs.py:2407`) checks `labels` with `labels_problems` **before
  `inherited = self.inherited_at(full)`** (`fs.py:~2454`). So the check
  runs on both the new-term branch and the `_add_override` branch, before
  any mkdir. The new-term branch writes `meta["labels"] = labels` when it
  is non-empty.
- `_add_override` (`:2480`) keeps only the labels whose value differs from
  `get_view(full).labels` (D4.1). Kept labels count as something given for
  the "nothing given differs" refusal.
- `set_labels`:
  1. `changes` is checked with `labels_problems`;
  2. `target = self.override_target(target)`;
  3. `d, meta = self._write_target(target)`;
  4. the new `meta["labels"]` is the existing own `labels` mapping with
     `changes` laid over it, `None` kept as an explicit `null` (D4.2). An
     existing entry that is not usable (a hand-written `a: 3`) is kept as
     it is, not silently dropped, so `tcw validate` still reports it. If the
     existing `labels` is not a mapping at all, `set` refuses with exit 2,
     saying to fix the file first;
  5. if the state file exists and its text equals
     `state_text(d / self.STATE_FILE, new_meta)` (`object_folders.py:468`,
     the function the writer itself uses), it returns `(term, False)` and
     writes nothing (D4.4). So "unchanged" means byte-for-byte. Otherwise it
     calls `self._write_meta(d, new_meta)`, which owns the mkdir and the
     rollback (`fs.py:2110-2116`; `capabilities set` relies on it at
     `:3400`), and returns `(target, True)`.

     A file someone formatted by hand (flow style, comments) is rewritten
     in TCW's own layout even when its content is unchanged, and is
     reported as written. That follows D4.4's byte-for-byte rule and is
     accepted.

  It returns the written full identifier and whether anything was written,
  `tuple[FullId, bool]`. It does **not** read the term back: for the
  project's own term `override_target` builds no view (`fs.py:3020-3027`),
  and a read-back through the view would raise `InheritedUnavailable`
  (exit 7) after a successful write whenever a parent cannot be read. The
  CLI needs only the identifier.
- `update_term` (`:2768`): a `labels` argument with the same set of
  changes, checked with the other provided fields **before** the revision
  check and before any write, and merged into `meta` in the same single
  `_write_meta`/`_write_entry` call (D9.2, S-8). The own-term-only refusal
  at `:2776-2778` stays.

Tests, in `tests/test_taxonomy_labels.py`, at the store level:

- AC 3 (the no-op);
- AC 6 (an override holding only labels, then `tier: null`);
- AC 14: `update_term(name=…)` keeps labels;
- AC 20, store half: `update_term(name=…, labels={"Bad": "x"})` raises,
  and the file is byte-for-byte unchanged;
- AC 25: `add` at an inherited path, refused when the labels are equal,
  and writing only the label when they differ;
- AC 27: `rm` of the override brings back the parent's labels;
- AC 6's last bullet: an override emptied of labels stays, and `check`
  reports nothing.

Done when `pytest` passes.

## Step 7 — CLI: `add --label` and `taxonomy set`

Changes `tcw/taxonomy/cli.py`:

- `add` gains `--label K=V` (action `append`). `_add` passes
  `labels=parse_changes(args.label or [], allow_clear=False)`.
- A new `set` command, beside `add`:
  - its help line is "change a term's labels";
  - prints: nothing; writes: the record, named on stderr;
  - examples: `taxonomy set invoice --label audience=public`,
    `taxonomy set invoice --label tier=`;
  - arguments: positional `path` (same help as `show`'s), and `--label`
    (append).

  `_set`:
  1. a usage error "give at least one --label" when none is given;
  2. `parse_changes(..., allow_clear=True)`;
  3. `full_id, wrote = st.set_labels(args.path, changes)`;
  4. `changed(st.changed)`;
  5. when `not wrote`, `say(f"{full_id}: no label changed")`.

`tests/test_cli_help_standard.py`: `SURFACE` (`:25`) gains
`"taxonomy set"`, and `assert len(SURFACE) == 47` (`:82`) becomes 48. If
`tests/test_documented_cli_surface.py` then fails because the guide does
not name `set`, the `docs/guide/cli.md` line for `set` is written in this
step rather than in step 13.

Tests, in `tests/test_taxonomy_labels.py`, through `main`:

- AC 1;
- AC 2;
- AC 3, including the stderr line;
- AC 4, each case leaving the file byte-for-byte unchanged;
- AC 5, all three bullets, in a `tests/inherit.py` family plus a third
  project that is not a source;
- AC 6, through the CLI;
- AC 25, through the CLI.

Done when `pytest` passes, including the help and documentation-surface
tests.

## Step 8 — The filter and `labels-by-project`

Changes `tcw/tree_scope.py`:

- `TreeRow` gains `labels_by_project: list[dict] | None = None`.
- `_grouped` (`:212-273`): **only when `not capabilities`** (the flag at
  `:216`), after `scope_rows`, for each row, it builds the entries from
  `by_id`:
  - one entry for the shown term, if it is in `by_id`;
  - one for each descendant object in `row.group` that is in `by_id`.

  The entries are sorted by their project's place in `covered.ids`, so the
  shown term is not forced first.

  Each entry is `{"project", "full-id", "labels"}`. The field is set only
  when there are two or more entries (spec D5.3, as revised with this
  plan). Ancestor chain members are not in `by_id` for taxonomy
  (`:228-229`), and get no entry. Under `all`, a group of P's override and
  an ancestor's term therefore has one entry, and no field.

  Capability rows never get the field (S1 of the plan review).
- `list_rows` (`:159`) and `listing` gain `labels: Filter | None = None`:
  - `_keep` (`:149-156`) tests `matches(obj.labels, f)`;
  - the grouped loop (`:187-197`) tests `row_matches(row.obj.labels,
    [e["labels"] for e in row.labels_by_project or ()], f)`.

  Taxonomy objects only: a `Capability` has no `labels` yet, so the
  filter is passed only by the taxonomy CLI. `getattr(obj, "labels", {})`
  keeps the shared code safe if it is ever called with capabilities.
- `scope_keys` (`:389-397`) adds `"labels-by-project"` when the row
  carries it.
- `show_row` passes `labels_by_project` through, as it passes `statuses`.
- `print_rows` (`:426-442`) is unchanged: warnings already follow the kept
  rows (AC 26).

Changes `tcw/taxonomy/cli.py`:

- `list` and `search` gain `--label EXPR` (append). Their handlers call
  `parse_filter` **before** `_covered(args)`, so a malformed filter exits
  2 before any store is read (AC 8), and pass `labels=` to `print_rows`.
- `_show` prints a `labels by project:` block, one line per entry
  (`  <project>: k: v, k: v`, or `(none)`), after the `labels:` lines,
  when `row.labels_by_project` is set.

Tests, in `tests/test_taxonomy_labels.py`:

- AC 7, every bullet, list and search;
- AC 8, asserting that the store is never opened, by monkeypatching
  `tcw.taxonomy.cli.covered_for` (the name the CLI imports) to fail;
- AC 9, every bullet, in a parent and child family where the child
  overrides `invoice` and owns `refund`. Also an `all` case: run in the
  child, where its override of `invoice` and the parent's term form one
  group, and the row has no `labels-by-project`;
- AC 16's guard: `tcw capabilities list --scope down --json` and
  `capabilities show … --scope down --json`, in a family where a child
  overrides a capability, carry no `labels-by-project` and no `labels` key.
  No existing test pins whole capability records under `down`
  (`test_scope_trees.py`, `test_scope_reader.py`, `tests/serve/test_scope.py`);
- AC 10;
- AC 26: two unrelated parents each declare a term at one path, which
  gives the clash warning (`clash_warning`, `base.py`). Filter it out and
  the warning is gone; without the filter it is there.

Also a test for D6.5's partial-view case under `own`: a child whose
parent's folder is removed lists its override, matched on its own labels
only. This is the cell the Coverage table leaves to the plan.

Done when `pytest` passes.

## Step 9 — The web server

Changes `tcw/serve/records.py`:

- `create_term` (`:199-232`): reads `labels = request.field("labels",
  dict, required=False)`, passes it to `store.add(labels=...)`, and maps
  `UsageError` to 400 as the other fields are mapped.
- `TERM_FIELDS` (`:235-237`) gains `"labels": "labels"`, so a PATCH's
  `fields.labels` reaches `update_term(labels=...)` in the one call that
  already exists (`:252`).

Tests, in `tests/serve/test_records.py`:

- AC 17: the list and detail answers carry `labels` equal to the CLI's
  JSON for the same scope, including `labels-by-project` under
  `scope=down`;
- AC 19, server half: the POST with labels; the PATCH with
  `{"audience": "x", "tier": null, "team": "billing"}` writes exactly
  that;
- AC 20, server half: a bad key or value is 400 with the file unchanged; a
  stale revision is 409 with the file unchanged; a name change plus a bad
  label is 400 with the file byte-for-byte unchanged;
- AC 14 through the PATCH route.

Done when `pytest` passes.

## Step 10 — The client model: types and the matcher

Changes:

- `web/client/src/model/types.ts`: `TaxonomyItem` (`:211-219`) gains
  `labels?: Record<string, string>` and `"labels-by-project"?: Array<{
  project: string; "full-id": string; labels: Record<string, string> }>`.

Creates:

- `web/client/src/model/labels.ts`:
  - `type Choice = { key: string; value: string }`;
  - `matchesChoices(labels, choices)`, which applies D6.4 to `K=V`
    choices only;
  - `rowMatches(item, choices)`, which is D6.5's per-entry rule;
  - `labelPairs(items)`: every `key = value` on the items and their
    `labels-by-project`, sorted;
  - `labelProblem(key, value)`: D2's rules, the same messages as
    `value_problem`.
- `web/client/src/model/labels.test.ts`:
  - imports `../../../../tests/fixtures/label-filter-cases.json`
    (`tsconfig.json` has `resolveJsonModule: true`; `vitest.config.ts`
    sets no root and includes `web/**`). It keeps the `match` cases whose
    every filter text contains `=` and not `!=`, splits each at the first
    `=` into a `Choice`, and runs them through `rowMatches`. It builds each
    item as `{"full-id": "t.taxonomy/x", owner: "t", labels,
    "labels-by-project": entries.map(...)}`. So both languages are checked
    against one file (D9.4, AC 21);
  - a test asserts the file has at least one such case, so an emptied
    file cannot pass silently;
  - unit tests for `labelPairs` and `labelProblem`.

Done when the web checks above pass.

## Step 11 — The client UI, and the built bundle

Changes `web/client/src/ui/content-views.tsx`:

- **The term page** (`:233-269`): after Vocabulary, a "Labels" `Field`
  whose value is the `key: value` lines in key order, when `term.labels`
  is non-empty. When the record has `labels-by-project`, also a "Labels by
  project" field, one line per entry (D9.1).
- **`TaxonomyFields`** (`:548-631`): a `LabelsInput`, shown on create and
  on edit:
  - rows of key and value `TextInput`s, each with a remove button, and an
    "Add label" button;
  - it keeps `draft.labels` as an ordered array of `{key, value}`;
  - a row error comes from `labelProblem`, or from a key used twice, and
    is shown under the row.

Changes `web/client/src/ui/app.tsx`, in three places:

- **Seeding the draft.** `enterCore` (`app.tsx:795-804`) adds
  `labels: Object.entries(term.labels ?? {}).map(([key, value]) => ({key,
  value}))` to the taxonomy draft. `original` is cloned from the draft, so
  it follows.
- **Create.** The create branch of `save` (`app.tsx:~858-872`) converts
  `draft.labels` to an object before the POST.
- **Edit.** The generic loop in `save` (`app.tsx:899-906`) sends every
  draft key whose JSON differs from `original`. For taxonomy, `labels` is
  skipped by that loop. In its place `fields.labels` is the set of changes
  between `original.labels` and `draft.labels`, both turned into objects:
  - changed or added keys carry their value;
  - removed keys carry `null`;
  - the key is left out when nothing changed.
- **Blocking a bad row.** `LabelsInput` reports each bad row (from
  `labelProblem`, or a key used twice) through `useRefusals` /
  `RefusalContext` (`web/client/src/ui/refusals.ts:13`), naming the row
  and the reason. `save` already refuses while
  `editorRefusals.pending` is non-empty (`app.tsx:847`). The Save button
  itself stays as it is: it is disabled only while saving
  (`content-views.tsx:496`).
- **The tree**:
  - a `labelFilter` state of `string[]`, each `"key = value"`, beside
    `kindFilter` (`:153`), because `FacetPopover` takes `string[]`
    (`content-views.tsx:111-127`). It is split back into `Choice`s, at the
    first ` = `, when matching;
  - a "Labels" `FacetPopover` beside Kind (`:1222-1237`), whose options
    are `labelPairs(data.taxonomy)` written as `key = value`, and which is
    hidden when that list is empty (AC 22);
  - `visible` (`:646-671`) also requires `rowMatches(item, choices)`, and
    its dependency array (`:670`) gains `labelFilter`;
  - `filtering` (`:685-691`) includes `labelFilter.length`, and the tree
    memo's dependency array (`~:708`) gains it.

Tests:

- `web/client/src/ui/content-views.test.tsx`:
  - AC 18: the field shown, the field absent, the field on an inherited
    term, and "Labels by project";
  - AC 19, client half: the exact PATCH body
    `{"audience": …, "tier": null, "team": "billing"}`, captured with the
    existing fetch mock;
  - AC 20, client half: each bad row is reported as a refusal naming the
    row, and Save sends nothing.
- `web/client/src/ui/app.test.tsx`:
  - AC 21: the facet options; one choice; two values of one key; two
    keys; a `labels-by-project` match;
  - AC 22: the facet is hidden with no labels.

Then run `pnpm build`, and commit the rebuilt `tcw/serve/dist/` in the
same step. `pnpm check:build` (CI) fails otherwise.

Done when these pass: the web checks above, `pnpm check:build`, and
`pytest tests/serve/test_static.py`.

## Step 12 — The records ledger

What `capabilities.yaml` declares, written with the CLI:

- `tcw taxonomy add Label --slug label --kind vocabulary`, with the
  description on stdin: "A key and value pair on a taxonomy record. TCW
  gives it no meaning; the project decides what it means."
- `tcw capabilities add taxonomy/label-a-term 'Label a term' --status
  Supported`, with a body on stdin describing `set`, `add --label`, the
  `null` clear and the override rule. Then
  `tcw capabilities set taxonomy/label-a-term --field
  'Subject=tcw.taxonomy/label,tcw.taxonomy/term'`. `capabilities add` has
  no `--field` (`tcw/capabilities/cli.py:286-306`).
- For each capability under `changed:` in `capabilities.yaml`
  (`taxonomy/browse-the-term-forest`, `search-terms`, `read-a-term`,
  `add-a-term`, `override-an-inherited-term`, `validate-the-taxonomy`,
  `web`, `web/editing`), its body is edited to describe what changed (the
  filter, `labels` and `labels-by-project` in JSON, `show`'s lines,
  `--label` on `add`, key-by-key combining, label validation, the page,
  the form, the facet). Each body is edited in its `description.md`, and
  `tcw capabilities path` gives the folder.

Done when `tcw validate` passes and `tcw capabilities drift` reports
nothing for this item's declarations.

## Step 13 — Documentation Sync

Run the `documentation-sync` skill. Every entry from `tcw work docs` was
evaluated:

| Entry | Fires? | What changes |
| --- | --- | --- |
| `README.md` [Public-API] | yes | the taxonomy section names labels, `taxonomy set` and `--label` in one or two sentences |
| `docs/guide/<topic>.md` [Guide-Topic-Change] | yes | Guide text must not use the phrases `tests/doc_vocabulary.py` bans ("no longer", "previously", "nodes"). **`multi-repo.md`**: where it explains `--scope down`, one paragraph on `labels-by-project` and how the filter treats a child's relabelling. **`taxonomy-and-capabilities.md`**: a "Labels" section covering the file key, quoting values, `add --label`, `set` with clearing as `null`, overrides key by key, the filter's three forms and its same-key rule, `--scope down` and `labels-by-project`, validation. **`cli.md`**: `set` in the command list; `labels` among every taxonomy record's keys and `labels-by-project` among the keys that appear only where they apply (`cli.md:236-262`, whose "Four keys" becomes "Five keys"); schema still 2. **`web-viewer.md`**: the Labels field, the form editor, the facet, and that inherited terms are relabelled with the CLI |
| `docs/release-notes/upcoming/<folder>.md` [Public-API] | yes | new file `docs/release-notes/upcoming/TCW-179-let-taxonomy-records-carry-arbitrary-metadata-and-filter-taxonomy-lists-by-it.md`, written in plain language. It must state that JSON records gain a key while the schema stays 2, and S-9's three outcomes for an older `tcw` |
| `docs/changelogs/upcoming/<folder>.md` [Any-Code-Change] | yes | new file of the same name. **Added**: `tcw/labels.py`, `taxonomy set`, `--label`, `labels-by-project`. **Changed**: `combine` for `labels`, `override_target` moved to the shared store, `term_record`. **Internal**: the tests updated in step 3 |
| `skills/<component>/SKILL.md` [Skill-Driven-Component] | yes | `skills/taxonomy/SKILL.md`: labels, `set`, `--label` on `add`, `list` and `search`, and when to use them |
| `docs/use-cases.md` [Project-Setup-Change] | yes | under S-9: a known-gap line saying that an older `tcw` drops labels from relabelled files and refuses newly created ones, and that a mixed-version family loses labels silently |
| `docs/guide/jira.md` [Jira-Change] | no | taxonomy is files in both modes; no ticket behavior changes |
| `skills/configure/references/<document>.md` [Configuration-Key-Change] | no | no configuration key is added; `labels` is a record key, not configuration |

Done when `pytest tests/test_upcoming_entries.py
tests/test_documented_cli_surface.py tests/test_cli_guide.py
tests/test_shipped_text.py` and the whole `pytest` pass.

## Coverage of the acceptance criteria

| AC | Step(s) |
| --- | --- |
| 1 | 6, 7 |
| 2 | 7 |
| 3 | 6, 7 |
| 4 | 1, 7 |
| 5 | 5, 7 |
| 6 | 6, 7 |
| 7 | 1, 8 |
| 8 | 1, 8 |
| 9 | 8 |
| 10 | 8 |
| 11 | 3 |
| 12 | 3 |
| 13 | 1, 4 |
| 14 | 6, 9 |
| 15 | 1, 2 |
| 16 | 5 |
| 17 | 9 |
| 18 | 11 |
| 19 | 9, 11 |
| 20 | 6, 9, 11 |
| 21 | 10, 11 |
| 22 | 11 |
| 23 | 2 |
| 24 | 2, 4 |
| 25 | 6, 7 |
| 26 | 8 |
| 27 | 6 |

## Verification

What the tests cannot check, run before review:

1. **The suite as CI runs it.**
   - From a clean shell in the repository root: bare `pytest`, not
     `python -m pytest`, and `pnpm install --frozen-lockfile && pnpm
     check:build`.
   - Then the web checks named at the top of this plan, which CI does not
     run.
2. **The browser, in the dedicated Claude Chrome profile** (never the
   default profile). Run `tcw serve` in a scratch family built with
   `python evals/seed_fixture.py --customized`, plus a child project. Then
   walk QA scenarios 10–13:
   - labels on a page;
   - "Labels by project" under `down`;
   - create and edit with labels;
   - a refused bad row;
   - the facet with one value, two values of one key, and two keys.

   Record what was seen as a comment on the ticket.
3. **An older `tcw` (QA scenario 14).** A file is refused by an older
   `tcw` only when its version line is a newer major or minor version
   (`project_files.py:~158`). Files are stamped with `__version__`
   (`project_files.py:132-134`), which stays 4.1.2 during implementation.
   So this check needs a build stamped 4.2:
   - in a scratch copy of the checkout, set `__version__ = "4.2.0"` in
     `tcw/__init__.py` and install that copy into a scratch virtual
     environment;
   - in a second scratch environment, `pip install 'tcw-cli==4.1.2'`;
   - with the first, create a labelled parent term, and relabel a term
     that already existed with a 4.1.2 version line;
   - with the second, read both. The first is refused, saying to upgrade.
     The second is read without its labels.

   This confirms the release note's S-9 text. It is not an automated test,
   because it needs a published version.
4. **The flat view end to end.** In the scratch family, run `tcw taxonomy
   list --scope down --json --label audience=public` from the top project
   and read the output. Its rows, `labels` and `labels-by-project` should
   be what a person filtering for a public audience would want.

## Notes

- The work is moved to `implement` before step 1's first code change
  (`tcw work advance TCW-179`), per CLAUDE.md. From then on `tcw/` is being
  edited, so the lifecycle is driven by hand, as CLAUDE.md says, until the
  edits are finished.
- **The release that ships this must be a minor version (4.2.0).** The
  S-9 outcomes in the spec and the release note hold only then. A patch
  cut such as 4.1.3 would let an older 4.1 `tcw` read new files silently.
  The release note says it needs 4.2, and the cut is
  `python scripts/cut_version.py minor`.
- No blockers. TCW-50 is related: whichever lands second puts the label
  filter before `--limit` (spec Notes).
