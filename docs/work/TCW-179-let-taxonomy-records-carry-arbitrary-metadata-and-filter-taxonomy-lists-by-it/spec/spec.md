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
- `null` is the clear value. In a term that overrides another, it removes
  the value the term inherits for that key. Anywhere else it means the same
  as leaving the key out.
- An absent, empty (`{}`) or `null` `labels:` means the term has no labels
  of its own.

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

### D4. Setting labels

1. `tcw taxonomy add … --label K=V` (repeatable) writes the new term's
   labels. At a path the project inherits, `add` writes an override, and
   the labels are among what that override holds
   (`_add_override`, `fs.py:2480-2510`). The "nothing given differs"
   refusal there counts labels as something given.
2. `tcw taxonomy set <term> --label K=V [--label …]` is a new command. It
   sets each key. `--label K=` (empty value) clears it:
   - On the project's **own** term the key is removed from its file, or
     written as `null` when the term inherits a value for that key.
   - On a term the project **inherits** (named by its path, which resolves
     to the project's view), it writes the project's override at that path,
     creating it if needed. The override holds only the labels given, as
     `capabilities set` does for capabilities (`cli.py:316-319`).
   - Another project's term named by its full identifier is refused with
     exit 3, by the same check `capabilities set` uses
     (`find_tree_writable`, `tcw/capabilities/cli.py:147`).
3. Usage errors, all exit 2, all before anything is written:
   - `--label` without `=` in `set` or `add`;
   - a key outside `KEY_PATTERN`;
   - a value with a line break;
   - the same key given twice in one command;
   - `set` with no `--label`.
4. `set` prints nothing on stdout and names each file it wrote on stderr,
   as `capabilities set` does. A `set` that would change nothing writes
   nothing and says so on stderr, with exit 0.
5. The store interface gains labels: `Term.labels`, a `labels` argument to
   `TaxonomyStore.add`, and a store operation that sets and clears labels,
   override included. This change and the plan decide only that operation's
   name and signature. The CLI calls it. It does not write files itself.

### D5. Reading labels

1. `term_record` (`tcw/tree_scope.py:58-67`) gains `"labels"`, after
   `"kind"`: an object of the combined labels with keys sorted, `{}` when
   there are none. `term_detail` inherits it. So `list --json`,
   `search --json`, `show --json` and the web server's records all carry it.
2. `tcw taxonomy show` (text) prints, after the `kind:` line, a `labels:`
   line followed by one indented `  <key>: <value>` line per label, in key
   order. Nothing is printed when there are none.
3. **The JSON schema number stays 2.** This is an added key in an existing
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
5. The filter reads each row's shown object: the term itself under `own`,
   `up` and `--project`; under `down` and `all`, the object each row shows
   (`TreeRow.obj`, `tcw/tree_scope.py:30-38`), with that object's combined
   labels. It drops rows and nothing else. `projects`, the warnings and the
   exit code are what the same command without `--label` gives.
6. It is shallow (see Non-goals). A kept row's `parent`, and in `show`, its
   `relatesTo` and `vocabulary`, are printed unchanged.
7. A malformed expression (empty, an empty key, a key outside
   `KEY_PATTERN`, `=V`, `!=` with no value) is exit 2 before anything is
   read.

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

Criterion 14 pins the first of these. The other two follow from where the
file sits.

### D9. The web viewer

1. **Showing labels.** The term page shows a "Labels" field after
   "Vocabulary", one `key: value` per line in key order, when the term has
   any. The labels shown are the combined ones from the record
   (`labels`, D5.1), so an inherited term shows its labels too. A term with
   none shows no field. `TaxonomyItem` gains
   `labels?: Record<string, string>`.
2. **Editing labels.** The term form gains a "Labels" editor, both when
   creating and when editing: one row per label with a key box, a value
   box and a remove button, and an "Add label" button. Key and value are
   checked in the form by D2's rules, and saving is blocked while a row
   breaks them, saying which row and why.
   - On **create**, the form sends `labels` as a mapping, and `create_term`
     passes it to `store.add` (D4.1).
   - On **edit**, the form sends only what changed, under
     `fields.labels`: each key set to a new value, and each key removed set
     to `null`. The server passes it to the store's label operation (D4.5)
     with D4.2's own-term rules. So an override removing a label it
     inherits writes `null`, exactly as `tcw taxonomy set K=` does.
   - The edit is protected by the existing revision check
     (`core_revision`, `fs.py:2792-2797`), which covers the state file
     that holds the labels. A stale revision is refused as any other stale
     edit is.
   - A bad key or value that reaches the server is a 400 naming the field,
     as other refused values are (`usage`, `records.py`).
   - Inherited terms keep the "owned by" state they have today (Non-goals).
3. **Filtering the tree.** The taxonomy filter bar gains a "Labels" facet
   beside Kind (`app.tsx:1222-1237`). It uses the same `FacetPopover`, and
   its options are every `key = value` pair present on the loaded terms,
   sorted. A term stays in the tree when it matches D6.4's rule over the
   choices: any choice for the same key, all keys. The facet joins the
   `filtering` test (`app.tsx:685-691`), so the tree is pruned as it is for
   Kind. With no labels on any loaded term, the facet is not shown.
4. **One rule.** The client's matcher implements D6.1 and D6.4 only. Its
   unit tests run the same table of cases as the Python matcher's tests
   (criterion 21), so the two cannot drift apart without a test failing.

## Abstraction litmus test

- **The labels field on a term, and its read** (`Term.labels`,
  `list_all`, `get_view`, the JSON records): model and store interface.
  Any store can keep a map of text to text beside a record. Taxonomy is
  repository files in both backends, so the work backend is not involved.
- **Setting and clearing labels, override included** (D4.5): a new store
  operation, model and interface. A non-filesystem store would update one
  record's map, or write an override record. Nothing in it needs a folder.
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
- **UC-2, a library other projects read.** A reader can relabel a library
  term only through its own override (D4.2), which the reader owns. Naming
  the library's term by its full identifier is refused with exit 3, so
  nothing is written into the library. A library that adds or changes
  labels changes what its readers' filters keep. This is the same kind of
  change as renaming a term, and only the readers see it.
- **UC-3 and UC-4, a monorepo and many repositories.** The motivating case:
  `list --scope down --json` from the top project shows each record's
  combined labels (D5.1, D6.5). Several levels of inheritance combine key by
  key (D3). Where the store sits does not matter, because labels are read
  wherever the record is read.
- **UC-6, a related project not on this machine.** Unchanged. That project
  is reported unavailable as today, and the filter applies only to the rows
  that were read (D6.5).
- **UC-7, a public library read by private projects.** Labels are written
  only into the project running the command (D4.2), so a reader's labels
  never reach the library.
- **S-3, the backends.** Not touched. Taxonomy is files in both modes.
- **S-9, upgrades.** New code reads every older term file, which simply has
  no labels. An older `tcw` reading a file that holds `labels:` ignores the
  key without a word. That is allowed: old code reading new files is not a
  constraint. It is also what that version does today with any unknown key
  (probe above).
- **S-7, several people at once.** A web edit of labels goes through the
  revision check every term edit has (D9.2). A CLI `set` behaves as the
  other CLI writes do: it writes the file as it reads it, and does not check
  a revision.
- **UC-5, S-1, S-2, S-4, S-5, S-6, S-8, S-10 and S-11.** Not touched. No Jira
  search, no person or harness assumption, no git state, no new file or
  folder.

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
7. What if it stops halfway? `set` writes one state file through the
   store's existing atomic write, and names it.
8. What does the single project pay? One empty key per JSON record.
9. What does an older or newer TCW see? See S-9.
10. Does it test the setup it claims? The criteria for scope and override
    use a fixture with a parent and a child (criteria 6, 7 and 9).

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
3. `tcw taxonomy set invoice --label tier=` removes `tier` from the file,
   with no `null` written, because `invoice` inherits nothing.
4. `tcw taxonomy set invoice` (no `--label`); `--label tier` in `set`;
   `--label Bad_Key=x`; a value with a line break; and `--label a=1 --label
   a=2` each exit 2 and leave the file byte-for-byte unchanged.
5. `tcw taxonomy set <parent's full identifier of a term> --label a=b`, run
   in the child, exits 3 and writes nothing in either project.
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
8. `--label ""`, `--label =x`, `--label a!=` and `--label Bad_Key` on `list`
   each exit 2 before any store is read.
9. Run from the parent, with the child's own terms labelled,
   `tcw taxonomy list --scope down --json --label audience=public` holds:
   - exactly the rows whose shown object's combined labels match;
   - each row's `labels`;
   - the same `projects` value as without `--label`.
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

    `labels: {a: null}` in an override is not an error.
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
    the save, the file holds the new labels, and `tier` is absent from the
    file, because the term inherits nothing.
20. In the form, a key `Bad_Key`, an empty value, a value with a line break,
    or two rows with the same key each block saving and name the row. A
    PATCH sent straight to the server with any of these is a 400, and the
    file is unchanged. A PATCH carrying `labels` with a stale `revision` is
    refused as other stale edits are, and the file is unchanged.
21. The taxonomy tree's "Labels" facet lists every `key = value` pair on
    the loaded terms. Choosing `audience = public` keeps only the matching
    terms (and the folders above them). Choosing `audience = public` and
    `audience = internal` keeps both. Adding `tier = core` keeps only terms
    that also match it. The client matcher's unit test runs the same case
    table as the Python matcher's test.
22. With no labels on any loaded term, the "Labels" facet is not shown.

### Coverage

The numbered Design rules, crossed with the criteria. A cell names the
criterion that checks the rule, or says `n/a` with the line that makes it
n/a.

| Rule | Checked by | Notes |
| --- | --- | --- |
| D2 keys and values | 1, 4, 13 | |
| D2 `null` clears | 6, 13 | |
| D3 key-by-key combining | 6, 15 | |
| D4.1 `add --label` | 1 | the override branch of `add`: 6 covers combining; `_add_override` (`fs.py:2480`) is exercised by a test the plan names |
| D4.2 own / inherited / another's | 2, 3, 6, 5 | |
| D4.3 usage errors | 4 | |
| D4.4 output, and the no-op case | 2 | the no-op case: the plan names a test |
| D4.5 store operation | 2, 6 | through the CLI |
| D5.1 JSON key | 1, 9, 11 | |
| D5.2 text `show` | 12 | |
| D5.3 schema stays 2 | 11 | |
| D6.1–D6.4 expressions | 7 | |
| D6.5 scope rows | 9 | |
| D6.6 shallow | 10 | |
| D6.7 malformed | 8 | |
| D7 validation | 13 | |
| D8 edits keep labels | 14 | rename and move: n/a, folder moves keep the file (`FsTreeStore.move`, `tcw/store/fs.py:2044`) |
| D9.1 showing labels | 17, 18 | |
| D9.2 editing labels | 19, 20 | inherited terms: n/a, unchanged (`update_term` refuses them, `fs.py:2776-2778`) |
| D9.3 tree facet | 21, 22 | |
| D9.4 one rule | 21 | |
| Goal 6 axis-neutral | 15, 16 | |

## Risks

- **The combining rule becomes a special case.** `combine` treats every
  other key as replace-whole (`base.py:515-523`). Making `labels` merge key
  by key is one named exception. If it were written as "every mapping
  merges", it would silently change how any future mapping field inherits.
  The plan must name `labels` alone.
- **Consumers of the list JSON.** A tool that compares the whole record, or
  refuses unknown keys, sees a new key. The schema stays 2 by decision
  (D5.3). The release note must say so.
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
  carrying the counts in the request and the open rule in Risks.
