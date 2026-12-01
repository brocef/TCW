# Spec — Let taxonomy records carry arbitrary metadata, and filter taxonomy lists by it

## Capability changes

Planned changes to the records. `capabilities.yaml` declares them, and they
are written at implement.

- **New:** `tcw.capabilities/taxonomy/label-a-term`. Set or clear a term's
  labels with `tcw taxonomy set`, or give them when creating it with
  `tcw taxonomy add --label`.
- **Changed:**
  - `tcw.capabilities/taxonomy/browse-the-term-forest`: `list` filters on
    labels, and every `--json` row carries `labels`.
  - `tcw.capabilities/taxonomy/search-terms`: the same filter and key.
  - `tcw.capabilities/taxonomy/read-a-term`: `show` prints labels.
  - `tcw.capabilities/taxonomy/add-a-term`: `--label`.
  - `tcw.capabilities/taxonomy/override-an-inherited-term`: labels combine
    key by key across the inheritance chain.
  - `tcw.capabilities/taxonomy/validate-the-taxonomy`: checks the shape of
    `labels`.
  - `tcw.capabilities/web`: the viewer shows a term's labels and filters the
    taxonomy tree by label.
  - `tcw.capabilities/web/editing`: the term create and edit forms set and
    clear labels.
- **New taxonomy term:** `tcw.taxonomy/label` (Vocabulary). A label is a
  key and value pair on a record. TCW gives it no meaning; the project
  decides what it means.

## Problem

A project's taxonomy mixes the product terms its customers use with internal
technical terms. Today nothing in a record tells the two apart. A
non-technical reader gets every record.

- **Nothing stores this kind of information on a term.** A term's record
  holds `name`, `kind`, `relatesTo`, `vocabulary` and `parent`, and nothing
  else (`Term`, `tcw/store/base.py:1015-1047`; the reader,
  `FsTaxonomyStore._record`, `tcw/store/fs.py:2360-2391`). A key a person
  writes into `tcw-taxonomy.yaml` by hand is ignored without a word. I
  checked this: adding `labels: {audience: public}` to a fixture term left
  `tcw validate` at "0 errors, 0 warnings", and `tcw taxonomy show --json`
  did not print the key.
- **Nothing filters on it.** `tcw taxonomy list` takes only `--scope` and
  `--project` (`tcw/taxonomy/cli.py:132-141`), and `search` takes only its
  text (`:194-202`). The only filters the shared list code knows are
  `status`, `namespace` and `query` (`_keep`, `tcw/tree_scope.py:149-156`;
  the grouped rows, `:187-197`).
- **The flat view cannot carry it.** A list row is `term_record`: full-id,
  owner, parent, overrides, name and kind (`tcw/tree_scope.py:58-67`). This
  is what `tcw taxonomy list --scope down --json` prints for each record, so
  a flat view built from it cannot be filtered either.
- **A term can't be edited from the CLI.** `tcw taxonomy` has `add`, `rm`,
  `rename` and `move`, but no `set` (`tcw/taxonomy/cli.py:128-203`). The
  store's `update_term` (`tcw/store/fs.py:2768`) is reached only from the
  web viewer's PATCH route (`tcw/serve/records.py:240-252`), and it refuses
  an inherited term (`fs.py:2776-2778`).
- **The web viewer shows none of it.**
  - The term page draws Kind, Owner, Parent, Relates to and Vocabulary
    (`web/client/src/ui/content-views.tsx:233-269`).
  - The term form edits Name, Kind, Slug, Parent, Relates to and Vocabulary
    (`TaxonomyFields`, `content-views.tsx:548-631`).
  - The server's create and update routes accept only those fields
    (`create_term` and `TERM_FIELDS`, `tcw/serve/records.py:199-237`).
  - The taxonomy tree's only facet is Kind (`web/client/src/ui/app.tsx:1222-1237`),
    which it applies on the client (`visible`, `app.tsx:646-671`).
  - The client's `TaxonomyItem` type has no labels field
    (`web/client/src/model/types.ts:211-219`).

What the design must not block. The intended follow-up lets a capability
take its public or internal standing from the taxonomy entries it links to,
or from labels of its own. A capability already has "metadata fields", but
they are a **closed** set: `CAP_FIELDS` (`tcw/store/base.py:1226-1229`).
They are stored as top-level keys of `tcw-capability.yaml`, set with
`capabilities set --field K=V` (`tcw/capabilities/cli.py:117-137, 322-325`),
and `check` reports any other key as `unknown field`
(`tcw/store/fs.py:3563-3564`). Whatever this change adds has to fit beside
that closed set without colliding with it.

## Goals

1. A taxonomy term can carry **labels**: any number of key and value pairs,
   whose meaning the project decides.
