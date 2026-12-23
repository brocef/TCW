# Taxonomy and Capabilities

Taxonomy holds the nouns: the things the project deals with. Capabilities hold
the user stories: what someone can do with those things. A capability points at
taxonomy terms; taxonomy never points back. Both are folders of files in the
repository, and both change in the same commit as the code they describe.

Terms, capabilities and work items are all **objects**. Each has a **full
identifier**: the ID of the project that owns it, its namespace (`taxonomy`,
`capabilities` or `work`), and its path in that project's store, such as
`shop.taxonomy/invoice` or `shop.capabilities/billing/invoices`. Commands print
full identifiers, and accept either one or a path in the active project (the
project the command runs in).
[Linking and validation](linking-and-validation.md) explains full identifiers
and the forms commands accept.

All the terms, or all the capabilities, that one project owns are a **ledger**:
its taxonomy ledger and its capabilities ledger. The folder a ledger is kept in
is its store.

Each group has a `--help` on every command, and `tcw validate` checks both
ledgers, with everything else in the project.

See also [The Work component](work.md),
[Linking and validation](linking-and-validation.md),
[Related projects](multi-repo.md) and [The command line](cli.md).

## Contents

- [Bootstrapping a taxonomy or a capabilities ledger](#bootstrapping-a-taxonomy-or-a-capabilities-ledger)
- [Taxonomy](#taxonomy)
    - [Vocabulary and Features](#vocabulary-and-features)
    - [Adding a term](#adding-a-term)
    - [Linking a feature to its vocabulary](#linking-a-feature-to-its-vocabulary)
    - [Labels](#labels)
        - [Setting labels](#setting-labels)
        - [Filtering by label](#filtering-by-label)
- [Capabilities](#capabilities)
    - [Capability Metadata](#capability-metadata)
    - [Adding and changing a capability](#adding-and-changing-a-capability)
    - [Removing a capability](#removing-a-capability)
    - [References](#references)
- [Renaming and moving](#renaming-and-moving)
- [Metadata Layout](#metadata-layout)
    - [State File and Front Matter](#state-file-and-front-matter)
    - [Converting to the other layout](#converting-to-the-other-layout)
- [Inheritance and Overrides](#inheritance-and-overrides)
    - [Inheritance](#inheritance)
    - [Overrides](#overrides)
        - [Writing an override](#writing-an-override)
        - [Combined Fields](#combined-fields)
        - [Undoing an override](#undoing-an-override)
        - [Incomplete Overrides](#incomplete-overrides)
    - [Paths Shared by Unrelated Parents](#paths-shared-by-unrelated-parents)
    - [Status Across Projects](#status-across-projects)
        - [Delegated Status](#delegated-status)
        - [Status by Project](#status-by-project)
- [Keeping the ledgers in step with the code](#keeping-the-ledgers-in-step-with-the-code)
    - [Declared Changes](#declared-changes)
    - [Declaring a change in another project's ledger](#declaring-a-change-in-another-projects-ledger)
    - [Checking the ledgers without a work item](#checking-the-ledgers-without-a-work-item)
    - [Capability Drift](#capability-drift)

## Bootstrapping a taxonomy or a capabilities ledger

A project can start with one part of TCW, such as work, and add the others
later: `tcw project new taxonomy` and `tcw project new capabilities` each create
that part's folder.

To **bootstrap** a ledger, which is to write its first version for a project
newly adopting TCW, ask for the `setup` skill: the assistant studies your code,
proposes a first draft, refines it with you, and writes it.

## Taxonomy

### Vocabulary and Features

A **term** is one taxonomy entry: a noun and its definition. Terms form a tree
of folders, and a term's path is its identity: `admin/permission` is a different
term from `billing/permission`. There are two kinds:

- **Vocabulary** is the fundamental language of the project;
- a **Feature** is something users or other applications meet, which operates on
  or involves vocabulary.

Here terms are added and read in `bookshelf`, the project of
[the unary example](../../examples/unary/README.md). The `add` commands write
files, so run them in a copy of the example
([how the samples were run](../../examples/README.md#samples-in-the-guides));
`<clone>` stands for the folder TCW was cloned into:

<!-- tcw-example: unary/bookshelf -->

```console
$ printf 'A book a member gives to the shelf.\n' | tcw taxonomy add Donation
wrote docs/taxonomy/donation/tcw-taxonomy.yaml
wrote docs/taxonomy/donation/description.md
bookshelf.taxonomy/donation
$ printf 'Someone who runs the shelf.\n' | tcw taxonomy add Volunteer
wrote docs/taxonomy/volunteer/tcw-taxonomy.yaml
wrote docs/taxonomy/volunteer/description.md
bookshelf.taxonomy/volunteer
$ tcw taxonomy add Rota --parent volunteer
wrote docs/taxonomy/volunteer/rota/tcw-taxonomy.yaml
wrote docs/taxonomy/volunteer/rota/description.md
bookshelf.taxonomy/volunteer/rota
$ tcw taxonomy add Note --parent loan --slug memo
wrote docs/taxonomy/loan/memo/tcw-taxonomy.yaml
wrote docs/taxonomy/loan/memo/description.md
bookshelf.taxonomy/loan/memo
$ tcw taxonomy add Receipt --parent loan --flat
wrote docs/taxonomy/receipt/tcw-taxonomy.yaml
wrote docs/taxonomy/receipt/description.md
bookshelf.taxonomy/receipt
$ tcw taxonomy add "Book Donations" --kind feature --vocab donation
wrote docs/taxonomy/book-donations/tcw-taxonomy.yaml
wrote docs/taxonomy/book-donations/description.md
bookshelf.taxonomy/book-donations
$ tcw taxonomy list
bookshelf.taxonomy/book
bookshelf.taxonomy/book-donations
bookshelf.taxonomy/catalogue
bookshelf.taxonomy/donation
bookshelf.taxonomy/lending
bookshelf.taxonomy/loan
bookshelf.taxonomy/loan/due-date
bookshelf.taxonomy/loan/memo
bookshelf.taxonomy/member
bookshelf.taxonomy/receipt
bookshelf.taxonomy/shelf
bookshelf.taxonomy/volunteer
bookshelf.taxonomy/volunteer/rota
$ tcw taxonomy list --scope up
bookshelf.taxonomy/book
bookshelf.taxonomy/book-donations
bookshelf.taxonomy/catalogue
bookshelf.taxonomy/donation
bookshelf.taxonomy/lending
bookshelf.taxonomy/loan
bookshelf.taxonomy/loan/due-date
bookshelf.taxonomy/loan/memo
bookshelf.taxonomy/member
bookshelf.taxonomy/receipt
bookshelf.taxonomy/shelf
bookshelf.taxonomy/volunteer
bookshelf.taxonomy/volunteer/rota
$ tcw taxonomy show loan/due-date
full-id: bookshelf.taxonomy/loan/due-date
owner: bookshelf
parent: bookshelf.taxonomy/loan
name: Due date
kind: Vocabulary
labels:
  area: lending

description:
  The day a loan ends and the book must be back on its shelf.
$ tcw taxonomy search shelf
bookshelf.taxonomy/book
bookshelf.taxonomy/donation
bookshelf.taxonomy/loan/due-date
bookshelf.taxonomy/shelf
bookshelf.taxonomy/volunteer
$ tcw taxonomy path
<clone>/examples/unary/bookshelf/docs/taxonomy
```

### Adding a term

A term is a folder holding `tcw-taxonomy.yaml` (its name, kind and links) and
`description.md`, or, in a project that keeps metadata as front matter,
`description.md` alone, with those fields at its top (see
[Metadata Layout](#metadata-layout)). Its description is read from **standard
input**, and may be left empty. Without `--slug`, the last part of the path is
made from the name. A `--slug` you give must already be in that form: lowercase
letters and digits, in words joined by single hyphens, such as `memo` or
`credit-note`. Anything else, a space, a capital letter or a `/` included, is a
usage error (exit code 2) and nothing is created.

`--parent` names the term the new one belongs under, by its full identifier or
its path here, and writes it to the new term's `parent:` field.
[Child Object Folders](cli.md#child-object-folders---parent-and---flat) says
where the new folder is made, and what `--flat` changes.

### Linking a feature to its vocabulary

A feature can carry repeatable `--vocab <ref>` links to the vocabulary
it involves. A ref is a full identifier, a path here (an inherited term's
included), or the last part of a path when only one term ends with it; it is
stored as a full identifier. `tcw taxonomy add` refuses a ref that does not
resolve, is ambiguous, or names a feature where vocabulary is
expected, and writes nothing when it refuses; so register vocabulary before
the features that name it. `tcw validate` checks the same refs across the
whole ledger. `tcw taxonomy rm` refuses to remove a term that another term
still names.

### Labels

A **label** is a key and value pair on a term, which TCW stores, shows and
filters on, but gives no meaning. The project decides what it means. A common
use is telling product terms, written for readers outside the team, from
internal technical ones.

#### Setting labels

In a copy of `bookshelf` ([the unary example](../../examples/unary/README.md)),
whose terms already carry an `area` label, adding, changing, clearing and
filtering on labels:

<!-- tcw-example: unary/bookshelf -->

```console
$ printf 'What a member owes for a late book.\n' | tcw taxonomy add Fine --label area=lending
wrote docs/taxonomy/fine/tcw-taxonomy.yaml
wrote docs/taxonomy/fine/description.md
bookshelf.taxonomy/fine
$ tcw taxonomy set shelf --label area=catalogue --label tier=core
wrote docs/taxonomy/shelf/tcw-taxonomy.yaml
$ tcw taxonomy set shelf --label tier=
wrote docs/taxonomy/shelf/tcw-taxonomy.yaml
$ tcw taxonomy list --label area=lending
bookshelf.taxonomy/fine
bookshelf.taxonomy/loan
bookshelf.taxonomy/loan/due-date
bookshelf.taxonomy/member
```

Labels are kept with the term's other fields (in its `tcw-taxonomy.yaml`, or
its front matter), under `labels:`:

```yaml
labels:
    audience: public
    tier: core
    since: "2024"
```

A key is lowercase letters and digits in words joined by single hyphens. A
value is text on one line, and is never empty. YAML reads an unquoted `yes`,
`on`, number or date as something other than text, so quote such a value, as
`since` is above. `tcw validate` reports every label that breaks these rules,
naming the file, and says to quote a value that is not text.

`tcw taxonomy add --label K=V` (repeat it for more) labels a new term.
`tcw taxonomy set <path> --label K=V` changes the labels of an existing one,
and `--label K=` clears `K`; each changes only the keys you give, and leaves
the rest as they are. `set` prints nothing, and names the file it wrote on
standard error, or says `no label changed` when the file already says what you
asked. A cleared label is written as `null`, which matters for inherited
terms, below.

**Inherited labels combine key by key.** Every other field of an
[override](#overrides) replaces the inherited value whole; labels do not. A
parent's labels hold unless your project's own term at the same path sets that
key to another value, or to `null` to remove it. `tcw taxonomy set` on a term
your project only inherits writes your project's override, holding only what you
set, and never changes the parent's file. Removing that override with
`tcw taxonomy rm` brings back the parent's labels.

#### Filtering by label

`tcw taxonomy list` and `tcw taxonomy search` take `--label`:

- `--label K=V` keeps the terms whose label `K` is `V`;
- `--label K!=V` keeps the terms whose label `K` is anything but `V`,
  missing included;
- `--label K` keeps the terms that have any value for `K`.

Giving the same key twice with `=` keeps a term with either value
(`--label audience=public --label audience=partner`); different keys must all
match. A malformed filter is a usage error (exit code 2). The filter keeps or
drops terms and nothing else: a term it keeps may still have a `parent`,
`relatesTo` or `vocabulary` naming a term it dropped.

Every JSON row carries `labels`, the term's labels as your project sees
them, `{}` when it has none, and `show` prints a `labels:` block. Under
`--scope down` or `all`, a row that holds the terms of more than one
project, such as a parent's term and a child's override of it, also carries
`labels-by-project`, each project's labels as that project sees them. The
filter keeps the row when the term shown or any one of those projects'
terms matches, so a child's own labels are never hidden by its parent's.
`tcw taxonomy list --scope down --json`, run in the top project of a family, is
therefore the whole family's taxonomy in one document.

## Capabilities

### Capability Metadata

A **capability** is a small user story: one thing somebody can do with the
project. It is a folder under `docs/capabilities/`, holding
`tcw-capability.yaml` (its metadata) and `description.md` (its body),
and a `resources/` folder when it has attached documents. In a project that
keeps metadata as front matter, it is at the top of
`description.md` instead, and there is no `tcw-capability.yaml` (see
[Metadata Layout](#metadata-layout)). A capability's path
is its identity: the folder's name is its ID, and no other identifier is stored
in its files.

An object's **metadata** is its name and every other field except the
description. Besides its name, a capability's metadata fields come from a fixed
list:

- **`Status`**, one of `Supported`, `Partial`, `Missing`, `Blocked`, `Omitted`
  and `Delegated` (see [Delegated Status](#delegated-status)). **`Missing` means
  a gap the team has acknowledged**: something users cannot do yet, written down
  so that it is visible. It is never a plan;
- **`Subject`**, a loose, **multi-valued** pointer to the taxonomy terms it is
  about;
- **`Feature`**, a strong pointer to one taxonomy feature;
- `Priority` (`P0` to `P3`), `Lifecycle` (`Experimental`, `Stable`,
  `Deprecated`), `Superseded by`, `Blocked by`, `Roles`, `When` and `Gaps`.

Beside them it may hold `parent:` (the capability this one belongs under),
and `prependedDocs` and `appendedDocs` (attached documents, described under
[Combined Fields](#combined-fields)).

A capability never points at a work item. Work items point at capabilities,
through each item's `capabilities.yaml` (see
[Declared Changes](#declared-changes)).

In a copy of `bookshelf` ([the unary example](../../examples/unary/README.md)),
adding, reading, changing and removing capabilities:

<!-- tcw-example: unary/bookshelf -->

```console
$ printf 'A member asks the desk for a book by its title.\n' | tcw capabilities add lending/request-a-book "Request a book" --status Supported
wrote docs/capabilities/lending/request-a-book/tcw-capability.yaml
wrote docs/capabilities/lending/request-a-book/description.md
bookshelf.capabilities/lending/request-a-book
$ tcw capabilities add bulk "Request several books at once" --status Missing --parent lending/request-a-book
wrote docs/capabilities/lending/request-a-book/bulk/tcw-capability.yaml
wrote docs/capabilities/lending/request-a-book/bulk/description.md
bookshelf.capabilities/lending/request-a-book/bulk
$ tcw capabilities list
bookshelf.capabilities/catalogue/find-a-book
bookshelf.capabilities/catalogue/print-labels
bookshelf.capabilities/catalogue/search-the-catalogue
bookshelf.capabilities/conditions/book-on-shelf
bookshelf.capabilities/lending/borrow-a-book
bookshelf.capabilities/lending/borrow-a-book/renew
bookshelf.capabilities/lending/fines
bookshelf.capabilities/lending/request-a-book
bookshelf.capabilities/lending/request-a-book/bulk
bookshelf.capabilities/lending/reserve-a-book
bookshelf.capabilities/roles/member
$ tcw capabilities list --status Missing
bookshelf.capabilities/lending/request-a-book/bulk
bookshelf.capabilities/lending/reserve-a-book
$ tcw capabilities list --scope up
bookshelf.capabilities/catalogue/find-a-book
bookshelf.capabilities/catalogue/print-labels
bookshelf.capabilities/catalogue/search-the-catalogue
bookshelf.capabilities/conditions/book-on-shelf
bookshelf.capabilities/lending/borrow-a-book
bookshelf.capabilities/lending/borrow-a-book/renew
bookshelf.capabilities/lending/fines
bookshelf.capabilities/lending/request-a-book
bookshelf.capabilities/lending/request-a-book/bulk
bookshelf.capabilities/lending/reserve-a-book
bookshelf.capabilities/roles/member
$ tcw capabilities show lending/fines
full-id: bookshelf.capabilities/lending/fines
owner: bookshelf
name: Pay a late fine
Status: Blocked
Blocked by: bookshelf.capabilities/lending/reserve-a-book

body:
  A member pays the fine for a book returned late.
$ tcw capabilities search renew
bookshelf.capabilities/lending/borrow-a-book/renew
bookshelf.capabilities/roles/member
$ tcw capabilities drift
$ tcw capabilities set lending/request-a-book --status Partial --field "Gaps=Not at the weekend desk"
wrote docs/capabilities/lending/request-a-book/tcw-capability.yaml
$ tcw capabilities set lending/request-a-book --field "Subject=book,member"
wrote docs/capabilities/lending/request-a-book/tcw-capability.yaml
$ tcw capabilities set lending/request-a-book --status Supported --field "Gaps="
wrote docs/capabilities/lending/request-a-book/tcw-capability.yaml
$ tcw capabilities rm lending/request-a-book/bulk
removed docs/capabilities/lending/request-a-book/bulk/description.md
removed docs/capabilities/lending/request-a-book/bulk/tcw-capability.yaml
```

### Adding and changing a capability

A new capability's body is read from standard input. Give its status with
`--status`; without it the status is `Missing`. A status that needs a field is
given it in the same command with `--field`, as on `set`: `Partial` needs `Gaps`
and `Blocked` needs `Blocked by`, as in
`tcw capabilities add billing/refund --status Partial --field
"Gaps=No partial refunds"`. Without the field, `add` is refused with exit code 2
and writes nothing, since `tcw validate` would reject the capability.

`set` changes a capability's status or fields in place; an empty value clears a
field. Capabilities change during the `implement` stage, in the same change as
the code they describe.

`--parent`, on `add` and on `set`, names the capability this one belongs
under, by its full identifier or its path here; `set --parent ""` clears it.
On `add` it also decides where the new folder is made, as
[Child Object Folders](cli.md#child-object-folders---parent-and---flat)
describes. `set --parent` writes the field only and never moves a folder. A
capability made inside another's folder without `--parent` is created with a
warning that `parent:` is not set.

### Removing a capability

`rm` deletes one local capability, and each folder above it that the removal
leaves empty, and nothing else. It refuses, deleting nothing, an inherited
capability (it names the project the capability belongs to), one with
capabilities nested under it (so `rm billing/invoices` is refused while
`billing/invoices/bulk` exists), and one another capability
still points at through `Superseded by`, `Blocked by`, `Roles`, `When` or
`parent`.

### References

A **reference** is a pointer from one object to another. Six metadata fields
hold them: `Subject`, `Feature`, `Superseded by`, `Blocked by`, `Roles` and
`When`. `tcw validate` checks the metadata, resolves each `Subject` against the
taxonomy, and checks that each `Feature` names a taxonomy feature. The
tool never works out a reference from a capability's prose; it only follows
pointers.

`set` resolves references too, and refuses a write carrying one that does
not resolve (exit code 2). Every reference in a write
that does not resolve is named at once, and a refused write changes nothing.
So **register a taxonomy Feature before the capability that names it**, and a
`roles/…` capability before the one that lists it.

## Renaming and moving

`rename` changes the last part of a local object's path, and `move` puts its
folder inside another folder (`--into`) or at the top of the store (`--top`).
Both work on terms and on capabilities, carry the objects nested in it along, and
rewrite every reference to them in this project's objects and documents. In a copy
of `bookshelf` ([the unary example](../../examples/unary/README.md)):

<!-- tcw-example: unary/bookshelf -->

```console
$ tcw taxonomy rename loan/due-date return-date
moved docs/taxonomy/loan/due-date to docs/taxonomy/loan/return-date
bookshelf.taxonomy/loan/due-date -> bookshelf.taxonomy/loan/return-date
references in other projects are not rewritten; tcw validate there reports them: pass on the identifiers above
$ tcw capabilities move lending/fines --into catalogue
moved docs/capabilities/lending/fines to docs/capabilities/catalogue/fines
bookshelf.capabilities/lending/fines -> bookshelf.capabilities/catalogue/fines
references in other projects are not rewritten; tcw validate there reports them: pass on the identifiers above
```

Each prints one `<old full id> -> <new full id>` line per identifier it changed.
References in other projects are not rewritten; `tcw validate` in those projects
reports them, so pass the printed identifiers on. Places in your own documents
that still use an old identifier are listed and left for you to edit. A name
with no `/` in it, such as `book`, is listed only where it is written as a name:
in full, alone in a code span, or in a command such as `tcw taxonomy show book`.

A move changes no `parent`: an object moved into another's folder without that
parent gets a warning, from the move and from `tcw validate`, saying
`parent: decides`. The warning names the command that sets it:
`tcw taxonomy set <path> --parent <parent>`, or the same with `capabilities`. The
parent may be in another project, and an empty value, `--parent ''`, clears it.

An [override](#overrides) is never renamed or moved, since its path is the
inherited object's: `rename` and `move` refuse it with exit code 3.

## Metadata Layout

A project's **metadata layout** is how it keeps the metadata of its terms and
capabilities. The top-level `record-layout` key of its `.tcw/tcw-config.yaml`
chooses one of two for the whole project. The reference has
[the key's exact rules](../../skills/configure/references/stores.md#record-layout),
including who may set it. Each project of a family is read by its own setting,
so a family can mix the two. Work items always keep `tcw-work-item.yaml`.

### State File and Front Matter

- With `state-file`, TCW's only layout before 4.3, the metadata has a file of its
  own, the **state file**: `tcw-taxonomy.yaml` or `tcw-capability.yaml`. The
  `description.md` next to it holds the description alone.
- With `front-matter`, each term or capability is one file. Its metadata is
  **front matter**, a block of YAML that opens `description.md`, between two
  lines that are exactly `---`. The description, when there is one, follows
  after one blank line.

A term in the `front-matter` layout:

```markdown
---
tcw-version: 4.3.0
name: Invoice
kind: Vocabulary
labels:
    audience: public
---

A bill sent to a customer.
```

The front matter holds exactly what the state file would, `tcw-version`
first. Every command behaves the same under either layout and prints the same
output; only the files differ. A change to the metadata alone leaves the
description as written, and a change to the description leaves the metadata.

**A line that is exactly `---` inside a field's value ends the front matter
early.** That can only happen in a value written across several lines (a YAML
block scalar, written after `|` or `>`). TCW never writes one; when writing
such a value by hand, quote it, or keep `---` on a line with more text.

### Converting to the other layout

Change the layout with `tcw project convert-records`, not by editing the
setting:

```sh
tcw project convert-records --to front-matter --dry-run   # list what it would do
tcw project convert-records --to front-matter
tcw project convert-records --to state-file               # and back
tcw project convert-records                               # finish a run that stopped
```

It converts every term and capability of the active project's own stores, and
never touches a parent, a child or a work item. The metadata moves as written,
comments, quoting and key order included, so converting there and back gives
the same files (an object with no `description.md` gains an empty one).

It reads everything before writing anything, and refuses, changing nothing and
naming each file, when:

- an object, or a folder that may hold one, cannot be read;
- a state file holds a line that is only `---` or `...`;
- a folder that is not an object (or the store's own folder) holds a
  `description.md` that would turn it into one;
- a folder holds both a state file and front matter that disagree;
- an object's file is a symbolic link, or is spelled in other letter case, such
  as `Description.md`.

Each object is converted on its own and the setting is written last. A run
stops, leaving the file as it is, when one was edited after the run read it; if a
run stops part way, run the command again, with or without `--to`, to finish it.
Without `--to` it converts to the layout the setting already names, which
also finishes a setting someone changed by hand. Each file it writes or
removes, then a count, goes to standard error; `--dry-run` prints the same
lines prefixed `would` and changes nothing.

Converting to `front-matter` also sets the `tcw-version` of
`.tcw/tcw-config.yaml` to the running TCW's version when it is older than
4.3, so that an older TCW refuses the project and names the version to
upgrade to, rather than finding no terms or capabilities in it.

A term or capability in the other layout, or a folder holding both a state file
and front matter (a conversion that stopped part way), is reported by every
command that reads it, naming the file and `tcw project convert-records`.
[Linking and validation](linking-and-validation.md#object-folders)
lists what `tcw validate` reports about objects in either layout.

## Inheritance and Overrides

### Inheritance

**Inheritance** is what a project takes from its parents. A project inherits the
taxonomy and the capabilities of every parent whose `inherit` includes them,
configured under `parents:` in `.tcw/tcw-config.yaml`, and through every level: a
parent's own parents pass down too, as far as each link's `inherit` allows. Tags
and Jira settings can be inherited as well; see
[Inherited Configuration](configuration.md#inherited-configuration).
[Parent Links](multi-repo.md#parent-links) explains parent links and `inherit`.
So a web frontend and a mobile app that drive the same server declare their
shared vocabulary and user stories once, in a parent both name.

An inherited object keeps the full identifier of the project it belongs to.
Plain `list` and `show` cover the active project's own objects;
`--scope up` adds what it inherits, and
[the command line guide](cli.md#scope) explains `--scope` and `--project`. A
project cannot delete an inherited object, only **override** it.

When a parent is not on this machine, a command that needs what it passes down
stops; [Missing Projects](multi-repo.md#missing-projects) says which commands
still work and how to get the parent.

### Overrides

An **override** is the project's own object at the same path as an inherited
one, holding only what it changes. Nothing in it points at the original: being
at the same path is what makes it an override. Commands name the object an
override replaces, in `show` and in `--json`, as
[Object Keys](cli.md#object-keys) describes; a plain `list` does not mark it.

#### Writing an override

Write an override exactly as you would change a local object:

- `tcw capabilities set auth/login --status Omitted` at an inherited path
  writes this project's own capability there (its `tcw-capability.yaml`, or its
  `description.md` with front matter), holding only the fields given;
- `tcw taxonomy add` at an inherited path writes an override holding what
  differs from the inherited term, and says on standard error what it
  overrides, such as `app.taxonomy/user overrides top.taxonomy/user`. It
  refuses, with exit code 3, when nothing given differs, and with exit code 2
  when `--parent` names the inherited term itself, or any copy of it further
  up (`parent names the term itself`), writing nothing either way.

Adding a capability (`tcw capabilities add <path> --status <status>`) at an
inherited path is refused with exit code 3 and points at `set`, since it would
write a full copy.

`show` names the object an override replaces on its `overrides:` line. This is
an override in project `recipes-mobile`, of
[the simple-inheritance example](../../examples/simple-inheritance/README.md),
of a capability it inherits from its parent `recipes`, written by
`tcw capabilities set`:

<!-- tcw-example: simple-inheritance/recipes-mobile -->

```console
$ tcw capabilities show recipes/add-a-recipe
full-id: recipes-mobile.capabilities/recipes/add-a-recipe
owner: recipes-mobile
overrides: recipes.capabilities/recipes/add-a-recipe
name: Add a recipe
Status: Partial
Gaps: no photo editing yet

body:
  Before you start, have the list of ingredients to hand.

  A cook writes a new recipe: its name, ingredients and steps.

  …or take a photo of the dish with the camera.
```

#### Combined Fields

The override and the original are combined field by field:

- a field the override holds replaces the original's, and a list such as
  `Subject` or `appendedDocs` is replaced whole;
- a field it leaves out keeps the original's value;
- a YAML `null` clears the field;
- [labels](#labels) are the exception: they combine key by key.

The description is the override's description when it has text, and the inherited
one otherwise. A capability's body is composed as the documents `prependedDocs`
lists, then that description, then the documents `appendedDocs` lists, each
read from the `resources/` folder of the project that declared the list, for
example a mobile app appending "…or take a photo with the camera." An override
that does not list `prependedDocs` or `appendedDocs` keeps the original's.

#### Undoing an override

`reset` drops the override and inherits again, as
here in a copy of the same `recipes-mobile` from
[the simple-inheritance example](../../examples/simple-inheritance/README.md):

<!-- tcw-example: simple-inheritance/recipes-mobile -->

```console
$ tcw capabilities reset recipes/add-a-recipe
removed docs/capabilities/recipes/add-a-recipe/resources/camera.md
removed docs/capabilities/recipes/add-a-recipe/tcw-capability.yaml
$ tcw capabilities show recipes/add-a-recipe --scope up
full-id: recipes.capabilities/recipes/add-a-recipe
owner: recipes
name: Add a recipe
Status: Supported

body:
  Before you start, have the list of ingredients to hand.

  A cook writes a new recipe: its name, ingredients and steps.
```

`reset` removes only your project's own capability at that path, never the
inherited one, and also accepts the overridden capability's full identifier.
It refuses with exit code 3 in three cases:

- there is nothing to drop: the path inherits the original unchanged, or the
  capability overrides nothing (delete that with `tcw capabilities rm`);
- another of your project's own capabilities or terms names the override by its
  full identifier. Point it at the overridden capability's full identifier first;
- a capability sits in a folder under the override's, since removing the
  override folder would delete it too. The message names each one. Delete a local
  one with `tcw capabilities rm` and drop a nested override with
  `tcw capabilities reset` first, then reset again.

`tcw capabilities rm` and `tcw taxonomy rm` also remove an override, and each
says what the path shows afterwards, such as
`auth/login now shows top.capabilities/auth/login`.

#### Incomplete Overrides

An object that overrides nothing must be complete on its own: a name, for a
capability a `Status`, and a `description.md`, which may be empty. (In the
`front-matter` layout every object has a `description.md`, so only a missing
name or `Status` is reported.) When the original is moved or removed in its own
project, the override is left overriding nothing, and `tcw validate` reports it
as **incomplete** (exit code 1). Here, in a copy of
[the simple-inheritance example](../../examples/simple-inheritance/README.md),
the parent `recipes` removes a capability that `recipes-mobile` overrides:

<!-- tcw-example: simple-inheritance/recipes-mobile -->

```console
$ tcw -C ../recipes capabilities rm recipes/view-a-recipe
removed docs/capabilities/recipes/view-a-recipe/description.md
removed docs/capabilities/recipes/view-a-recipe/resources/allergies.md
removed docs/capabilities/recipes/view-a-recipe/tcw-capability.yaml
$ tcw validate
error: docs/capabilities/recipes/view-a-recipe/tcw-capability.yaml: recipes-mobile.capabilities/recipes/view-a-recipe is incomplete: it overrides nothing, and has no name, Status or description.md; if it overrode an object that moved or was removed, complete it or remove it
configuration: pass
projects: pass
stores: pass
files: pass
links: pass
taxonomy: pass
capabilities: fail (1 error)
work: pass
1 error, 0 warnings, 0 unresolved
```

`show` still prints such an object, and gives the same sentence as a warning.
Where the object declares no name, it says `name: (none declared)`. `--json`
lists what is missing under `missing`, and there `name` is one made from the
path.

### Paths Shared by Unrelated Parents

When two projects the active project inherits from each have an object at the
same path, and neither inherits it from the other, the active project uses the
one that comes later in its [load order](multi-repo.md#load-order), and warns
when it lists the path (`tcw capabilities list --scope up`, for example) and in
`tcw validate`. In [the complex example](../../examples/complex/README.md),
`shop` has two parents, `company` and `payments`, that each have `checkout/pay`,
and `shop` keeps its own object there; once that is removed, in a copy of the
example:

<!-- tcw-example: complex/shop -->

```console
$ tcw capabilities rm checkout/pay
removed docs/capabilities/checkout/pay/description.md
removed docs/capabilities/checkout/pay/tcw-capability.yaml
removed docs/capabilities/checkout
checkout/pay now shows payments.capabilities/checkout/pay
$ tcw capabilities list --scope up
warning: capabilities checkout/pay: 'company' and 'payments' each have an object at this path, and neither inherits it from the other; 'shop' uses the one from 'payments', which comes later in its load order, and nothing from 'company'; to choose for yourself, give 'shop' a complete object of its own at checkout/pay (a name, a Status and a description), holding every field you want
company.capabilities/accounts/sign-in
payments.capabilities/checkout/pay
payments.capabilities/payments/refund
```

An object `shop` keeps at that path is an override like any other: a field it
leaves out comes from the object that would be shown without it, here the one of
`payments`. If that one is `Partial` and has a `Gaps`, an object of `shop` that
sets a `Status` and says nothing about `Gaps` keeps the `Gaps` of `payments`.
Write `null` in a field to have no value there. Nothing comes from the other
parent, `company`.

### Status Across Projects

#### Delegated Status

A parent often declares a capability that only the projects inheriting from it
deliver: each app of a family, say, signs a user in, or does not. Its status in
the parent is then `Delegated`: declared here, and each project that inherits
it sets its own. In the parent:

```sh
echo "I can stay signed in on a device I trust." |
  tcw capabilities add accounts/stay-signed-in --status Delegated
```

In each project that inherits it, `tcw validate` warns until the project has
set a status:

```text
warning: recipes.capabilities/accounts/stay-signed-in: its status is Delegated by 'recipes', and 'recipes-mobile' has not set its own: set one with tcw capabilities set accounts/stay-signed-in --status <status>, or set Delegated to leave it to the projects that inherit from 'recipes-mobile'
```

A project in the middle of the family that does not deliver it itself can set
`Delegated` too, and the projects below it are then asked in turn. In the parent,
`tcw capabilities list --status Delegated` lists what is left to others. When
the parent lists its children under `children:`,
`tcw capabilities show <path> --scope down` shows each one's status.

A `Delegated` capability takes no `Gaps` and no `Blocked by`, since nothing is
delivered there. An override that sets `Delegated` over a `Partial` clears the
inherited one with `--field 'Gaps='`. A TCW older than this status reports it
as invalid, so upgrade every project of a family before you use it.

#### Status by Project

A capability inherited by several projects can have a different status in
each, when some of them override its `Status`. Under `--scope down` (the
active project and its descendants) and `--scope all` (its ancestors as well),
`show` and `--json` say each project's status. A plain listing stays one
identifier per line and shows none of it.

`show` groups the projects by status. Here, in a copy of
[the complex example](../../examples/complex/README.md), `shop` inherits
`checkout/pay` from `payments` and keeps its own object there; its child
`shop-web` inherits it unchanged, and its child `shop-mobile` overrides its
status:

<!-- tcw-example: complex/shop -->

```console
$ tcw -C ../shop-mobile capabilities set checkout/pay --status Partial --field "Gaps=Gift cards are not taken yet"
wrote docs/capabilities/checkout/pay/tcw-capability.yaml
$ tcw capabilities show checkout/pay --scope down
full-id: shop.capabilities/checkout/pay
owner: shop
overrides: payments.capabilities/checkout/pay
overridden by: shop-mobile.capabilities/checkout/pay
name: Pay at checkout
Status: Supported
status by project:
  Supported: shop, shop-web (inherited)
  Partial: shop-mobile

body:
  A customer pays for an order at the end of checkout, by card or with a gift card.
```

In `--json`, each capability's row carries `statuses`, with a value for each
covered project: its `project`, its `status`, whether it is `inherited`
unchanged, and the `full-id` of the object that project sees there.
[Listing Several Projects](cli.md#listing-several-projects) shows the same
capability in that form. Terms have no status, so their rows under `down` and
`all` carry `overridden-by` and no `statuses`.

## Keeping the ledgers in step with the code

### Declared Changes

A change to the product is described at each stage, each time more precisely,
until the ledgers themselves change:

1. **Request.** The request says in plain prose what users will be able to do
   differently, in its "Product changes" section. "None" is a valid answer.
2. **Spec.** The spec **declares** the changes, in `capabilities.yaml` at
   the root of the item's folder, naming each capability and term by its full
   identifier:

    ```yaml
    new: [shop.capabilities/billing/refund-a-payment]
    changed: [shop.capabilities/billing/view-a-payment]
    removed: [shop.capabilities/billing/legacy-export]
    taxonomy:
        new: [shop.taxonomy/refund]
        changed: []
        removed: []
    ```

    Each key is optional. `new`, `changed` and `removed` list capabilities;
    `taxonomy` lists terms the same way. A 3.x `capabilities.yaml` lists bare
    paths; `tcw migrate` rewrites them as full identifiers.

3. **Implement.** The capabilities and terms are changed with
   `tcw capabilities add <path> --status <status>`, `set` and `rm` (and
   `tcw taxonomy add`, `set` and `rm`), in the same change as the code. How each
   is worded follows your project's own instructions, if it has any:
   `tcw capabilities procedure create` and `tcw taxonomy procedure create`
   print them, and the `capabilities-create` and `taxonomy-create` skills
   read them. These instructions are a
   [procedure](configuration.md#procedures), which your project can change.
4. **The ledger gate** checks, on any move that takes the item past `implement`,
   that the ledgers show what was declared. The work guide has
   [its exact rules](work.md#ledger-gate).
5. **QA** checks the product's behavior against the request.

While the item is still being worked, `tcw validate` reports only what cannot
be right at any point: a `capabilities.yaml` that cannot be read, an unknown
key, and a line that cannot be checked, such as one in the 3.x form or one
naming a project that keeps no such ledger. A change not made yet is
not reported until the gate.

### Declaring a change in another project's ledger

A project that keeps no capabilities ledger, such as a planning project made
with `tcw project new work --id planning`, declares changes in another
project's ledger by naming that project in each full identifier:

```yaml
new:
    - shared-app.capabilities/authoring/add-a-claim # checked in shared-app's ledger
```

The ledger gate checks that line in `shared-app`'s ledger, so the capability is
changed in that project, with `tcw capabilities add <path> --status <status>`
run there. Any project
TCW can find on this machine can be named this way, whether or not either
project inherits from the other. A line naming a project that is not on
this machine, or whose ledger is kept in a repository not fetched here, is
reported by `tcw validate` as unresolved rather than as an error, so a fresh
clone can still be validated; the ledger gate still refuses it. A line
naming the planning project itself cannot be checked; `tcw validate` reports
it as an error, and the ledger gate names it:

```text
planning.capabilities/authoring/local-thing: could not be checked: this project ('planning') keeps no capabilities ledger; name the ledger's project in the entry (<project>.capabilities/authoring/local-thing)
```

`tcw capabilities list` and `drift` in such a project exit with code 1 and say
there is no capabilities store here.

### Checking the ledgers without a work item

A project can keep these ledgers and keep its work in another tracker. Nothing
then declares a change, so nothing checks that the ledgers follow the code. Two
things help:

- After you change code, type the name of the `extras-sync-records` skill, with
  ticket keys if you have them. It compares your change, the tickets and the
  ledgers, shows a table of what it would change, and asks about everything that
  is unclear or contradictory. It writes only the rows you approve.
- With `check` after its name, it shows the same table and changes nothing. Run
  it before you ask for a review.

Agents do not start this skill by themselves.

### Capability Drift

**Drift** is a difference between what finished work declared and what the
ledgers say today. `tcw capabilities drift` finds it, and also lists inherited
capabilities nobody here has ruled on. It
prints one finding per line, `<kind>: <path>: <message>`, where the second part
is the capability's full identifier (or, for an unreadable declaration, the
work item), prints nothing when there is none, and exits with code 1 when it
found anything, so a continuous-integration job can run it. The kinds are:

- **`unreviewed`**: an inherited capability this project has never overridden,
  so its status is still the one it inherits, such as
  `unreviewed: shared.capabilities/payments/invoices: inherited, and its status is still the one it inherits; never ruled on here`;
- **`drift`**: a completed item declared a change that today's ledgers do not
  show. For each capability or term, the **newest declaration wins**, by the
  item's creation date, so a later item that declares it differently
  supersedes an earlier one;
- **`ambiguous`**: the newest declarations of one capability disagree, because
  items created on the same day declare it both kept and removed;
- **`unchecked`**: a declaration that could not be checked, such as a
  `capabilities.yaml` that cannot be read.

In Jira mode, drift asks Jira which items are completed, so it needs the
network. When the project's Jira settings come from a parent that is not on
this machine, drift exits with code 7 before contacting Jira, naming the
missing project and the setting (`work.jira`) it would supply.
