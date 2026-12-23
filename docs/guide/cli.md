# The Command Line

Every `tcw` command follows the same rules about how it is named and given its
input, how it names an object, which projects it reads, what it prints and
where, and the number it exits with. This guide describes those rules, so that a
script, a hook or an agent can rely on them without reading each command's code.
Each command's own options are in its `--help`; what the commands do is in the
guides for [work](work.md),
[taxonomy and capabilities](taxonomy-and-capabilities.md) and
[validation](linking-and-validation.md).

## Contents

- [Commands](#commands)
    - [Command Names and Help](#command-names-and-help)
    - [Command Suggestions](#command-suggestions)
    - [Running a command in another project's folder: `-C`](#running-a-command-in-another-projects-folder--c)
    - [Standard Input](#standard-input)
    - [Git State](#git-state)
- [Objects](#objects)
    - [Naming an object](#naming-an-object)
    - [Child Object Folders: `--parent` and `--flat`](#child-object-folders---parent-and---flat)
- [Scope](#scope)
    - [Choosing a scope: `--scope`](#choosing-a-scope---scope)
    - [Keeping one covered project: `--project`](#keeping-one-covered-project---project)
    - [Unavailable Projects](#unavailable-projects)
- [Output Contract](#output-contract)
    - [Standard Output](#standard-output)
    - [Printing fewer rows: `--limit`](#printing-fewer-rows---limit)
    - [Standard Error](#standard-error)
    - [Exit Codes](#exit-codes)
    - [JSON Output: `--json`](#json-output---json)
        - [Object Keys](#object-keys)
        - [Listing Several Projects](#listing-several-projects)
        - [Listing One Covered Project](#listing-one-covered-project)
        - [Listing with a Missing Parent](#listing-with-a-missing-parent)
- [Calling `tcw` from a script](#calling-tcw-from-a-script)

## Commands

### Command Names and Help

A command is written `tcw <noun> [<child noun>] <verb>`: `tcw work new`,
`tcw work tags add`, `tcw work stage prompt`, `tcw project config`. Three
commands are verbs on their own: `tcw validate`, `tcw serve` and `tcw migrate`.
Everything about the project itself, as opposed to its taxonomy, capabilities
and work, is under `tcw project`: `tcw project new` makes a project,
`tcw project info` and `tcw project path` describe it, `tcw project list` lists
it and its related projects, `tcw project config` prints its configuration,
`tcw project provision` fetches the stores and related projects it needs onto
this machine, and `tcw project convert-records` moves its terms and capabilities
to the other [metadata layout](taxonomy-and-capabilities.md#metadata-layout).

`--help` works at every level. On a group, such as `tcw work --help`, it lists
the commands inside it. On a single command it says what the command is for,
then two lines, `Prints:` (what it puts on standard output) and `Writes:`
(what it changes on disk or in Jira), then a few example command lines.
`tcw --help` ends with the [exit codes](#exit-codes).

### Command Suggestions

A command name `tcw` does not know is a usage error (exit code 2), and the last
line of the error suggests what was probably meant. Mistyping list after
`tcw work` is answered with ``did you mean `tcw work list`?``. Typing new
straight after tcw, with no noun, is answered with ``did you mean `tcw work new`
or `tcw project new`?``, because both exist. Typing list straight after tcw
suggests ``did you mean one of `tcw taxonomy list`, `tcw capabilities list`,
`tcw work list`?``, and no project command, since listing projects is a question
about the project rather than one of its three axes.

Four commands of TCW 3.x that are gone in 4.0, `init`, `projects`, `config` and
`provision`, are each answered with the `tcw project` command that replaces it.
The [3.x-to-4.0 migration guide](../upgrading/migration-guide-3.X-to-4.0.0.md)
lists the exact line each one prints.

### Running a command in another project's folder: `-C`

The option `-C`, given straight after `tcw` and before the command, runs any
command as if `tcw` had been started in another folder, such as
`tcw -C <folder> work list`. The project in that folder is then the
[active project](multi-repo.md#projects-and-the-active-project), the one the
command runs as, with that project's own configuration, personal settings,
stages, checks and hooks, and a relative path given to the command, or printed
by it, is relative to that folder.

The folder can be given in two ways:

- as a path, relative to the current folder or absolute, such as
  `tcw -C ../core work list`; a path that is not an existing folder is a usage
  error (exit code 2), `cannot run in ../nope: no such folder`;
- as a folder address, `tcw -C tcw://core.path/ work list`, which names a
  project by its ID and lets TCW find that project's folder the way it finds
  any related project ([Project Lookup](multi-repo.md#project-lookup) says how).

`-C` can be repeated, and each one is read from the folder the one before it
chose, so `tcw -C tcw://core.path/ -C tcw://other.path/ project info` runs in
`other`'s folder as found from `core`'s.

`-C` reaches only folders on this machine. A project that is not here cannot be
run in: `tcw -C tcw://core.path/ work list`, when `core` is not on this machine,
exits 5 with a line saying so and where TCW looked. Finding folders is about
where projects sit on this machine; the parent links, full identifiers,
ownership, inheritance and `--scope` are what every project keeps, whatever
store holds it.

A command changes only the objects of the project it runs as, so `-C` is also
how to change another project's; see
[Changing another project's objects](multi-repo.md#changing-another-projects-objects).

### Standard Input

No `tcw` command stops to ask for confirmation or for a value. Everything it
needs is given as an argument or an option, read from a file, or piped in on
**standard input** (stdin). This is what lets an agent or a hook run any command
unattended.

Text too long for a command line is what stdin is for:

- `tcw work new` reads the item's request, what it asks for;
- `tcw work comment` reads the comment;
- `tcw taxonomy add` reads the term's description;
- `tcw capabilities add` reads the capability's body.

In a copy of `bookshelf`, of [the unary example](../../examples/unary/README.md),
`printf` stands in for a file or another program:

<!-- tcw-example: unary/bookshelf -->

```console
$ printf 'Members leave books on the shelf for others to borrow.\n' | tcw work new "Accept donated books"
created docs/work/2026-12-11-accept-donated-books/
wrote docs/work/2026-12-11-accept-donated-books/tcw-work-item.yaml
wrote docs/work/2026-12-11-accept-donated-books/request/request.md
bookshelf.work/2026-12-11-accept-donated-books
$ printf 'The desk asks for the notice in large type.\n' | tcw work comment bookshelf.work/2026-12-10-search-by-author
wrote docs/work/2026-12-10-search-by-author/comments/20261211T183011Z.md
```

A command waits only a short time for piped text to start arriving (two
seconds, or the number of seconds in the environment variable
`TCW_STDIN_TIMEOUT`) and then carries on without it, saying so on stderr. Text
that starts and then stops before it ends is refused, rather than stored half
written. If standard input cannot be read at all, the command refuses and
creates nothing; when no text is meant, run it with `< /dev/null` (`< NUL` in
Windows cmd; in PowerShell, `$null | tcw …`). This works the same way on
Windows, macOS and Linux.

### Git State

TCW never changes git state: it writes files and leaves committing them to you. It
never stages, commits, pulls, pushes or switches a branch. The one command that
runs `git clone` is `tcw project provision`, which clones a store or a project
that is declared and missing, because you asked it to. TCW does **read** git
where it needs to:

- to find the repository a project or a store sits in, which `tcw project new`
  also does, to decide whether to add an ignore rule for your personal files;
- to check whether git tracks `.tcw/tcw-config.local.yaml` or
  `.tcw/tcw-manifest.local.yaml`, which `tcw validate` warns about;
- to notice that it is running in a linked
  [git worktree](multi-repo.md#git-worktrees);
- in `tcw project provision`, to check that a folder already there is a clone of
  the declared repository;
- to compare a related project's checkout with the repository it is declared to
  come from;
- in `tcw migrate`, to see which files git tracks and which it ignores.

A project that wants each move of a work item committed adds that itself. The
configuration guide's example of
[keeping git in step with each stage change](configuration.md#keeping-git-in-step-with-each-stage-change)
shows one way, with a prompt and a `post` hook.

## Objects

An **object** is any one of the things TCW keeps for a project: a taxonomy entry,
a capability or a work item.

### Naming an object

Every object has one name, its **full identifier**, such as
`app.work/2026-10-24-app-epic`, `core.capabilities/billing/refund` or
`core.taxonomy/invoice`;
[Full Identifiers](linking-and-validation.md#full-identifiers) says what each
part is. Some messages and argument names call a work item's full identifier its
**slug**. That is only a nickname, and only for work items:
`tcw taxonomy add --slug` gives something else, the last part of a term's path.

Wherever a command takes an object, it accepts:

- the **full identifier**, such as `core.work/2026-10-24-shared-epic`, which
  can name an object of any project TCW can find;
- its **[address](linking-and-validation.md#tcw-addresses)**, the full
  identifier written after `tcw://`, such as
  `tcw://app.work/2026-10-24-app-epic`; the scheme may be written in any case,
  so `TCW://app.work/2026-10-24-app-epic` is the same address;
- for a work item kept in Jira, its **ticket key**, such as `TCW-120`, meaning
  the item of this project that carries that key, or written as
  `<project>.work/TCW-120`, meaning that project's item with that key;
- a bare **id-path**, such as `2026-10-24-app-epic` or
  `2026-10-24-app-epic/2026-10-24-a-part`, meaning the object at that path in
  the active project. An object it inherits and does not
  override is named by its full identifier, or found by its id-path with
  `--scope up`.

Output always prints the full identifier, whichever form was given.

The name must match exactly. A shortened name, such as `app-epic` without its
date, or a nested item's last folder alone, is not completed for you: it is
reported as not found, exit code 4. A ticket key no item carries is not found
too, with `no work item in project 'app' carries the key TCW-120`. A text that
is none of these forms, or a full identifier in the wrong namespace (a taxonomy
entry given to `tcw work show`), is a usage error, exit code 2.

A full identifier can name an object of a related project. A command may read it
when that project is on this machine, and only a command run as that project
[may change it](multi-repo.md#changing-another-projects-objects).

### Child Object Folders: `--parent` and `--flat`

`--parent` on `tcw work new`, `tcw taxonomy add` and `tcw capabilities add`
sets the new object's parent and, when the parent is one of this project's
own objects, puts the new folder inside the parent's folder. A new work item's
id-path (its folder's path in the work store) then becomes
`<epic folder>/<new folder>`, as in this run in a copy of `bookshelf`, of
[the unary example](../../examples/unary/README.md):

<!-- tcw-example: unary/bookshelf -->

```console
$ printf 'Tell the member by email as well as on the shelf slip.\n' | tcw work new "Send the notice by email" --parent 2026-12-10-reserve-a-book
created docs/work/2026-12-10-reserve-a-book/2026-12-11-send-the-notice-by-email/
wrote docs/work/2026-12-10-reserve-a-book/2026-12-11-send-the-notice-by-email/tcw-work-item.yaml
wrote docs/work/2026-12-10-reserve-a-book/2026-12-11-send-the-notice-by-email/request/request.md
bookshelf.work/2026-12-10-reserve-a-book/2026-12-11-send-the-notice-by-email
```

A capability's path is read inside the parent's folder, unless it already starts
with the parent's path and a `/`, in which case it is used as given. With parent
`billing/invoices`, `bulk` makes `billing/invoices/bulk`, and so does
`billing/invoices/bulk`. Either way the new folder must be directly inside the
parent's: a deeper path, such as `extra/bulk`, is refused with exit code 2,
since only capabilities and `resources/` may sit in a capability's
[object folder](linking-and-validation.md#object-folders); give the deeper
capability as `--parent` instead. An inherited parent holds the folder when this
project has its own override at the parent's path.

`--flat` keeps the folder where it would be without a parent: the top of the
work or taxonomy store, or, for a capability, the path read as without
`--parent`, starting with its organising folder, a folder that only groups
objects. The `parent` field is written all the same; it, not the folder, is what
makes the object a child. `--flat` without `--parent` is a usage error (exit
code 2).

When the parent is not this project's own, because it is inherited (with no
override here) or belongs to another project, its folder cannot hold the new
one: the command behaves as
with `--flat` and a `not nested:` line on stderr says so. A capability's path
is then read as given, so it must name its organising folder. The
[work guide](work.md#creating-an-item) describes nested items.

## Scope

The **scope** of a command is which projects it covers. A project can have
parents, the projects it inherits taxonomy, capabilities and settings from, and
children, the projects that name it as a parent (the
[related projects guide](multi-repo.md#project-family) describes them). Eight
commands can cover more than the active project: `tcw work list`,
`tcw work show`, `tcw taxonomy list`, `tcw taxonomy search`,
`tcw taxonomy show`, `tcw capabilities list`, `tcw capabilities search` and
`tcw capabilities show`. Each takes two options.

### Choosing a scope: `--scope`

**`--scope`** says which projects to cover, and is one of four values:

- `own`, the default: this project's own objects only;
- `up`: this project and its ancestors, its parents and their parents;
- `down`: this project and its descendants, its children and their children;
- `all`: both.

A scope never covers a sibling, a project that shares a parent with this one
but is neither its ancestor nor its descendant. So `tcw work list --scope down`
run in `core` lists the items of `core` and of every project below it.

Under `own`, an object this project inherits from a parent and does not override
is not listed; `tcw capabilities show billing/charge` in `app`, whose parent
`core` has that capability, answers
`no such capability: 'billing/charge'; 'app' inherits core.capabilities/billing/charge there: add --scope up, or name it by that full identifier`
(exit code 4). Where several covered projects have an object at the same path, a
listing shows it once, as the active project sees it, or, when that project has
nothing there, as the covered project whose object the others override. Its row
in `--json` says what each project makes of it (the `statuses` and
`overridden-by` [keys](#object-keys)). In `shop`, a project of
[the complex example](../../examples/complex/README.md), once its child
`shop-mobile` sets its own status for `checkout/pay`,
`tcw capabilities show checkout/pay --scope down` prints the following. The
first command writes a file, so run these in a copy of the example
([how the samples were run](../../examples/README.md#samples-in-the-guides)):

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

### Keeping one covered project: `--project`

**`--project <id>`** keeps only one covered project's own objects, such as
`tcw capabilities list --scope down --project app`. Its results are never
grouped: each row is that project's own object as that project sees it, and
carries no `statuses` and no `overridden-by`. The ID must be one the scope
covers. Any other is refused with exit code 2, or with exit code 1 when no
project has that ID, as everywhere an unknown project is named. The message
names what the scope does cover and then ends in one of three ways:

- `; --scope <wider scope> covers it`, when a wider scope would;
- `; no project with ID '<id>' is known or found near this one; check the spelling`,
  when no project has that ID;
- `; it is neither an ancestor nor a descendant of '<this project>'`, when it
  is a project TCW knows but no scope reaches, such as a sibling.

For example, `tcw work list --project core`, run in `app`, whose parent is
`core`, exits 2 with this line after the command's name:
`--project core: 'core' is not covered by --scope own in 'app', which covers app; --scope up covers it`.

### Unavailable Projects

A covered project that cannot be read, because it is
[not on this machine](multi-repo.md#missing-projects) or its files cannot be
read, is **unavailable**. It has one of two outcomes, depending on whether the
command needs that project's content.

- **When it does not, the project is left out.** One warning line on stderr
  says what that leaves out and why, and the command exits 0. A work listing
  is one such command, whichever scope covers the unavailable project, and so is
  any `--scope down` view whose unavailable project is a child. Here, in a copy
  of [the complex example](../../examples/complex/README.md), `shop`'s child
  `shop-mobile` is moved where `shop` cannot find it; `<clone>` stands for the
  folder TCW was cloned into:

    <!-- tcw-example: complex/shop -->

    ```console
    $ mv ../shop-mobile ../libraries/
    $ tcw work list --scope down
    warning: 'shop-mobile' is unavailable, so its work items are not listed: project 'shop-mobile' is not on this machine: no manifest lists it, and no folder next to <clone>/examples/complex/shop or enclosing it declares it; add it to .tcw/tcw-manifest.yaml or .tcw/tcw-manifest.local.yaml
    shop.work/2026-12-10-launch-the-new-storefront
    shop-web.work/2026-12-10-build-the-product-page
    ```

- **When the active project's own terms or capabilities need it, the command
  stops with exit 7** and prints nothing on stdout. Under `--scope up` they
  include what it inherits, so `tcw taxonomy list`, `tcw taxonomy show`,
  `tcw capabilities list` and `tcw capabilities show`, each with `--scope up`,
  exit 7 when a parent that passes down that axis is missing, with a line naming
  the parent, such as
  `tcw capabilities list: 'app' inherits its capabilities from project 'core', which is not on this machine: …`.
  `--scope down` and `--scope all` exit 7 too: they say which objects override
  which and what status each project gives, and without the parent some of that
  would be wrong. `--scope own` still lists what the project itself declares,
  and `--scope down --project <id>` those of a project below it, each with a
  warning.

The words after "so" say what was left out. A listing or search says "its
taxonomy entries are not listed" or "its capabilities are not listed";
`tcw taxonomy show` says "its taxonomy entries are not included",
`tcw capabilities show` "its status is not shown", and `tcw work show` "its
items are not counted in children and blocks"; `tcw work list --project <id>`
says the same of a covered project it does not keep, which it reads only for
those counts.

Under the default scope, `tcw work show` of an item of a project that has
children prints a note on standard error, since an epic's parts are often in
them: `note: blocks and children count only the items of 'core'; --scope down
adds its child projects: app, site`. The children's items are not read to say it.

The active project is different. When something it inherits cannot be read, such
as a parent's capabilities, a listing under the default `--scope own` shows only
its own declarations with a warning (and marks them `partial`; see
[Object Keys](#object-keys)); under `--scope up`, `down` or `all` it stops with
exit code 7, as does a command that needs an inherited setting. A covered
project that `--project` keeps is listed and shown in the same way when
something _it_ inherits cannot be read: its own declarations, marked `partial`,
with a warning.

## Output Contract

The **output contract** is what every `tcw` command promises whoever runs it, a
person or a script: its result alone on standard output, everything said to a
person on standard error, one versioned shape for `--json`, and one set of exit
codes.

### Standard Output

A program has two output streams: **standard output** (stdout), which a script
reads or a pipe passes on, and **standard error** (stderr), which a terminal
shows to a person. `tcw` puts only the command's result on stdout, so that
`$(tcw …)` in a script captures exactly that and nothing else.

The result is one name per line, where a command has names to give: a work
item's, taxonomy entry's or capability's full identifier (see
[Naming an object](#naming-an-object)), a Jira ticket key, or a project ID.
More detail is available only through `--json`, on the commands that offer
it.

| Command                                                                                        | Standard output                                                                       |
| ---------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------- |
| `tcw work new`                                                                                 | the new item's full identifier; a ticket key when TCW stopped after creating a ticket |
| `tcw work list`                                                                                | one full identifier per line                                                          |
| `tcw work show`                                                                                | the item's properties, its request and its comments, newest first                     |
| `tcw work path`                                                                                | one path; with `--list`, one for each file the item has                               |
| `tcw work advance`, `tcw work discard`                                                         | the stage the item is at after the move; with `--dry-run`, the stage it would move to |
| `tcw work rename`, `tcw work move`                                                             | one `<old full id> -> <new full id>` line per identifier it changed, the item first   |
| `tcw work stage prompt`, and `procedure` of `tcw work`, `tcw taxonomy` and `tcw capabilities`  | the composed instructions                                                             |
| `tcw work choice`                                                                              | the question, the items, the options, and the rules for asking                        |
| `tcw work lifecycle`                                                                           | every stage, its kind, whether it is turned on, and its bindings                      |
| `tcw work docs`                                                                                | the project's documentation entries                                                   |
| `tcw work tags list`                                                                           | one tag per line                                                                      |
| `tcw work tickets list`                                                                        | one Jira ticket key per line                                                          |
| `tcw work tickets adopt`                                                                       | the new item's full identifier                                                        |
| `tcw taxonomy list`, `tcw capabilities list`, and their `search`                               | one full identifier per line                                                          |
| `tcw taxonomy add`, `tcw capabilities add`                                                     | the new object's full identifier                                                      |
| `tcw taxonomy show`, `tcw capabilities show`                                                   | the object: its fields, then its description or body                                  |
| `tcw taxonomy rename`, `tcw taxonomy move`, `tcw capabilities rename`, `tcw capabilities move` | one `<old full id> -> <new full id>` line per identifier it changed, the object first |
| `tcw taxonomy path`, `tcw capabilities path`                                                   | the store's folder                                                                    |
| `tcw capabilities drift`                                                                       | one finding per line, `<kind>: <path>: <message>`; nothing when there is none         |
| `tcw validate`                                                                                 | one finding per line, `<severity>: <where>: <message>`; nothing when there is none    |
| `tcw project list`                                                                             | one project ID per line, this project first                                           |
| `tcw project info`                                                                             | one fact about the project per line                                                   |
| `tcw project path`                                                                             | the project's root folder, the one holding its `.tcw/` folder                         |
| `tcw project config`                                                                           | the configuration in effect, as YAML                                                  |
| `tcw serve`                                                                                    | the address the web app is served at                                                  |

Every other command, such as `tcw work edit`, `tcw work comment`,
`tcw capabilities set`, `tcw project new`, `tcw project provision` and
`tcw migrate`, prints nothing on stdout.

Three of these deserve a note. `tcw work tickets list` prints only keys; each
ticket's key, summary, status, creation time, reporter, web address and
description are in `--json`.
`tcw validate --remote` prints findings only, never a list of what passed, and
a check it could not make, such as a move between two stages it had no ticket
to try, is itself a [finding](linking-and-validation.md#findings).
A listing stays one full identifier per line whatever `--scope` covers; which
project each object belongs to is in the identifier itself.

### Printing fewer rows: `--limit`

`tcw work list`, `tcw work tickets list`, and the `list` and `search` of
`tcw taxonomy` and `tcw capabilities` take `--limit <n>`. It prints the first
`n` rows of each project the command covers. In a terminal, a line above each
project's rows says how many there are:

```text
$ tcw work list --limit 2

Showing 2 of 8 unfinished work items in bookshelf

bookshelf.work/2026-12-10-email-a-reminder-before-a-loan-is-due
bookshelf.work/2026-12-10-fix-renewals-counting-the-wrong-day
```

Where the output goes anywhere else, such as a pipe, a file or `$(…)`, it holds
the identifiers alone, and nothing more says that rows were left out; the GitHub CLI
`gh` does the same. A script or an agent that gives `--limit` should not take
the rows for the whole list. `--limit 0` prints no rows and `--limit -1` every
row. With `--limit`, the rows of one project are printed together. `--json`
holds the same rows. Without the option every row is printed, with no line above
them.

### Standard Error

Narration goes to stderr: progress, warnings (lines starting `warning:`),
notes (lines starting `note:`), and errors. Every file a command writes or
removes is named there, one line each, as `wrote <path>`, `removed <path>` or
`created <folder>/`, with the path relative to the current folder when it is
inside it. A script that wants to know which files changed reads stderr; a
script that wants the result reads stdout.

A failure is reported as one line that starts with the command's name, such as
`tcw work show: no work item app.work/2026-10-24-nope`, followed by the
[exit code](#exit-codes). A usage error found while reading the command line,
such as a missing argument or an argument the command does not take, prints the
command's usage summary first, then the line `<command>: error: <message>`, and
exits with code 2. When a command fails after it had already created something,
such as a Jira ticket made before a later step failed, the name of what it
created is still printed on stdout, exactly as success would print it, so the
caller knows it exists.

### Exit Codes

Every command exits with one of these codes:

| Code | Meaning                                                                                                                        | Examples                                                                                                                                                                                                                                                                                                                                                                                  |
| ---- | ------------------------------------------------------------------------------------------------------------------------------ | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| 0    | Success.                                                                                                                       | The command did what it was asked; `tcw validate` found no errors (it may still have printed warnings), or, with `--allow dangling-links`, none but links to something that does not exist; a covered project that could not be read was left out with a warning.                                                                                                                         |
| 1    | An error: TCW, the backend, or something it was told to read failed, such as a configuration problem or an unknown project ID. | `.tcw/tcw-config.yaml` has a problem every command refuses on; the folder holds a 3.x project, which every command refuses and asks to be moved over with `tcw migrate`; a full identifier names a project ID nothing here knows; a file could not be written; `tcw validate` found an error; no identity is configured for `--mine` or `--assign-me`.                                    |
| 2    | A usage error: the command was asked for something that cannot be asked.                                                       | An unknown command, stage or option; `--force` without `--reason`; a malformed name; a `--project` the scope does not cover; a `-C` folder that does not exist. Nothing was read or changed.                                                                                                                                                                                              |
| 3    | Refused: a legal request that a rule or a check turned down. Nothing changed.                                                  | A failing `pre` hook (a command a stage runs before an item moves into it) or a failing built-in check of a move (a gate, in [the work guide](work.md#built-in-gates)); a move that skips a stage without `--force`; a name already taken; removing an object another one depends on; changing an object that belongs to another project, whether or not that project is on this machine. |
| 4    | Not found.                                                                                                                     | No such item, taxonomy entry, capability, tag or ticket; a ticket key no item carries.                                                                                                                                                                                                                                                                                                    |
| 5    | Unreachable.                                                                                                                   | Jira could not be reached; a command had to read a project that is not on this machine, named by a full identifier or a `tcw -C` address (the message says where TCW looked, and how to fetch it when a manifest entry gives its repository).                                                                                                                                             |
| 6    | The item moved, but something after the move failed.                                                                           | A `post` hook failed; the comment that says why the item moved could not be written. The move stands.                                                                                                                                                                                                                                                                                     |
| 7    | Something this project inherits is not available here.                                                                         | A parent it inherits from is not on this machine, or that parent's own parent links could not be read, and the command needs what it passes down, such as `tcw project config` reading an inherited setting.                                                                                                                                                                              |
| 130  | Interrupted: the command was stopped by Ctrl-C (SIGINT).                                                                       | Ctrl-C pressed while a command waits on piped input or on a hook, or while `tcw serve` is serving. Standard error says `<command>: interrupted`, with no Python traceback. The process ends by SIGINT, as an interrupted program normally does, so a shell shows exit status 130 and a shell loop around it stops. What the command had already written stays.                            |

A request about another project's work item shows how the codes fit together.
Run in `app`, `tcw work show core.work/2026-10-24-shared-epic` prints the item
and exits 0 when `core` is on this machine, exits 5 when it is not, and exits 1
when no project with the ID `core` is known at all.
`tcw work edit core.work/2026-10-24-shared-epic --priority high` is refused with
exit code 3 in every case, because a command changes only the project it runs
as; where `core` is on this machine, the message names the folder to give
`tcw -C` to make the change there, and a new item for `core` is made the same
way, with `tcw -C <folder> work new`. A TCW 3.x project could file an item into
another project from its own folder; the
[migration guide](../upgrading/migration-guide-3.X-to-4.0.0.md) says what
replaces that in 4.0.

### JSON Output: `--json`

**`--json`** prints exactly one JSON object whose first key is `"schema": 2`,
the version of its shape, which is the same for every JSON document TCW
prints. `tcw work list --json`
holds the items under `items`, `tcw work show --json` holds `item`, `request`,
`comments` and `documents`, `tcw work path <item> --list --json` holds
`documents`, `tcw work choice <choice> --json` holds `items` and `options`,
`tcw capabilities list --json` holds `capabilities`, and
`tcw taxonomy list --json` holds `terms`; each command's `--help` names its
keys.

#### Object Keys

What `--json` prints for one object, a row of a listing or the object of a
`show`, starts with two keys:

- `full-id`, the object's full identifier;
- `owner`, the ID of the project it belongs to.

A term or a capability then carries `parent` (the full identifier of its parent
object, or `null`) and `overrides` (the full identifier of the inherited object
it [overrides](taxonomy-and-capabilities.md#overrides), or `null`). A term also
carries `labels`, `{}` when it has none, and the terms it links to, as two lists of
full identifiers: `vocabulary`, the terms that a Feature is about, and `relatesTo`,
the terms related to it. A work item carries `parent`,
`blocked-by`, `blocks` and `children` as full identifiers, `path`, the item's
folder on this machine, and `key`, its ticket key when the project keeps its
items in Jira, else `null`. Five keys appear only where they apply:

- **`projects`**, at the top level, when `--scope` is not `own`: every covered
  project in order, with its `relation` to this one (`current`, `ancestor`,
  `descendant`), and `unavailable` with the reason for each that could not be
  read;
- **`statuses`**, on a capability that more than one covered project sees: one
  item per project, with the status it gives, whether it `inherited` that
  status, and the `full-id` of the object the status comes from;
- **`overridden-by`**, on an object that covered projects below override with
  their own: the full identifiers of those objects;
- **`labels-by-project`**, on a term under `--scope down` or `all` whose row
  holds more than one project's version of it: one item per project, with its
  `project`, `full-id` and `labels` as that project sees them;
- **`partial`**, set to `true` in place of `overrides`, on an object of this
  project, or of the one `--project` keeps, read from its own declaration alone
  because what it inherits could not be read, so whether it overrides anything is
  not known. It has nothing to do with the capability status `Partial`, which
  can appear in the same row.

In text output, a plain `list` prints an override's full identifier like any
other, with no mark that it is an override. `show` says so, in its `overrides:`
line, and, under `--scope down` or `all`, names the objects that override this
one in its `overridden by:` line.

`tcw work show` prints the display names of the assignee and of each comment's
author. In a project that keeps its work items in Jira, `--json` carries their
Jira account IDs instead, which do not change when a person changes their name. A
comment there also has `author-name`, the display name, or `null` when Jira
gives none.

#### Listing Several Projects

`tcw capabilities list --scope down --json`, run in `shop` of
[the complex example](../../examples/complex/README.md), whose children are
`shop-web` (which sets no status of its own) and `shop-mobile` (which does,
in the first command), with `--namespace checkout` to keep the listing short:

<!-- tcw-example: complex/shop -->

```console
$ tcw -C ../shop-mobile capabilities set checkout/pay --status Partial --field "Gaps=Gift cards are not taken yet"
wrote docs/capabilities/checkout/pay/tcw-capability.yaml
$ tcw capabilities list --scope down --namespace checkout --json
{
  "schema": 2,
  "capabilities": [
    {
      "full-id": "shop.capabilities/checkout/pay",
      "owner": "shop",
      "parent": null,
      "overrides": "payments.capabilities/checkout/pay",
      "name": "Pay at checkout",
      "status": "Supported",
      "statuses": [
        {
          "project": "shop",
          "status": "Supported",
          "inherited": false,
          "full-id": "shop.capabilities/checkout/pay"
        },
        {
          "project": "shop-web",
          "status": "Supported",
          "inherited": true,
          "full-id": "shop.capabilities/checkout/pay"
        },
        {
          "project": "shop-mobile",
          "status": "Partial",
          "inherited": false,
          "full-id": "shop-mobile.capabilities/checkout/pay"
        }
      ],
      "overridden-by": [
        "shop-mobile.capabilities/checkout/pay"
      ]
    }
  ],
  "projects": [
    {
      "id": "shop",
      "relation": "current"
    },
    {
      "id": "shop-web",
      "relation": "descendant"
    },
    {
      "id": "shop-mobile",
      "relation": "descendant"
    }
  ]
}
```

#### Listing One Covered Project

The same command with `--project shop-mobile`, in
[the complex example](../../examples/complex/README.md), lists `shop-mobile`'s own
capability alone, with no `statuses` and no `overridden-by`:

<!-- tcw-example: complex/shop -->

```console
$ tcw -C ../shop-mobile capabilities set checkout/pay --status Partial --field "Gaps=Gift cards are not taken yet"
wrote docs/capabilities/checkout/pay/tcw-capability.yaml
$ tcw capabilities list --scope down --namespace checkout --project shop-mobile --json
{
  "schema": 2,
  "capabilities": [
    {
      "full-id": "shop-mobile.capabilities/checkout/pay",
      "owner": "shop-mobile",
      "parent": null,
      "overrides": "shop.capabilities/checkout/pay",
      "name": "Pay at checkout",
      "status": "Partial"
    }
  ],
  "projects": [
    {
      "id": "shop",
      "relation": "current"
    },
    {
      "id": "shop-web",
      "relation": "descendant"
    },
    {
      "id": "shop-mobile",
      "relation": "descendant"
    }
  ]
}
```

#### Listing with a Missing Parent

And `tcw capabilities list --json` in `recipes-mobile`, of
[the simple-inheritance example](../../examples/simple-inheritance/README.md),
when its parent `recipes` is not on this machine (moved away in a copy) gives
each of `recipes-mobile`'s capabilities from its own declaration alone:

<!-- tcw-example: simple-inheritance/recipes-mobile -->

```console
$ mkdir ../elsewhere
$ mv ../recipes ../elsewhere/
$ tcw capabilities list --json
warning: 'recipes-mobile' inherits its capabilities from project 'recipes', which is not on this machine: no manifest lists it, and no folder next to <clone>/examples/simple-inheritance/recipes-mobile or enclosing it declares it; add it to .tcw/tcw-manifest.yaml or .tcw/tcw-manifest.local.yaml; showing only the declarations of project 'recipes-mobile' itself
{
  "schema": 2,
  "capabilities": [
    {
      "full-id": "recipes-mobile.capabilities/mobile/cook-offline",
      "owner": "recipes-mobile",
      "parent": null,
      "partial": true,
      "name": "Cook offline",
      "status": "Supported"
    },
    {
      "full-id": "recipes-mobile.capabilities/recipes/add-a-recipe",
      "owner": "recipes-mobile",
      "parent": null,
      "partial": true,
      "name": "Add A Recipe",
      "status": "Partial"
    },
    {
      "full-id": "recipes-mobile.capabilities/recipes/view-a-recipe",
      "owner": "recipes-mobile",
      "parent": null,
      "partial": true,
      "name": "View A Recipe",
      "status": null
    }
  ]
}
```

## Calling `tcw` from a script

Capture a new item's full identifier and keep working on it:

```sh
ITEM=$(tcw work new "Refund a payment" --priority high < request.md) || exit 1
tcw work edit "$ITEM" --tag billing
tcw work path "$ITEM" spec
```

Act on how a move went:

```sh
tcw work advance "$ITEM"
case $? in
    0) echo "moved" ;;
    3) echo "refused; the reason is on stderr above" ;;
    6) echo "moved, but a post hook failed; see stderr" ;;
    *) echo "failed" ; exit 1 ;;
esac
```