2. Labels can be set and cleared from the CLI, on a term the project owns
   and, through an override, on one it inherits.
3. `tcw taxonomy list` and `tcw taxonomy search` can keep only the terms
   whose labels match.
4. Every taxonomy `--json` record (`list`, `search`, `show`) carries the
   term's labels as the project sees them, so a flat view built from
   `list --scope down --json` can be filtered without reading each record.
5. The web viewer shows a term's labels. It sets and clears them when it
   creates or edits a term the project owns, and it filters the taxonomy
   tree by label.
6. Everything above can be given to capabilities later **unchanged**: the
   same file key, the same `--label` syntax, the same JSON key, the same
   filter rules and the same combining rule.

## Non-goals

- **Capabilities.** No capability gains labels or a label filter, and none
  derives labels from its taxonomy links. `capabilities list --json` is
  unchanged. That is the follow-up the request names. The follow-up will
  need a rule for a capability whose links disagree (in this repo 78 of 111
  capabilities link to more than one taxonomy entry) and a default for one
  with no links (3 of 111).
- **Hiding links.** The filter is shallow. A record that passes still shows
  `parent`, `relatesTo` and `vocabulary` values naming records that did not
  pass, unchanged.
- **Labelling an inherited term in the web viewer.** The viewer edits only
  the project's own terms today (`update_term` refuses the rest,
  `fs.py:2776-2778`). It does not write overrides, so relabelling an
  inherited term stays a CLI action (`tcw taxonomy set`, D4.2).
- **A label filter in the web server's list route, and in the URL.** The
  tree filters on the client, as it does for Kind, and the filter is not
  kept in the page's address, as Kind's is not.
- **A `!=` or "has key" filter in the web viewer.** Its facet offers
  `key = value` choices only. The free-text filter already matches label
  text, because it searches each record's JSON (`app.tsx:663-668`).
- **Label values that are not text.** Lists, numbers, booleans and nested
  mappings are refused. A tag-like use is written as a key and a value, for
  example `audience: public`.
- **A general `taxonomy set`.** This change's `set` changes labels only.
  Changing name, kind or links from the CLI is separate work.
- **A filter on a label being absent.** `--label K!=V` already keeps the
  records that have no `K`. A form for "has no `K` at all" is not added.
- **Any meaning given by TCW.** No label key is reserved or interpreted.
  `audience` is only the example the documentation uses.

## Design

### D1. The word: "labels", not "metadata"

The feature is called **labels**: the file key `labels`, the option
`--label`, and the JSON key `labels`. "Metadata" is not used, because
capabilities already call their closed fields "metadata"
(`tcw/capabilities/cli.py:322-323`; `Capability` docstring,
`tcw/store/base.py:1268`). Calling the open set by the same word would make
"set a capability's metadata" ambiguous once capabilities gain labels.

### D2. Where labels live and their shape

- A term's `tcw-taxonomy.yaml` may hold a `labels:` mapping.
- **Keys** follow TCW's naming rule for keys, `KEY_PATTERN`: lowercase
  letters and digits in words joined by single hyphens
  (`tcw/project_files.py:52`).
- **Values** are non-empty text on one line, or `null`.
- `null` is the clear value, and clearing always writes it (D4.2). Over a
  value the term inherits for that key, it removes that value. Over none, it
  means the same as leaving the key out.
- An absent, empty (`{}`) or `null` `labels:` means the term has no labels
  of its own. It does **not** remove inherited labels; only a `null` for
  one key does that.
- The file is read with YAML's safe loader (`fs.py:770-771`), so an
  unquoted `yes`, `on`, `true`, a number or a date is read as something
  other than text, and D7 reports it. The documentation and D7's message
  say to quote such values.

For capabilities later, `labels` is one more key that `check` accepts
beside `CAP_FIELDS`. It does not join that closed set, so `--field` and
`--label` do not overlap.

### D3. Combining across the inheritance chain

Labels combine **key by key**, which is different from every other field:

- Walking from the farthest member of the chain to the nearest
  (`combine`, `tcw/store/base.py:472-536`), each member's `labels` entries
  are laid over what came before.
- A `null` value removes that key.
- Today a mapping held under a top-level key would be replaced whole
  (`base.py:515-523`). That is why this needs a rule of its own.

The combined labels are the term's labels as the project sees it. The rule
sits in `combine`, which reads no file and serves every store and both axes
(`base.py:482-483`). So capabilities get the same rule later without a
second implementation.

Example: a parent declares `audience: public` and `tier: core`. A child's
override declares `audience: internal`. The child sees `audience: internal`
and `tier: core`.

What `combine` does with a declaration it cannot use. It never raises over
labels, because it runs on every read and inside `check` itself
(`_combined_or_problem`, `fs.py:2675`). A failure there would hide the very
mistake D7 must report, in the owner and in every project that inherits
from it.

