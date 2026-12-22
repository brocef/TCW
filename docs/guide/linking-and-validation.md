# Linking and Validation

How TCW names each object it keeps, how one object's text points at another
with a `tcw://` link, and the single command that checks a whole project,
`tcw validate`.

## Contents

- [Full Identifiers](#full-identifiers)
- [`tcw://` Addresses](#tcw-addresses)
    - [Object Addresses](#object-addresses)
    - [Folder Addresses](#folder-addresses)
    - [Address Syntax](#address-syntax)
- [References](#references)
    - [Linking one object to another](#linking-one-object-to-another)
    - [Marking a link as known to be missing](#marking-a-link-as-known-to-be-missing)
    - [TCW 3.x Links](#tcw-3x-links)
- [Validation](#validation)
    - [Running `tcw validate`](#running-tcw-validate)
    - [Findings](#findings)
    - [Check Results](#check-results)
    - [Checks](#checks)
        - [Configuration](#configuration)
        - [Projects](#projects)
        - [Stores](#stores)
        - [Files](#files)
        - [Links](#links)
        - [Object Folders](#object-folders)
        - [Taxonomy and Capabilities](#taxonomy-and-capabilities)
        - [Work Items](#work-items)

## Full Identifiers

Every [object](cli.md#objects), a taxonomy entry, a capability or a work item, has
one name, its **full identifier**:

```
<project>.<namespace>/<id-path>
```

- `<project>` is the ID of the project that owns the object: lowercase letters
  and digits joined by single hyphens, such as `core` or `billing-api`. The
  IDs `t`, `c`, `w` and `local` are reserved and name no project.
- `<namespace>` is the kind of object: `taxonomy`, `capabilities` or `work`. It
  tells you which of the project's stores holds the object.
- `<id-path>` is the path of the object's folder within that store, its
  folder names joined by `/`. Each folder name, an **id-part**, holds
  letters, digits, `-` and `_`, starts with a letter or a digit, and is at
  most 128 characters long. The id-path is matched exactly, letter case
  included, even on a disk that ignores case. `tcw taxonomy add` and
  `tcw capabilities add` refuse (exit 3) a path one of whose folders already
  exists spelled in other letter case, naming the folder as it is spelled,
  so two folders whose names differ only in case are never made.

A full identifier is at most 255 characters long. Examples:
`core.taxonomy/invoice`, `core.capabilities/billing/refund`,
`app.work/2026-10-24-app-epic`, and a nested work item,
`app.work/2026-10-24-app-epic/2026-10-24-a-part`.

Neither a project ID nor an id-part may hold a `.`, so a name with a `.`
before its first `/` is a full identifier, and any other name is an id-path in
the active project. Every command prints full identifiers in its
output, whichever form it was given; the forms a command accepts as input
(a full identifier, its address, a ticket key, a bare id-path) are in
[the command-line guide](cli.md#naming-an-object).

## `tcw://` Addresses

An **address** is a full identifier or a folder written after `tcw://`, so
that it can be the target of an ordinary Markdown link. There are two kinds.

### Object Addresses

```
tcw://<project>.<namespace>/<id-path>
```

names one object: `tcw://core.taxonomy/invoice` is the address of the
taxonomy entry `core.taxonomy/invoice`. An object's address never ends in
`/`.

### Folder Addresses

```
tcw://<project>.path/<folder>
tcw://<project>.<namespace>.path/<folder>
```

names a folder on disk instead of an object: a folder in the project's root,
or, with a namespace, a folder in one of its stores. `tcw://core.path/` is the
root of the project `core`, and `tcw://workspace.path/docs/app/work` is a
folder inside the project `workspace`. The `/` after `.path` is always
written. The folder path is made of folder names holding letters, digits,
`-`, `_`, `.` and `~`, with no empty part (`//`) and no part that is `.` or
`..`, which a web browser's address parser would drop. A folder address is
how a store kept in another project's folder is placed (`<namespace>.path` in
`.tcw/tcw-config.yaml`), and one of the ways to name the project a command
runs in, such as `tcw -C tcw://<id>.path/ validate`.

A folder address is about folders on this machine, as manifests and locating
a project are: they say where a project or a store sits here, and another
machine may place it elsewhere. Parent links, full identifiers, which project
owns an object, inheritance, overrides and `--scope` are what every store
keeps, whatever it is made of.

### Address Syntax

These rules hold for both kinds of address:

- The scheme may be written in any case: `TCW://core.taxonomy/invoice` is
  the same address as `tcw://core.taxonomy/invoice`, in a command, after
  `tcw -C`, as a store's location and in a Markdown link. TCW always writes
  it as `tcw://`, so a link that a rename or move rewrites comes out in lower
  case.
- Everything before the first `/` after the scheme (the project ID, the
  namespace and `.path`) is lowercase.
- An address holds only letters, digits, `-`, `_`, `.`, `~` and `/`: no
  query (`?`), no fragment (`#`), no port, no user name and no
  percent-encoding (`%20` and the like).

## References

A **reference** points from one object to another and names its target by full
identifier. Some are kept in a field: a capability's `Subject` and `Feature`, a
term's or capability's `parent`, a work item's `parent` and `blocked-by`. The
others are `tcw://` links written in an object's text.

### Linking one object to another

Any object's Markdown text, such as a taxonomy entry's or a capability's
`description.md` or a work item's documents, can point at another object with
a `tcw://` link:

```markdown
See [Validate a project](tcw://core.capabilities/cli/validate-a-project)
and the [reference](tcw://core.taxonomy/reference) term, or work item
[app.work/2026-10-24-app-epic](tcw://app.work/2026-10-24-app-epic).
```

These are ordinary inline Markdown links, so any Markdown viewer shows them as
links, and [the local web app](web-viewer.md) follows them inside the app.
They are additional to the references kept in fields, not a replacement for
them. TCW changes such a link only when a
[rename or move](taxonomy-and-capabilities.md#renaming-and-moving) changes the
identifier it names. In a project that keeps the fields of its terms and
capabilities as front matter at the top of `description.md`
(`record-layout: front-matter`, described in
[Metadata Layout](taxonomy-and-capabilities.md#metadata-layout)), links are read
in the description below the front matter only.

**A link may name an object in any project TCW can locate**, not only the
project itself or one it inherits from: a parent, a child, or any other
project that a manifest lists, that a `TCW_PROJECT_<ID>` variable places, or
that a folder next to this project's root, or enclosing it, declares.
[Project Lookup](multi-repo.md#project-lookup) says how TCW locates a project.

### Marking a link as known to be missing

Some links can never be mended, such as one to an item that was never brought
over from an earlier tracker. Put this comment directly after the link:

```markdown
[the old ticket](tcw://shop.work/2019-01-01-x)<!-- tcw: known-missing -->
```

`tcw validate` then gives no error for that link, and counts it at the end of
the line for `links`. The comment is not shown where the text is displayed.

It covers one thing only: the project is known, its store was read, and the
object is not in it. A malformed address, a project nothing declares, and a
store that cannot be read stay errors, and a project that is not on this
machine stays **unresolved**.

A comment that is not right is a **warning** with its line: the object
exists after all, the comment follows no link that is checked, or it starts
with `tcw:` and says something else. It cannot follow `[text][name]` or the
definition `[name]: tcw://…`: write such a link with its address in
parentheses to mark it.

### TCW 3.x Links

TCW 4.0 never follows a link written for TCW 3.x, such as `tcw://C/billing/pay`.
`tcw validate` reports each as an error,
`tcw://C/billing/pay is a TCW 3.x reference; TCW 4 writes tcw://<project>.<namespace>/<id-path> (run 'tcw migrate' in this project)`,
and `tcw migrate` rewrites them all. The migration guide's
[Names and addresses](../upgrading/migration-guide-3.X-to-4.0.0.md#names-and-addresses)
shows each old form beside its new one.

## Validation

**Validation** is checking a whole project with one command, `tcw validate`. It
makes several checks, each of which passes, fails or is skipped, and reports what
it finds as findings.

### Running `tcw validate`

`tcw validate` checks the project it is run in: its configuration and its
manifests, its parent and child links, its taxonomy, capabilities and work
stores wherever each lives (moved with `<namespace>.path`, or kept in another
repository with `<namespace>.repository`), and its work items.

```sh
tcw validate            # everything, without contacting anything
tcw validate --remote   # also check a Jira-mode project against Jira
```

**`tcw validate` never needs the network.** In Jira mode it checks the item
folders and their files, and nothing Jira holds, so the work-item checks that
need an item's properties wait for `--remote` (see
[Work Items](#work-items) below). `tcw validate --remote` also reads
Jira, changing nothing there, as
[the Jira guide](jira.md#checking-the-jira-setup) describes; in a project whose
work is not kept in Jira, `--remote` is a usage error.

`tcw validate` exits with code 1 when there is any error, and 0 otherwise; with
`--remote`, 5 when Jira could not be reached. With `--allow dangling-links` it
also exits 0 when every error is a link to something that does not exist. Those
links are still printed as errors. So `tcw validate` answers whether all is
well, and `tcw validate --allow dangling-links` whether anything is broken. Run
in a folder that holds no project, it exits 1, saying there is no TCW project
here and naming `tcw project new --id <id>`; run in a TCW 3.x project, it exits
1 with
`<folder> is a TCW 3.x project (tcw-config.yaml at its root, no .tcw/tcw-config.yaml); run 'tcw migrate' in it to move it to TCW 4`.
The other codes are in [the command-line guide](cli.md#exit-codes).

### Findings

A **finding** is one problem that a check reports. `tcw validate` prints one per
line on standard output, `<severity>: <where>: <message>`, and nothing when the
project is clean. `<where>` is a file or folder, relative to the project when it
is inside it. Each finding has one of three severities:

- **`error`**: something is wrong and must be fixed;
- **`warning`**: something is probably wrong, or will become a problem;
- **`unresolved`**: TCW could not check it, because what it would need to
  read is not on this machine, such as a parent project that was never
  cloned. It is neither a warning nor an error, so a check run in continuous
  integration on one repository passes without the others.

A count of each closes the run, on standard error, such as
`1 error, 2 warnings, 0 unresolved`. What is said about the run rather than
found in it also goes to standard error: after the findings and before the
count, a check that was skipped and why; and, before the findings, each
related project that a `TCW_PROJECT_<ID>` variable places, in the form
`connected project '<id>' is overridden by TCW_PROJECT_<ID> to <folder>`.
The order is the same when both streams go into one pipe or file, as with
`tcw validate 2>&1 | less`.

A script that reads the findings reads standard output, which holds nothing else.

### Check Results

Just before the count of findings, on standard error, comes one line for each
check:

```text
configuration: pass
projects: pass (1 unresolved)
stores: pass
files: fail (1 error)
links: pass; 17 known to be missing
taxonomy: skip: a YAML problem stops it
capabilities: skip: a YAML problem stops it
work: pass
jira: skip: needs --remote
```

- **`pass`**: the check ran and found no error. Warnings and unresolved
  findings are counted in brackets.
- **`fail`**: it found at least one error.
- **`skip`**: it did not run, or could not finish, for the reason given. A
  check that was skipped says nothing about what it would have found.

A file with broken YAML stops the `taxonomy` and `capabilities` checks only
when it holds the fields of a term or a capability, which those checks read: one
of this project's own, or one it inherits from another project. They
still say then which files and folders are in the wrong place. Any other broken
file is reported, and the checks run.

Some problems stop the checks that come after them:

- **A problem in the project's own parent or child links**, such as a loop, means
  there is no order in which to read the projects it inherits from. The run stops
  after the `configuration` and `projects` checks. So it does for a
  `.tcw/tcw-config.yaml` that cannot be read, or a manifest with any mistake in it.
- **Stores that share a folder, or lie inside one another,** stop every check
  after `stores`.

`taxonomy`, `capabilities` and `work` are left out in a project that keeps no
such store, and `jira` in one that keeps its work in files.

### Checks

Each section below is about one of the checks named in those lines, except that
[Object Folders](#object-folders) covers what three of them share. Each finding is
quoted as `tcw validate` prints it after `<severity>: <where>: `, with a name in
angle brackets, such as `<id>` or `<folder>`, in place of what a real run prints
there, and `<…>` for a long path.

#### Configuration

The `configuration` check reports every problem in `.tcw/tcw-config.yaml` and in
personal configuration, each named by its key. A personal file that git tracks,
`.tcw/tcw-config.local.yaml` (your configuration for this project, on this
machine) or `.tcw/tcw-manifest.local.yaml`, is a **warning**: it is meant to
stay out of version control. So is a key of `.tcw/tcw-config.yaml` that TCW does
not know, at the top level or directly under `taxonomy` or `capabilities`: it is
ignored, and often a misspelling. No other command says so.

| What is found                                                                                                 | Severity  | The message                                                                                                                                                                                                                       |
| ------------------------------------------------------------------------------------------------------------- | --------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| A store path that is absolute on any system (`/x`, `\x`, `C:/x`) or starts with `~` in `.tcw/tcw-config.yaml` | `error`   | `taxonomy.path: must be a path relative to the project, or a tcw:// .path address such as tcw://<project>.path/<folder>; a folder that sits elsewhere on this machine is placed by an entry in .tcw/tcw-manifest.local.yaml`      |
| `record-layout: front-matter` in a `.tcw/tcw-config.yaml` whose `tcw-version` is older than 4.3               | `error`   | `record-layout is front-matter, but tcw-version is <version>: a TCW older than 4.3.0 would read this project as having no taxonomy or capabilities; run 'tcw project convert-records', which records the version that reads them` |
| A 3.x configuration file left at the root of a TCW 4 project                                                  | `warning` | `a TCW 3.x configuration file at the root of a TCW 4 project; TCW 4 reads .tcw/tcw-config.yaml only, so delete this one`                                                                                                          |
| A `tcw migrate` that stopped, its progress file still in `.tcw/` (the root-file warning is then left out)     | `error`   | `an unfinished 'tcw migrate': run 'tcw migrate' again in this project to finish it`                                                                                                                                               |
| The same, with a file changed since the run stopped, so that running `tcw migrate` again would be refused     | `error`   | `an unfinished 'tcw migrate' whose progress record does not match the project: <file>: <why>; <advice>`, the advice word for word as `tcw migrate`'s blocker B17 gives it                                                         |

#### Projects

The `projects` check reads the project's parent links, its children and its
manifests, which [Related projects](multi-repo.md) describes. It checks every
entry of `.tcw/tcw-manifest.yaml` and `.tcw/tcw-manifest.local.yaml`, whether or
not anything names that project. A related project that is not on this machine
is **unresolved**. A manifest with a mistake in it, such as an absolute path in
the shared one, is an **error**, and none of its entries is used.

| What is found                                                            | Severity     | The message                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                  |
| ------------------------------------------------------------------------ | ------------ | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| A manifest entry whose folder is not on this machine (missing, or empty) | `unresolved` | `project '<id>' is not on this machine: <manifest> places it at <folder>`, followed, when the entry names a repository, by `, from <repository>; fetch it with 'tcw project provision <id>'`                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                 |
| A manifest entry whose folder declares another ID                        | `error`      | `entry for '<id>' in <manifest> places it at <folder>, which declares '<other>', not '<id>'`                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                 |
| A manifest entry whose folder is not a TCW project                       | `error`      | `entry for '<id>' in <manifest> places it at <folder>, which is not a TCW project: it holds files and no .tcw/tcw-config.yaml`                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                               |
| A manifest entry whose folder holds a 3.x project                        | `error`      | `entry for '<id>' in <manifest> places it at <folder>, which is a TCW 3.x project (tcw-config.yaml at its root, no .tcw/tcw-config.yaml); run 'tcw migrate' in it to move it to TCW 4`                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                       |
| A parent that is not on this machine                                     | `unresolved` | `project '<id>' is not on this machine: <where TCW looked>; could not check what it passes down to '<project>' or the projects above it`, then `; could not check the taxonomy inherited from it`, and the same for capabilities and configuration where it passes them                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                      |
| A listed child that is not on this machine                               | `unresolved` | `project '<id>' is not on this machine: <where TCW looked>; could not check that it names '<project>' as a parent`                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                           |
| A parent whose own parent links cannot be read                           | `unresolved` | `could not check what '<id>' passes down to '<project>': <the problem>`                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                      |
| A loop in parent links                                                   | `error`      | `loop in parents: <id> -> <id> -> <id>`                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                      |
| A listed child that does not name the project among its parents          | `error`      | `'<child>' is listed as a child of '<project>' but does not name '<project>' among its parents`                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                              |
| No load order keeps every project's own order of parents                 | `warning`    | `load order: no order keeps every project's own order of parents (at '<project>': '<id>', '<id>' cannot be placed); using depth-first order <id>, <id>, …, <project>; the order of each project's parents: list sets the load order, and listing the parents of '<id>' as <id>, <id> instead gives an order that keeps every other project's own order; to choose a configuration value yourself, set the value in '<project>' itself, which loads last and wins`; the second `own order` is followed by ` of the parents that pass something, in the projects '<project>' inherits from` when the order suggested goes against a list through a parent that passes nothing (`inherit: none`); when reordering one list would not do, the part from `, and listing` to `own order` reads `: reorder the lists that disagree` |

#### Stores

The `stores` check is that each store can be opened, and that no two overlap. A
store declared in a repository that has not been fetched here is **unresolved**,
with the command that fetches it, so a fresh clone passes; its objects are not
checked, and what names one of them, such as a capability's `Subject`, is
**unresolved** too. Any other reason is an **error**, such as a `path` that
names a file, or a `repository` that has been fetched and has no folder at its
`path`, or a `docs/<store>` folder that you may not read. When the taxonomy
cannot be opened, the capabilities are still checked, except for the `Subject`
and `Feature` that name its terms, and a note says so.

| What is found                                                                               | Severity | The message                                                                                                                                                                                     |
| ------------------------------------------------------------------------------------------- | -------- | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| A store that lies inside another store                                                      | `error`  | `the capabilities store of project '<id>' (<…>) lies inside the work store of project '<id>' (<…>); stores never nest or share a folder`                                                        |
| Two stores in one folder                                                                    | `error`  | `the taxonomy store of project '<id>' (<…>) is the same folder as the work store of project '<id>' (<…>); stores never nest or share a folder`                                                  |
| Store locations whose folder addresses loop                                                 | `error`  | `taxonomy.path: store locations loop: <id> taxonomy -> <id> taxonomy -> <id> taxonomy`                                                                                                          |
| An axis's 3.x inheritance list left in `.tcw/tcw-config.yaml`, which `tcw migrate` converts | `error`  | `… was removed in TCW 4.0: a project inherits its taxonomy from its parents; name each project it inherits from under 'parents:' with an 'inherit' that includes taxonomy, and delete this key` |

#### Files

The `files` check is that the YAML files in the stores load cleanly. A key
written twice in one file is an error. A value that cannot exist, such as the
date `2026-13-45`, is an error like any other malformed YAML. In a project whose
`record-layout` is `front-matter`, the front matter of each term's and
capability's `description.md` has to load cleanly too: front matter that does
not parse, repeats a key or is not a mapping is reported at `description.md`,
with the line counted from the file's first line, the opening `---`.

A term's or a capability's [state file](#object-folders), and the front matter
that takes its place, has to be a mapping (a set of `key: value` lines). One that
is not is reported by name:

```
error: docs/capabilities/billing/invoices/tcw-capability.yaml: expected a mapping, found list
```

A work item's `tcw-work-item.yaml` that is not a mapping is reported by the `work`
check instead, as unreadable, and standard error says that the references in it
were not checked. Any _other_ YAML file in the stores may be any shape at all,
such as a work item's `capabilities.yaml`, which the `work` check reads, and a
YAML file in an object's `resources/` folder is not read at all.

#### Links

The `links` check is that the `tcw://` links in every Markdown file of the
stores resolve, including the Markdown in an object's `resources/` folder. Links
inside code spans and fenced code are ignored (code marked by indentation alone
is not), so documents that teach the scheme do not fail themselves. Every form
Markdown has for a link is read: `[text](tcw://…)`, also with a title or with
the address in angle brackets, `<tcw://…>` by itself, and the definition
`[name]: tcw://…` that `[text][name]` uses. An HTML `<a href>` is not. An
object's address is checked in its owner's own store; a folder address is
checked for its form and that its project can be located, not that the folder
exists. A link into a project that is not on this machine, or into a store whose
repository has not been fetched here, is **unresolved**. A link can be marked as
[known to be missing](#marking-a-link-as-known-to-be-missing).

A finding about a link prints the address and then the reason, such as
`tcw://core.taxonomy/nothing → no taxonomy entry core.taxonomy/nothing`, or
`tcw://gone.taxonomy/x → project 'gone' is not on this machine: <…>` for a link
into a project that is not on this machine. A link whose form is wrong says so
after the address, such as
`tcw://demo.path/../x is not a tcw:// address: a folder path has no '.' or '..' part, which a URL parser would drop`.

#### Object Folders

An **object folder** is the folder of one term, capability or work item. The
`taxonomy`, `capabilities` and `work` checks each report the findings below for
the folders of their own store, in the same words. An object folder holds only:

- its **state file**, the YAML file that holds its fields and marks the folder as
  an object: `tcw-taxonomy.yaml`, `tcw-capability.yaml` or `tcw-work-item.yaml`;
- its other fixed files: a `description.md`, or a work item's `capabilities.yaml`
  and `capabilities-start.yaml`;
- the folders of its child objects, and a work item's stage and comment folders;
- its `resources/` folder, for anything else.

In a project whose `record-layout` is `front-matter`, a term's or capability's
folder is marked by its `description.md` instead, which holds its fields as front
matter and is its one fixed file. A folder that holds no object of its own and
groups others is an **organising folder**. A folder that you may not read is an
**error**, unless its name starts with a dot.

| What is found                                                                                                                                        | Severity  | The message                                                                                                                                                                                                                           |
| ---------------------------------------------------------------------------------------------------------------------------------------------------- | --------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| A file in an object's folder that is not one of its own files                                                                                        | `error`   | `is not one of <full identifier>'s files; move it into resources/`                                                                                                                                                                    |
| A folder in an object's folder that is not a child object (it has no state file, or, under `front-matter`, no `description.md`) and not `resources/` | `error`   | `is not a child object of <full identifier>: it has no <state file, or description.md>; give it one, or move it into resources/`                                                                                                      |
| A folder with a reserved name outside its own place, such as `resources` at a store's root                                                           | `error`   | `'resources' is reserved in the taxonomy store`                                                                                                                                                                                       |
| A file directly in a store's root, or in an organising folder, other than that root's or folder's `README.md`                                        | `warning` | `is not part of any object`                                                                                                                                                                                                           |
| An organising folder with no object anywhere below it                                                                                                | `warning` | `holds no TCW object`                                                                                                                                                                                                                 |
| A folder you may not read                                                                                                                            | `error`   | `cannot be read, so what it holds is not checked`                                                                                                                                                                                     |
| A folder holding a 3.x `meta.yaml` or `item.yaml` and no state file, which `tcw migrate` converts                                                    | `error`   | `holds a TCW 3.x meta.yaml; run 'tcw migrate' in this project`                                                                                                                                                                        |
| A state file in a store's root (under `front-matter`, a `description.md` there)                                                                      | `error`   | `the store's root is not an object; move this file into an object's folder`                                                                                                                                                           |
| A term or capability kept in the [metadata layout](taxonomy-and-capabilities.md#metadata-layout) the project's `record-layout` does not name         | `error`   | `this record is in the <other layout> layout, but the project's record-layout is <layout>; run 'tcw project convert-records'`                                                                                                         |
| A folder holding both a state file and a `description.md` with front matter, left by a `tcw project convert-records` that stopped                    | `error`   | `this record is half converted between layouts; run 'tcw project convert-records'`                                                                                                                                                    |
| Under `front-matter`, a term's or capability's `description.md` with no front matter                                                                 | `error`   | `has no front matter: its first line must be '---', followed by 'tcw-version: <running version>'`, or, when only the closing line is missing, `its front matter is not closed: add a line that is exactly '---' after the last field` |
| A work item folder, named as the backend names items, with no state file                                                                             | `error`   | `is missing; it holds the item's properties and stage` (in Jira mode, `is missing; it holds the ticket's key`)                                                                                                                        |
| A folder holding a work item's state file whose name breaks the backend's rule                                                                       | `error`   | `is not an item folder: its name must be a date, then title words`                                                                                                                                                                    |
| A state file with no `tcw-version`, which 3.x never wrote under a 4.0 name, so `tcw migrate` is not named                                            | `error`   | `has no tcw-version: add 'tcw-version: <running version>' as its first line`                                                                                                                                                          |
| A state file written by a newer TCW; none of its other checks run                                                                                    | `error`   | `was written by TCW 9.0 (tcw-version 9.0.0), newer than this TCW (<running version>); upgrade TCW`                                                                                                                                    |
| An `id` that differs from the object's folder name                                                                                                   | `error`   | `id '<id>' is not its folder's name, '<folder>'; an object's ID is its folder's name, so remove id or set it to '<folder>'`                                                                                                           |
| An object nested in the folder of an object that is not its `parent`                                                                                 | `warning` | `<full identifier> sits in the folder of <full identifier>, but its parent is <full identifier, or not set>; parent: decides (<how to set it>, or move the folder)`                                                                   |
| An object whose full identifier is longer than 255 characters, such as one placed by hand                                                            | `error`   | `<full identifier> is 317 characters; a full identifier is at most 255`                                                                                                                                                               |

#### Taxonomy and Capabilities

The `taxonomy` and `capabilities` checks read each of the project's own objects
as the project sees it, combined with what it
[inherits](taxonomy-and-capabilities.md#inheritance); the references between
them, `parent` included; and overrides, as
[the taxonomy and capabilities guide](taxonomy-and-capabilities.md) describes
them. Inherited content that cannot be read is **unresolved**, and the checks
that need it are left out.

| What is found                                                                                                                                       | Severity     | The message                                                                                                                                                                                                                                                                                                                                                                     |
| --------------------------------------------------------------------------------------------------------------------------------------------------- | ------------ | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| A term's or capability's `parent` that names nothing                                                                                                | `error`      | `dangling parent ref '<full identifier>'`                                                                                                                                                                                                                                                                                                                                       |
| ... that names an object of another namespace                                                                                                       | `error`      | `parent '<project>.taxonomy/<id-path>' names a term; this command takes a capability (capabilities namespace)`                                                                                                                                                                                                                                                                  |
| ... that names the object itself, or, in an override, the object it overrides                                                                       | `error`      | `parent names the object itself`                                                                                                                                                                                                                                                                                                                                                |
| ... that makes a loop, reported at each object in it                                                                                                | `error`      | `parent forms a loop: <full identifier> -> <full identifier> -> <full identifier>`                                                                                                                                                                                                                                                                                              |
| ... written as a bare 3.x path, which `tcw migrate` rewrites                                                                                        | `error`      | `parent '<id-path>' is a TCW 3.x reference; TCW 4 writes <project>.capabilities/<id-path> (run 'tcw migrate' in this project)`                                                                                                                                                                                                                                                  |
| ... in a project that is not on this machine                                                                                                        | `unresolved` | `parent ref '<full identifier>' could not be checked: project '<id>' is not on this machine: <…>`                                                                                                                                                                                                                                                                               |
| An object of the project's own that overrides nothing and is not complete                                                                           | `error`      | `<full identifier> is incomplete: it overrides nothing, and has no name or description.md; if it overrode an object that moved or was removed, complete it or remove it`                                                                                                                                                                                                        |
| Two projects, neither inheriting from the other, with an object at one path                                                                         | `warning`    | `taxonomy <id-path>: '<first>' and '<second>' each have an object at this path, and neither inherits it from the other; '<project>' uses the one from '<second>', which comes later in its load order, and nothing from '<first>'; to choose for yourself, give '<project>' a complete object of its own at <id-path> (a name and a description), holding every field you want` |
| An `overrides` key in a state file, the 3.x override pointer that `tcw migrate` converts                                                            | `error`      | `'overrides' was removed in TCW 4.0: an override is an object at the same path as the object it overrides; run 'tcw migrate' in this project, or move this folder to that path and delete the key`                                                                                                                                                                              |
| An inheritance file from before TCW 2.5.0: `config.yaml` at the root of the taxonomy store, or `.config.yaml` at the root of the capabilities store | `error`      | `… since TCW 2.5.0; a project inherits taxonomy and capabilities from its parents (parents: in .tcw/tcw-config.yaml); delete this file`                                                                                                                                                                                                                                                            |

For that last one, name under `parents:` any project the file lists that you
still inherit from, then delete the file. TCW never edits or deletes it, and the
finding stays until it is gone, even if you already copied the list. The
[2.4 to 2.5 migration guide](../upgrading/migration-guide-2.4.X-to-2.5.0.md#how-you-find-out)
says why the file existed.

#### Work Items

With the filesystem backend, plain `tcw validate` runs every `work` check below
except the one for Jira-mode projects. In a Jira-mode project the stage, parent
and blocking items are kept in Jira, so plain `tcw validate` checks only each
item folder's name and its `tcw-work-item.yaml`, a ticket key used by two
folders, a folder of rounds for a stage Jira keeps, the latest `review` round,
and the form of each folder's `capabilities.yaml` and `capabilities-start.yaml`:
one that cannot be read or is malformed is an error, whatever the item's stage.
The `parent` and `blocked-by` and stage-ahead checks, and the check of the terms
and capabilities a `capabilities.yaml` declares, run only under
`tcw validate --remote`, which reads each item's properties from Jira and
reports under `jira`. A parent or blocker kept in the item's own file, because
Jira cannot link it, is checked without `--remote`. What else `--remote` checks
is in [Checking the Jira setup](jira.md#checking-the-jira-setup).

- a `tcw-work-item.yaml` that cannot be read is an **error**;
- in a Jira-mode project, a `tcw-work-item.yaml` whose `ticket:` is not the key
  its folder's name starts with is an **error** (in a file written by TCW 4.0.0,
  which holds the ticket's address, that address must be on `work.jira.site` and
  name the folder's key), and so is a parent or a blocker
  kept in that file that is a ticket on the project's own Jira site, since that
  belongs on the ticket; the finding gives the `tcw work edit` that moves it there;
- a `parent` or `blocked-by` naming an item that does not exist is a
  **warning**, such as
  `blocked-by references a missing item, core.work/2026-01-01-missing`;
- an item whose stage is ahead of its documents, such as an item at
  `implement` with nothing from `spec`, is a **warning** until the
  item is finished (it happens when an item was forced past a stage, or
  its ticket was moved by hand in Jira);
- a reference into a project that is not on this machine is **unresolved**, and
  the finding says it `is in a project that cannot be reached from here`;
- the latest `review` or `qa` round with no usable `verdict` and `judges` is
  a **warning**, because `tcw work advance` refuses past that stage until it
  has them.

**Each unfinished item's `capabilities.yaml`** names the terms and capabilities
the item changes, by full identifier. While the item is being worked, only what
cannot be right at any point is reported. These are **errors**: a file that
cannot be read or is malformed, an unknown key, an entry that is not a full
identifier, an entry naming a project TCW cannot locate, an entry naming the
item's own project when it keeps no ledger, an entry naming another project that
is here and keeps none, and an entry whose ledger is here but cannot be read. An
entry that could not be checked because what it needs is not on this machine is
**unresolved**: its project, the repository its ledger is kept in, a project
that ledger inherits from, or the repository that project's ledger is kept in.
`tcw validate --remote` reports these the same way in a Jira-mode project. A
change not made yet is not reported; the ledger gate, the check TCW itself runs
before an item moves past `implement` ([the work guide](work.md#ledger-gate)),
checks those then, and it refuses an entry it could not check whether or not
`tcw validate` called it unresolved.