- A `labels` value that is `null` or not a mapping counts as "no labels of
  its own" for that member. The existing rule that a `null` top-level value
  removes the key (`base.py:518-520`) does not apply to `labels`.
- Within a mapping, an entry whose key is not text or whose value is
  neither text nor `null` is skipped. So a parent's hand-written `{a: 3}`
  never reaches the JSON as a number.
- `declared_by["labels"]` names the nearest member that declares any usable
  label. Nothing reads it for taxonomy today, and the capabilities
  follow-up must not rely on it meaning more than that.

### D4. Setting labels

1. `tcw taxonomy add … --label K=V` (repeatable) writes the new term's
   labels. At a path the project inherits, `add` writes an override, and
   the labels are among what that override holds
   (`_add_override`, `fs.py:2480-2510`). As for the other fields there, a
   label whose value equals the inherited one is left out of the override.
   The "nothing given differs" refusal counts a label that does differ as
   something given.
2. `tcw taxonomy set <term> --label K=V [--label …]` is a new command. It
   sets each key. `--label K=` (empty value) clears it by writing
   `K: null`, always. That is what `capabilities set --field K=` does
   (`_merge_meta`, `fs.py:3366-3373`), so `set` needs no view to decide how
   to clear. Which term it writes is decided by **the rule `capabilities
   set` follows** (TCW-112 plan choice 9, `override_target`,
   `fs.py:3009-3035`), so both commands treat their input the same way:
   - the project's own full identifier, or a path where the project has a
     term of its own: that term. Its own full identifier where it has none
     is exit 4.
   - a path the project only inherits: the project's override at that path,
     created if needed, holding only the labels given. Organising folders
     above it may be created as for any override.
   - another project's full identifier: that project must be one of this
     project's sources, and the identifier a member of the path's chain;
     then the project's override at that path is written, as above. A
     project that is not a source, or an identifier not in the chain, is
     refused with exit 3, and nothing is written in either project.

   `set` takes no `--scope`. A descendant's term is never a source, so it
   is refused as above.

   Clearing the last label of an override that holds nothing else leaves
   that override in place, holding `null` values. That is a valid object
   (`object_folders.py:271-291`; `_incomplete` applies only to a chain of
   one, `fs.py:2688`). `tcw taxonomy rm` removes it.
3. Usage errors, all exit 2, all before anything is written:
   - `--label` without `=` in `set` or `add`;
   - a key outside `KEY_PATTERN`;
   - a value with a line break;
   - the same key given twice in one command;
   - `set` with no `--label`.
4. `set` prints nothing on stdout and names each file it wrote on stderr,
   as `capabilities set` does. A `set` whose result would leave the
   project's own state file byte-for-byte as it is writes nothing, says so
   on stderr, and exits 0. "Change nothing" is judged on that file, not on
   the view. So `set K=V` on an override where `V` is only inherited still
   writes `K: V` into the override.
5. The store interface gains:
   - `Term.labels`;
   - a `labels` argument to `TaxonomyStore.add`;
   - `override_target`, moved from the capabilities store
     (`base.py:1355`, `fs.py:3009`) to the shared tree store, so both axes
     resolve a write's target by one rule;
   - a store operation that sets and clears labels on the target
     `override_target` returns, creating the override when needed;
   - a `labels` argument to `update_term`, for the web viewer (D9.2).
     It takes the same set of key changes and is validated before any write.
     It is applied in the same single write as the other fields, under the
     same revision check.

   The plan names the new operation and its signature. The CLI and the web
   routes call these operations, and neither writes files itself. Key and
   value checks are one shared function used by `add`, `set`,
   `update_term` and D7.

### D5. Reading labels

1. `term_record` (`tcw/tree_scope.py:58-67`) gains `"labels"`, after
   `"kind"`: an object of the combined labels with keys sorted, `{}` when
   there are none. `term_detail` inherits it. So `list --json`,
   `search --json`, `show --json` and the web server's records all carry it.
2. `tcw taxonomy show` (text) prints, after the `kind:` line, a `labels:`
   line followed by one indented `  <key>: <value>` line per label, in key
   order. Nothing is printed when there are none.
3. **Labels per project, under `--scope down` and `all`.** There a
   descendant's override of a term is folded into the row of the term it
   overrides, and the row shows that term (`scope_rows`,
   `base.py:604-620`; `_grouped`, `tree_scope.py:262-268`). The row's
   `labels` are the shown term's. So, without more, a child that relabels a
   parent's public term as internal would be invisible in the flat view.
   A row with two or more entries (defined next) therefore also carries
   **`labels-by-project`**: one entry for the shown term and one for each
   descendant's object in the group, each `{"project", "full-id",
   "labels"}`, with that object's labels as its owner sees them. An
   ancestor's term that joins the group under `all` gets no entry of its
   own: taxonomy does not read ancestors there (`_grouped`,
   `tree_scope.py:228-229`), and its labels are already combined into the
   shown term's. Entries
   are in scope order. This mirrors capabilities' `statuses`
   (`base.py:625-628`), which answers the same question for Status.
   `show` under those scopes prints the same as a `labels by project:`
   block, one line per project, after the `labels:` lines. A row with only
   one entry carries no `labels-by-project`. Under `all`, that includes a
   group of the project's override and an ancestor's term: the override's
   labels already combine the ancestor's. Capability rows never carry it.
4. **The JSON schema number stays 2.** This is an added key in an existing
   record. Readers of schema 2 that ignore unknown keys keep working.
   Schema 2 itself came with 4.0's breaking change to identifiers
   (`docs/changelogs/v4.0.0.md:471`). Adding a key is not that kind of
   change.

### D6. The filter

`tcw taxonomy list` and `tcw taxonomy search` take `--label <expr>`,
repeatable:

1. `K=V` keeps a term whose combined labels hold `K` with exactly `V`. The
   match is case-sensitive and whole-value.
2. `K!=V` keeps a term that has no `K`, or whose `K` is not `V`.
3. `K` keeps a term that has `K`, with any value.
4. Several `--label K=V` options **for the same key** keep a term that
   matches **any** of them (`--label audience=public --label
   audience=partner`). Every other combination must **all** hold. Without
   this rule, two values for one key could never both match, and the web
   viewer's facet (D9.3) offers exactly that choice.
5. What is matched, by scope:
   - Under `own`, `up` and `--project`: the term's combined labels.
   - Under `own`, when the project's view cannot be built, the rows are the
     project's own declarations alone, marked partial
     (`tree_scope.py:138-146`), so an override is matched on its own labels
     only. The existing warning already says the view could not be built.
   - Under `down` and `all`: a row is kept when the whole expression matches
     its shown term's labels, **or** matches any one entry of its
     `labels-by-project` (D5.3). Each entry is tested on its own; keys are
     never combined across projects. The row printed is unchanged: the same
     `labels`, `labels-by-project` and `overridden-by` as without the filter.

   The filter drops rows and nothing else. `projects` and the exit code are
   what the same command gives without `--label`. The view warnings follow
   the kept rows, as they already do for `search` (`print_rows`,
   `tree_scope.py:433-436`).
6. It is shallow (see Non-goals). A kept row's `parent`, and in `show`, its
   `relatesTo` and `vocabulary`, are printed unchanged.
7. A malformed expression is exit 2 before anything is read:
   - empty;
   - an empty key, or a key outside `KEY_PATTERN`;
   - `=V`;
   - `K=` or `K!=` with no value.

The filter is added to the shared list code beside `status`, `namespace`
and `query` (`_keep` and the grouped loop, `tree_scope.py:149-197`). It is
not added in `tcw/taxonomy/cli.py`. The parser for `K=V`, `K!=V` and `K`,
and the matcher, are written once and do not depend on the axis. This is
what makes Goal 6 hold.

### D7. Validation

`tcw validate`, through the taxonomy `check`
(`_term_findings`, `fs.py:2699-2733`), reports these errors in a term's own
declaration, naming the term's state file:

1. `labels` that is not a mapping (or `null`);
2. a key outside `KEY_PATTERN`;
3. a value that is not text or `null`, is empty, or has a line break.

An inherited term's labels are its owner's to check, as its references
already are (`fs.py:2718-2721`).

### D8. What keeps labels unchanged

Labels are part of the state file, so the operations that rewrite or move a
term keep them:

- `update_term`, the web viewer's edit, starts from the declaration as
  stored (`meta = self._state(d)`, `fs.py:2800`) and changes only the keys
  it is given;
- `rename` and `move` move the folder;
- `rm` of an override returns the term to its inherited labels.

Criterion 14 pins the first, criterion 27 the last. `rename` and `move`
follow from where the file sits.

### D9. The web viewer

1. **Showing labels.** The term page shows a "Labels" field after
   "Vocabulary", one `key: value` per line in key order, when the term has
   any. The labels shown are the combined ones from the record
   (`labels`, D5.1), so an inherited term shows its labels too. A term with
   none shows no field. When the record carries `labels-by-project` (D5.3,
   under the `down` and `all` scopes), the page also shows a "Labels by
   project" field, one line per project. `TaxonomyItem` gains
   `labels?: Record<string, string>` and `labels-by-project?`.
2. **Editing labels.** The term form gains a "Labels" editor, both when
   creating and when editing: one row per label with a key box, a value
   box and a remove button, and an "Add label" button. Key and value are
   checked in the form by D2's rules, and saving is blocked while a row
   breaks them, saying which row and why.
   - On **create**, the form sends `labels` as a mapping, and `create_term`
     passes it to `store.add` (D4.1).
   - On **edit**, the form sends only what changed, under
     `fields.labels`: each key set to a new value, and each key removed set
     to `null`. The server passes it to `update_term`'s `labels` argument
     (D4.5), together with any other changed field. So a removed label is
     written as `null`, exactly as `tcw taxonomy set K=` writes it.
   - The edit is one write under the existing revision check
     (`core_revision`, `fs.py:2792-2797`). The check covers every chain
     member's state file (`_chain_texts`, `fs.py:2098-2108`), and the
     draft and revision come from the same read (`app.tsx:795-806`), so a
     stale view cannot write a wrong `null`: it is refused as any other
     stale edit is. A bad label refuses the whole save, and nothing is
     written, including other fields changed in the same save.
   - A bad key or value that reaches the server is a 400 naming the field,
     as other refused values are (`usage`, `records.py`).
   - Inherited terms keep the "owned by" state they have today (Non-goals).
3. **Filtering the tree.** The taxonomy filter bar gains a "Labels" facet
   beside Kind (`app.tsx:1222-1237`). It uses the same `FacetPopover`, and
   its options are every `key = value` pair present on the loaded terms,
   sorted, including those in `labels-by-project`. A term stays in the tree
   when it matches D6.4's rule over the choices (any choice for the same
   key, all keys), tested as D6.5 tests it: against its own labels, or any
   one entry of its `labels-by-project`. The facet joins the
   `filtering` test (`app.tsx:685-691`), so the tree is pruned as it is for
   Kind. With no labels on any loaded term, the facet is not shown.
4. **One rule.** The client's matcher implements D6.1, D6.4 and D6.5's
   per-entry rule. Its cases live in **one shared data file** in the
   repository. The Python test and the client unit test both read that
   file, so changing the rule in one language without the other fails a
   test (criterion 21). Two copied tables would not guarantee that.

## Abstraction litmus test

- **The labels field on a term, and its read** (`Term.labels`,
  `list_all`, `get_view`, the JSON records): model and store interface.
  Any store can keep a map of text to text beside a record. Taxonomy is
  repository files in both backends, so the work backend is not involved.
- **Setting and clearing labels, override included** (D4.5): a new store
  operation, model and interface. A non-filesystem store would update one
  record's map, or write an override record. Nothing in it needs a folder.
- **`override_target` on both axes** (D4.5): moved to the shared store
  interface. It reads only identifiers, sources and chains, which every
  store has.
- **`labels-by-project`** (D5.3): built from the scope rows and each
  member's record, which the shared scope code already reads.
- **Key-by-key combining** (D3): inside `combine`, which already works on
  plain data for every store.
- **The filter** (D6): applied to records after they are read, in the
  shared list code. Any store answers it, because it needs only what the
  store already returns.
- **The web routes** (D9.2): `create_term` and `update_term` call the same
  store operations as the CLI. They add no operation of their own.

No operation is a filesystem detail.

## Use cases

- **UC-1, a single project.** Labels are optional. A project that never
  writes one sees `"labels": {}` added to each JSON record and nothing else.
  Text output is unchanged, and `show` prints no `labels:` line.
- **UC-2, a library other projects read.** A reader relabels a library
  term only through its own override (D4.2), which the reader owns.
  Naming the library's term by its full identifier writes the reader's
  override, as `capabilities set` already does, never the library's file.
  Naming a project the reader does not inherit from is exit 3. A library
  that adds or changes labels changes what its readers' filters keep. This
  is the same kind of change as renaming a term, and only the readers see
  it.
- **UC-3 and UC-4, a monorepo and many repositories.** The motivating case:
  `list --scope down --json` from the top project shows each record's
  combined labels (D5.1), and each project's labels where a descendant
  overrides the term (D5.3). The filter matches any of them (D6.5).
  Several levels of inheritance combine key by key (D3). Where the store
  sits does not matter, because labels are read wherever the record is
  read.
- **UC-8, several separate families on one machine.** Not touched. Labels
  travel only along the parent links that already carry taxonomy.
- **UC-6, a related project not on this machine.** Unchanged. That project
  is reported unavailable as today, and the filter applies only to the rows
  that were read (D6.5).
- **UC-7, a public library read by private projects.** Labels are written
  only into the project running the command (D4.2), so a reader's labels
  never reach the library.
- **S-3, the backends.** Not touched. Taxonomy is files in both modes.
- **S-9, upgrades.** This changes a file format, so it ships in a minor
  release. New code reads every older term file, which simply has no
  labels. Old code reading new files is not a constraint, but the spec
  records what happens:
  - A term **created** by the new `tcw` is stamped with its version
    (`state_text`, `object_folders.py:468-475`), so an older `tcw` refuses
    it and says to upgrade (`project_files.py:162-164`).
  - A term that already existed and is **relabelled** keeps its old version
    line, so an older `tcw` reads it and silently drops the labels, as it
    drops any unknown key today (probe above).
  - In a family whose projects run mixed versions, which S-9 expects, an
    older child's view drops a parent's labels without saying so.

  The release note says all three.
- **S-8, partial failure.** A web save is one write (D9.2), so a refused
  label never leaves a changed name behind. `set` writes one state file
  through the store's existing atomic write, which may create the
  override's folder first. A failure after that leaves an organising folder
  or an empty override, and the store's existing rollback for a failed
  write applies.
- **S-7, several people at once.** A web edit of labels goes through the
  revision check every term edit has (D9.2). A CLI `set` behaves as the
  other CLI writes do: it writes the file as it reads it, and does not check
  a revision.
- **UC-5, S-1, S-2, S-4, S-5, S-6, S-10 and S-11.** Not touched. No Jira
  search, no person or harness assumption, and no git state. The only new
  files and folders are overrides that `set` writes into the active
  project's own taxonomy folder (D4.2).

Checklist answers:

1. Where does it look for things? Where taxonomy already looks; nothing is
   located anew.
2. Whose things does it touch? Only the active project's own terms and
   overrides (D4.2).
3. Does it read across projects? Through the existing view and scope code
   (D3, D6.5).
4. Which backends? Files and Jira are the same, because taxonomy is files.
5. Who is it for? No one has to be present.
6. Which harness? It is the CLI and the web viewer, neither of which
   depends on the harness.
7. What if it stops halfway? See S-8.
8. What does the single project pay? One empty key per JSON record.
9. What does an older or newer TCW see? See S-9.
10. Does it test the setup it claims? The criteria for scope and override
    use a fixture with a parent and a child (criteria 5, 6, 9, 23 and 24).

## Acceptance criteria

Every criterion runs in a fixture project. "Parent" and "child" mean a child
project that names the parent with `inherit: [taxonomy]`.

1. `tcw taxonomy add Invoice --label audience=public --label tier=core`
   writes `labels: {audience: public, tier: core}` into the new term's
   `tcw-taxonomy.yaml`. Then `tcw taxonomy show invoice --json` has
   `"labels": {"audience": "public", "tier": "core"}` after `"kind"`.
2. `tcw taxonomy set invoice --label audience=internal` changes only that
   key, `tier` remains. It prints nothing on stdout, names the state file on
   stderr, and exits 0.
3. `tcw taxonomy set invoice --label tier=` writes `tier: null` into the
   file. `show --json` then has no `tier`. Running it a second time writes
   nothing, says on stderr that nothing changed, and exits 0.
4. `tcw taxonomy set invoice` (no `--label`); `--label tier` in `set`;
   `--label Bad_Key=x`; a value with a line break; and `--label a=1 --label
   a=2` each exit 2 and leave the file byte-for-byte unchanged.
5. Run in the child:
   - `tcw taxonomy set parent.taxonomy/invoice --label a=b` writes the
     child's override at `invoice`, as `capabilities set` does for a parent's
     capability. The parent's file is byte-for-byte unchanged.
   - The same command naming a project that is not one of the child's
     sources exits 3 and writes nothing in any project.
   - Naming `child.taxonomy/nothing-here`, where the child has no term of
     its own, exits 4.
6. In the child, where the parent's term `invoice` has `audience: public`
   and `tier: core`:
   - `tcw taxonomy set invoice --label audience=internal` creates the
     child's override holding only `labels: {audience: internal}`.
   - `tcw taxonomy show invoice --scope up --json` shows
     `{"audience": "internal", "tier": "core"}`.
   - After `tcw taxonomy set invoice --label tier=`, the override holds
     `tier: null`, and the view shows only `audience`.
7. With terms labelled `audience: public`, `audience: internal`, and one
   unlabelled term:
   - `list --label audience=public` prints only the first.
   - `list --label audience!=public` prints the other two.
   - `list --label audience` prints the first two.
   - `list --label audience=public --label tier=core` prints only terms that
     match both.
   - `list --label audience=public --label audience=internal` prints the
     first two (the same key: any).
   - The same holds for `search <text> --label …` over the terms that match
     the text.
8. `--label ""`, `--label =x`, `--label a=`, `--label a!=` and
   `--label Bad_Key` on `list` each exit 2 before any store is read.
9. Run from the parent. The parent's `invoice` has `audience: public`, and
   the child overrides it with `audience: internal`. The child also has a
   new term of its own, `refund`, with `audience: internal`.
   - `tcw taxonomy list --scope down --json` has one `invoice` row. Its
     `labels` are `{"audience": "public"}`. Its `labels-by-project` lists
     the parent's term with `public`, then the child's override with
     `internal`.
   - `--label audience=internal` keeps that `invoice` row, through the
     child's entry, and keeps `refund`.
   - `--label audience=public` keeps the `invoice` row and drops `refund`.
   - `projects` is the same with and without `--label`.
   - `show invoice --scope down` (text) prints a `labels by project:` block
     naming both projects.
10. A kept term whose `relatesTo` names a term the filter dropped still
    shows that reference, unchanged, in `show`. Its `parent` in the list
    row is likewise unchanged.
11. Every record of `tcw taxonomy list --json` and `search --json` has a
    `labels` key, `{}` for a term with none. The document's `schema` is 2.
12. `tcw taxonomy show invoice` (text) prints `labels:` and then
    `  audience: internal` and `  tier: core`, in key order, after `kind:`.
    A term with no labels prints no `labels:` line.
13. `tcw validate` reports an error naming the state file for each of
    these, written by hand:
    - `labels: [a]`;
    - `labels: {Bad: x}`;
    - `labels: {a: 3}`;
    - `labels: {a: ""}`;
    - `labels: {a: "x\ny"}`.

    `labels: {a: null}` in an override is not an error. The message for
    `labels: {a: yes}` says to quote the value.
14. A web-viewer edit of a labelled term's name (`PATCH /api/taxonomy/…`)
    leaves its `labels` in the file unchanged.
15. The `--label` expression parser and the label matcher are defined
    outside `tcw/taxonomy/` and take no axis argument. The key-by-key rule
    is inside `combine` in `tcw/store/base.py`. A unit test calls `combine`
    with `axis="capabilities"` and gets the same key-by-key result as with
    `"taxonomy"`.
16. `tcw capabilities list --json` and `capabilities show --json` print
    exactly what they printed before this change. Existing capabilities
    tests pass unchanged.

The web viewer. Server criteria run against the server in the test suite;
client criteria are component tests in `web/client`.

17. `GET /api/taxonomy` and `GET /api/taxonomy/<term>` answer `labels` for
    each term, equal to what `tcw taxonomy list --json` and `show --json`
    print for the same scope.
18. The term page shows a "Labels" field listing `audience: public` and
    `tier: core`, in key order, for a term with those labels. That includes
    an inherited term. A term with no labels shows no "Labels" field.
19. Creating a term in the form with labels `audience = public` sends them
    in the POST, and the new term's file holds them. Editing an own term
    to change `audience`, remove `tier`, and add `team = billing` sends
    exactly `{"audience": <new>, "tier": null, "team": "billing"}`. After
    the save, the file holds the new `audience`, `team: billing` and
    `tier: null`, and the page shows no `tier`.
20. In the form, a key `Bad_Key`, an empty value, a value with a line break,
    or two rows with the same key each block saving and name the row. A
    PATCH sent straight to the server with any of these is a 400, and the
    file is unchanged. A PATCH carrying `labels` with a stale `revision` is
    refused as other stale edits are, and the file is unchanged. A PATCH
    that changes the name **and** carries a bad label is a 400, and the
    file is byte-for-byte unchanged: the name is not written either.
21. The taxonomy tree's "Labels" facet lists every `key = value` pair on
    the loaded terms. Choosing `audience = public` keeps only the matching
    terms (and the folders above them). Choosing `audience = public` and
    `audience = internal` keeps both. Adding `tier = core` keeps only terms
    that also match it. Under `--scope down`, with criterion 9's fixture,
    choosing `audience = internal` keeps `invoice`, and its page shows
    "Labels by project". The Python matcher's test and the client
    matcher's unit test both read their cases from one shared data file,
    which the plan names.
22. With no labels on any loaded term, the "Labels" facet is not shown.

Added after the adversarial review:

23. Combining, with a parent's `invoice` holding `audience: public` and
    `tier: core`:
    - a child override holding `labels: null` sees both labels;
    - one holding `labels: {}` sees both;
    - one holding `labels: [a]` sees both, and `tcw taxonomy list` exits 0.
24. A parent term holding `labels: [a]` by hand: `tcw validate` in the
    parent reports it, naming the file. `tcw taxonomy list --scope up` in
    the child still succeeds, and shows that term with `"labels": {}`. A
    parent holding `labels: {a: 3}` gives the child no `a`.
25. `tcw taxonomy add Invoice --label audience=public`, at a path the
    project inherits where the inherited term already has
    `audience: public` and no other given field differs, is refused as
    "nothing given differs". With `--label audience=internal`, it writes an
    override holding only that label.
26. With a view warning for an id-path whose term `--label` drops,
    `tcw taxonomy list --label …` does not print that warning. Without
    `--label`, it does.
27. `tcw taxonomy rm` of the child's override from criterion 6 makes
    `show invoice --scope up --json` give the parent's labels again.

### Coverage

The numbered Design rules, crossed with the criteria. A cell names the
criterion that checks the rule, or says `n/a` with the line that makes it
n/a.

| Rule | Checked by | Notes |
| --- | --- | --- |
| D2 keys and values | 1, 4, 13 | |
| D2 `null` clears, always written | 3, 6, 13 | |
| D2 whole `labels` null or `{}` keeps inherited | 23 | |
| D3 key-by-key combining | 6, 15 | |
| D3 never raises; skips values that are not text | 23, 24 | |
| D4.1 `add --label`, own and override | 1, 25 | |
| D4.2 target rule (own, inherited path, parent's full identifier, not a source, own identifier with nothing there) | 2, 6, 5 | |
| D4.2 emptied override kept | 6 | `rm` removes it: 27 |
| D4.3 usage errors | 4 | |
| D4.4 output, and "change nothing" judged on the file | 2, 3 | |
| D4.5 store operations, `update_term` labels | 2, 6, 19, 20 | through the CLI and the server |
| D5.1 JSON key | 1, 9, 11 | |
| D5.2 text `show` | 12 | |
| D5.3 `labels-by-project` | 9, 21 | |
| D5.4 schema stays 2 | 11 | |
| D6.1–D6.4 expressions | 7 | |
| D6.5 what is matched, by scope | 7, 9 | the partial-view case under `own`: the plan names a test |
| D6.5 warnings follow kept rows | 26 | |
| D6.6 shallow | 10 | |
| D6.7 malformed | 8 | |
| D7 validation | 13, 24 | |
| D8 edits keep labels | 14, 27 | rename and move: n/a, folder moves keep the file (`FsTreeStore.move`, `tcw/store/fs.py:2044`) |
| D9.1 showing labels | 17, 18, 21 | |
| D9.2 editing labels, one write | 19, 20 | inherited terms: n/a, unchanged (`update_term` refuses them, `fs.py:2776-2778`) |
| D9.3 tree facet | 21, 22 | |
| D9.4 one shared case file | 21 | |
| Goal 6 axis-neutral | 15, 16 | |

## Risks

- **The combining rule becomes a special case.** `combine` treats every
  other key as replace-whole (`base.py:515-523`). Making `labels` merge key
  by key is one named exception. If it were written as "every mapping
  merges", it would silently change how any future mapping field inherits.
  The plan must name `labels` alone.
- **Consumers of the list JSON.** A tool that compares the whole record, or
  refuses unknown keys, sees a new key. The schema stays 2 by decision
  (D5.4). The release note must say so, and must say what an older `tcw` does with labelled files (S-9).
- **Filtering hides context.** A reader of a filtered list may follow a
  `relatesTo` to an internal term. This is accepted by the request (Non-goals).
- **The follow-up's rule is still open.** Goal 6 keeps the mechanics
  reusable. It does not settle how a capability with disagreeing links is
  labelled. That decision belongs to the follow-up.

## Notes

- Documentation entries this change is expected to fire, for the plan to
  name: `docs/guide/taxonomy-and-capabilities.md` (labels, `set`, the
  filter); `docs/guide/cli.md` (the `labels` key in records); the `taxonomy`
  skill; and this item's `upcoming/` changelog and release-note files.
- The follow-up for capabilities should be filed when this item reaches qa,
  carrying the counts in the request and the open rule in Risks, and these
  points from the adversarial review:
  - accepting `labels` in `check` is not enough: `Capability._record` puts
    every key outside `_CAP_STRUCTURAL` into `fields` (`fs.py:2870`,
    `:2957`), so `labels` must be kept out of `fields`, out of the
    capabilities JSON's `fields`, and out of the web capabilities editor's
    draft;
  - D3 already runs for capabilities, so a capability file that holds
    `labels:` today combines key by key from this change on. That is
    harmless, because nothing reads it.
  - one visible effect of that: capabilities `check` runs `_field_findings`
    on the combined fields (`fs.py:3520-3522`), so a capability file
    holding `labels: []`, `{}` or `[a]` stops reporting `unknown field
    'labels'`. The follow-up accepts `labels` deliberately and checks it
    with D7's rules.
- TCW-50 (plan stage) adds `--limit` to `taxonomy list` and `search`.
  Whichever of the two is implemented second owns the combined behavior:
  the label filter applies before the limit, with a test.
- Not in this item: a way to return one key of an override to "inherit"
  without removing the whole override. Clearing always writes `null`.
