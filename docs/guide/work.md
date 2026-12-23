# The Work component

A **work item** is one change to a project: to what its users can do, to its
machinery, or to the project itself. This guide explains what an item is,
the stages it moves through, the files it keeps, and the commands that create
and move it. It covers both backends, the **filesystem** backend, where
everything about an item is a file in your repository, and the **Jira**
backend, where Jira keeps what people outside engineering read and change; the
[Jira guide](jira.md) covers that side in depth.

See also [the command line](cli.md) for what every command prints and the exit
codes, [Configuration](configuration.md) for changing how stages behave, and
[Related projects](multi-repo.md) for parent links and other projects' items.

## Contents

- [What a work item is](#what-a-work-item-is)
- [The stages](#the-stages)
- [The item folder](#the-item-folder)
    - [Stage documents and rounds](#stage-documents-and-rounds)
    - [Verdicts, `judges`, and when a verdict is stale](#verdicts-judges-and-when-a-verdict-is-stale)
    - [Who records the qa verdict](#who-records-the-qa-verdict)
    - [Handoffs](#handoffs)
    - [Comments](#comments)
    - [`capabilities.yaml`: the records an item changes](#capabilitiesyaml-the-records-an-item-changes)
- [Moving an item](#moving-an-item)
    - [The next stage](#the-next-stage)
    - [`--to`: a stage of your choosing](#--to-a-stage-of-your-choosing)
    - [`--force` and `--reason`](#--force-and---reason)
    - [`--dry-run`](#--dry-run)
    - [Discarding, and reopening a finished item](#discarding-and-reopening-a-finished-item)
    - [Built-in gates](#built-in-gates)
    - [After the move: `post` hooks, and exit code 6](#after-the-move-post-hooks-and-exit-code-6)
- [Inbox items and tickets without an item](#inbox-items-and-tickets-without-an-item)
- [Creating and changing items](#creating-and-changing-items)
    - [Moving and renaming](#moving-and-renaming)
    - [Comments and tags](#comments-and-tags)
    - [Another project's items](#another-projects-items)
- [References, and what `tcw validate` reports](#references-and-what-tcw-validate-reports)
- [Stage instructions and procedures](#stage-instructions-and-procedures)
- [TCW never changes git state](#tcw-never-changes-git-state)
- [Commands](#commands)

## What a work item is

An item is a **folder in the work store** (the folder `tcw work path` prints,
`docs/work/` unless the project says otherwise) holding the file
`tcw-work-item.yaml`. The folder may sit at the top of the work store, inside
another item's folder (a **nested** item), or inside an **organising folder**,
a plain folder that holds items and is not one itself. An item's stage is a
property recorded about it, not where its folder sits: moving an item from one
stage to the next never moves its folder. The folder moves only when you ask,
with `tcw work move` or `tcw work rename` ([below](#creating-and-changing-items)).
TCW never deletes an item's folder either; an item that is abandoned is moved
to the `discarded` stage and kept.

The folder's name is made from the item's title:

- filesystem backend: the creation date, then the title's words,
  `2026-10-15-refund-a-payment`;
- Jira backend: the ticket's key, then the title's words,
  `TCW-42-refund-a-payment`.

An item's **full identifier** is its name everywhere: the project's ID,
`.work/`, and the item's **id-path**, which is its folder's path in the work
store, such as `demo.work/2026-10-15-refund-a-payment`, or
`demo.work/2026-10-01-payments/2026-10-15-refund-a-payment` for an item nested
in another's folder. Every command prints full identifiers. Inside the
project, the id-path alone is enough; in Jira mode, so is the ticket key. A
command's `--help` calls this argument `slug`, a nickname for the full
identifier, and this guide writes it `<item>`. Every form a command accepts is
in [the command line](cli.md), and full identifiers in other projects in
[Linking and validation](linking-and-validation.md).

Every item has the same **properties**, in either backend:

| Property           | Values                                                     |
| ------------------ | ---------------------------------------------------------- |
| title              | any text                                                   |
| stage              | one of the stages below                                    |
| priority           | `highest`, `high`, `medium` (the default), `low`, `lowest` |
| effort, complexity | `low`, `medium`, `high`, `very-high`, or empty             |
| tags               | tags registered for the project (`tcw work tags list`)     |
| assignee           | who is working on it, or empty                             |
| parent             | the item it belongs under, or empty                        |
| blocked-by         | items that must finish first                               |

`blocks` and `children` are not stored; `tcw work show` works them out from
the other items' `blocked-by` and `parent`. It counts this project's own items
unless `--scope` says otherwise; in a project with child projects it says so on
standard error, naming them.

Where the properties live depends on the backend:

- **Filesystem:** in `tcw-work-item.yaml` in the item's folder, a short YAML
  file you can read and edit like any other. Its first line names the TCW
  version that wrote it, `tcw-version: 4.0.0`.
- **Jira:** on the item's ticket: its summary, status, priority, labels,
  assignee, parent and "blocks" links, and, when the project names them, custom
  fields for effort and complexity. The folder's `tcw-work-item.yaml` holds
  only the version line, the ticket's key, and any parent or blocker Jira
  cannot link ([the Jira guide](jira.md) describes those).

Two things happen only in Jira mode, because a backend reports honestly what it
cannot map. An item's **priority can be empty** when the Jira project has no
priority field. And a parent or blocking ticket that has **no item** of its
own is not dropped: `tcw work show` lists its key as `untracked`.

## The stages

Every item moves through the same table of stages. `tcw work lifecycle`
prints it for your project, with which stages are turned on and what each one
runs.

| Stage        | Kind     | Writes                                   | Can be turned off |
| ------------ | -------- | ---------------------------------------- | ----------------- |
| `inbox`      | flow     | nothing                                  | no                |
| `request`    | flow     | one document, `request/request.md`       | no                |
| `spec`       | flow     | one document, `spec/spec.md`             | yes               |
| `plan`       | flow     | one document, `plan/plan.md`             | yes               |
| `implement`  | flow     | numbered rounds, `implement/round-N.md`  | no                |
| `review`     | flow     | numbered rounds, each with a verdict     | yes               |
| `qa`         | flow     | numbered rounds, each with a verdict     | yes               |
| `completed`  | terminal | nothing                                  | no                |
| `discarded`  | terminal | nothing                                  | no                |
| `postmortem` | side     | one document, `postmortem/postmortem.md` | yes               |

What each stage is for:

- `inbox`: a raw request waits to be taken on.
- `request`: what is asked for, and why.
- `spec`: what to build, with acceptance criteria.
- `plan`: how to build it, as ordered tasks.
- `implement`: build it, and change the records.
- `review`: check the change against the spec and plan.
- `qa`: check the product's behavior against the request.
- `completed`: finished work.
- `discarded`: abandoned work, with the reason.
- `postmortem`: for a finished item, which stage could first have caught a
  problem.

The columns mean:

- **Kind.** A **flow** stage is on the path an item takes from the inbox to the
  end, in the order of the table. A **terminal** stage is where an item ends:
  `completed` for finished work, `discarded` for abandoned work. The **side**
  stage, `postmortem`, is worked on alongside a finished item but never moved
  into; you write its document when a finished item is worth learning from.
- **Writes.** A **document** stage keeps one document, revised in place. A
  **rounds** stage keeps a new numbered file for each attempt, `round-1.md`,
  `round-2.md` and so on, so earlier attempts stay readable. `review` and
  `qa` rounds each carry a **verdict**, accepted or rejected (see below).
- **Can be turned off.** A project turns optional stages off in
  `.tcw/tcw-config.yaml`
  ([`work.stages.*.enabled`](../../skills/configure/references/work.md#workstagesenabled));
  items then move straight past them. Every optional stage is on unless the
  project turns it off.

`completed` has a built-in check, the completion gate, and the stage after
`implement` has another, the records gate; both are described under
[Built-in gates](#built-in-gates). A rejected verdict in `review` or `qa`
sends the item back to `implement`.

## The item folder

```
docs/work/2026-10-01-payments/
├── tcw-work-item.yaml              the parent item's properties
└── 2026-10-15-refund-a-payment/    a child item, nested in its parent's folder
    ├── tcw-work-item.yaml          the item's properties (filesystem mode)
    ├── capabilities.yaml           the product records this item changes
    ├── capabilities-start.yaml     what those records were at the start (written by TCW)
    ├── comments/                   comments, one file each (filesystem mode)
    │   └── 20261015T190634Z.md
    ├── request/request.md          what the item asks for (filesystem mode)
    ├── spec/spec.md
    ├── plan/plan.md
    ├── implement/
    │   ├── round-1.md
    │   └── handoff-20261016T091500Z.md
    ├── review/round-1.md
    └── resources/                  anything else: designs, notes, images
        └── design.md
```

An item's folder holds a fixed set of things, and nothing else:

- its files, `tcw-work-item.yaml`, `capabilities.yaml` and
  `capabilities-start.yaml`;
- `comments/` and one folder per stage, named after the stage;
- the folders of the items nested in it, each holding its own
  `tcw-work-item.yaml`;
- one `resources/` folder for everything else.

`tcw validate` reports anything else as an error, with what to do:

```
error: docs/work/2026-10-15-refund-a-payment/design.md: is not one of demo.work/2026-10-15-refund-a-payment's files; move it into resources/
error: docs/work/2026-10-15-refund-a-payment/notes: is not a child object of demo.work/2026-10-15-refund-a-payment: it has no tcw-work-item.yaml; give it one, or move it into resources/
```

So a document that belongs to no stage, such as a long design too big for the
item's request or its ticket, goes in `resources/`. TCW does not look inside
`resources/`. The names `resources`, `comments` and the stage names, in any
letter case, are kept for these folders: `tcw work move` refuses one as an
organising folder's name with exit code 2 (`'Resources' in Resources is a
reserved name`). An organising folder that holds no item is reported as a
warning, `holds no TCW object`. The store's root and each organising folder
may hold a `README.md` describing the items in it, spelled exactly so, with no
finding; any other file directly in either is reported as a warning,
`is not part of any object`.

### Stage documents and rounds

A stage's files sit in a folder named after the stage. `tcw work path` prints
where a file goes, so nobody has to assemble a path by hand:

```sh
tcw work path <item>                      # the item's folder
tcw work path <item> spec                 # spec/spec.md
tcw work path <item> implement --next     # the next implement round to write
tcw work path <item> implement --handoff  # a new handoff file for implement
tcw work path <item> --list               # every file the item has, one per line
```

### Verdicts, `judges`, and when a verdict is stale

A `review` or `qa` round records its verdict in **front matter**, a short block
of YAML between two `---` lines at the top of the file:

```markdown
---
verdict: accepted
judges: 2
---

The refund path works; tests in tests/test_refund.py pass.
```

- `verdict` is `accepted` or `rejected`.
- `judges` is the number of the `implement` round the verdict is about.

The **current verdict** of a stage is read from its latest round. It is
`stale` when that round judged an older implementation round than the latest
one: the work changed after the verdict was written. Only an `accepted`
verdict about the latest implementation lets an item go forward. A round with
no usable front matter counts as `invalid`, and a stage with no rounds yet as
`none`.

### Who records the qa verdict

In filesystem mode, by default, the agent working the `qa` stage judges the
result against the request and writes `qa/round-N.md` itself. A project that
wants a person to decide says so in its own
[`prompt` binding](../../skills/configure/references/work.md#workstagesprompt)
for `qa`. The agent then runs the checks, shows the person the evidence, asks
for accepted or rejected with a reason, and writes the round recording that
decision, with `decided-by: <name>` in its front matter beside `verdict` and
`judges`.

In Jira mode, qa happens on the ticket: a person accepts or rejects, by moving
it or by telling the agent, which then moves it with the person's reason, and
no round file is written. The [Jira guide](jira.md) describes it.

### Handoffs

A **handoff** is a note for whoever works on the stage next: what was done,
what is left, what to check first. It is a file named with the time it was
written, `<stage>/handoff-<time>.md`, at the path
`tcw work path <item> <stage> --handoff` prints. The newest one is read when
the work resumes. In Jira mode, the `request` and `qa` stages are kept in Jira
and have no folder, so a handoff for them is a comment on the ticket whose
first line is `Handoff`.

### Comments

A comment is a short dated note on the item: a question, a decision, the
reason for a move. `tcw work comment <item>` adds one, reading its text from
standard input, and `tcw work show <item>` prints them all, newest first.
Filesystem mode keeps each in `comments/<time>.md`; Jira mode keeps them as
the ticket's comments.

### `capabilities.yaml`: the records an item changes

An item that changes the product says so in `capabilities.yaml` at the root of
its folder, naming the capabilities and taxonomy terms it adds, changes or
removes, each by its full identifier (the name that says which project owns
it, described in [the linking guide](linking-and-validation.md)):

```yaml
new: [app.capabilities/billing/refund-a-payment]
changed: [app.capabilities/billing/view-a-payment]
removed: []
taxonomy:
    new: [app.taxonomy/refund]
```

The records themselves are changed during `implement`, in the same change as
the code. The records gate checks them when the item moves past
`implement`. How the chain runs from a request to the records is in
[Taxonomy and Capabilities](taxonomy-and-capabilities.md).

When an item with a `capabilities.yaml` first moves into `implement`, TCW
writes `capabilities-start.yaml` beside it: what each record listed as
`changed` was at that moment, as a short code made from its content. The
records gate compares the records with it. Only TCW writes this file. Commit
it with the item's folder, and do not edit it. An item that goes back from
`implement` or a later stage, or is discarded there, and has neither this file
nor an implementation round gets an empty one, also when it has no
`capabilities.yaml`: it says that the start has
passed, so that a record edited in the meantime is never taken for the start.

## Moving an item

Only one command changes an item's stage, `tcw work advance` (and
`tcw work discard`, which is a shorthand for it). It decides the target,
checks the rules, runs the target stage's checks, moves the item, and runs
what the target stage runs afterwards. On success it prints the item's new
stage. When that stage has instructions, it also writes one line to standard
error naming the command that loads them, `tcw work stage prompt <stage>
<item>` (where the TCW plugin is installed, the `stage-prompt` skill), so the
next stage is not started without its text.

### The next stage

A bare `tcw work advance <item>` moves the item to the next stage that is
turned on. From `review` or `qa`, the next stage depends on the current
verdict: accepted goes forward, rejected goes back to `implement`, and anything
else (`none`, `invalid`, `stale`) is refused with a message saying which round
to write.

### `--to`: a stage of your choosing

`tcw work advance <item> --to <stage>` names the target. Going back to an
earlier stage needs no `--force`, though the target stage's checks still run.
Going forward past a stage that is turned on is a **skip**, and needs
`--force` with a `--reason`. Moving forward out of `review` or `qa` without an
accepted verdict needs them too. Some moves need a `--reason` whatever their
direction: reopening an item that is `completed` or `discarded`, and, in a
Jira-mode project, leaving `qa`, whose verdict Jira keeps.

### `--force` and `--reason`

`--force` moves the item even when a check refuses; it requires `--reason`
saying why. Every check still runs, and what failed is recorded. Whenever a
move carries a reason, TCW records a **trace comment** on the item saying where
it moved from and to, whether it was forced, the reason, and any check it was
forced past. In a copy of `bookshelf`, of [the unary example](../../examples/unary/README.md)
([how the samples were run](../../examples/README.md#samples-in-the-guides)), the comment is the last part of what `tcw work show` prints;
`<clone>` stands for the folder TCW was cloned into:

<!-- tcw-example: unary/bookshelf -->

```console
$ tcw work advance 2026-12-10-show-a-book-s-shelf-on-its-page --to completed --force --reason "agreed at the volunteers' meeting"
wrote docs/work/2026-12-10-show-a-book-s-shelf-on-its-page/tcw-work-item.yaml
wrote docs/work/2026-12-10-show-a-book-s-shelf-on-its-page/comments/20261211T183129Z.md
forced past: completion gate: review: the current verdict is none; it must be accepted for the latest implementation (write <clone>/examples/unary/bookshelf/docs/work/2026-12-10-show-a-book-s-shelf-on-its-page/review/round-1.md); qa: the current verdict is none; it must be accepted for the latest implementation (write <clone>/examples/unary/bookshelf/docs/work/2026-12-10-show-a-book-s-shelf-on-its-page/qa/round-1.md)
completed
$ tcw work show 2026-12-10-show-a-book-s-shelf-on-its-page
full-id: bookshelf.work/2026-12-10-show-a-book-s-shelf-on-its-page
owner: bookshelf
title: Show a book's shelf on its page
stage: completed
created: 2026-12-10
priority: medium
effort:
complexity:
tags: feature
assignee:
parent:
blocked-by:
blocks:
children:
path: <clone>/examples/unary/bookshelf/docs/work/2026-12-10-show-a-book-s-shelf-on-its-page

request:
  A book's page should say which shelf it is on, so a member can walk straight to it.

comments:
- 2026-12-11T18:31:29Z
  Moved from plan to completed (forced).
  Reason: agreed at the volunteers' meeting
  Gate failures overridden:
  - completion gate: review: the current verdict is none; it must be accepted for the latest implementation (write <clone>/examples/unary/bookshelf/docs/work/2026-12-10-show-a-book-s-shelf-on-its-page/review/round-1.md); qa: the current verdict is none; it must be accepted for the latest implementation (write <clone>/examples/unary/bookshelf/docs/work/2026-12-10-show-a-book-s-shelf-on-its-page/qa/round-1.md)
```

### `--dry-run`

`--dry-run` answers whether the move would be allowed and prints the target,
without moving anything. It runs TCW's own checks and the target's `pre`
hooks, so those hooks must be safe to run twice. It answers only for TCW's
checks: in Jira mode, it can say yes to a move that the Jira workflow then does
not offer.

### Discarding, and reopening a finished item

`tcw work discard <item> --reason "<why>"` moves an item to `discarded` from
any stage. A reason is required, and is recorded in the trace comment.

An item at `completed` or `discarded` is **finished**. Reopening it is a move
like any other, with `--to` naming the stage to go back to and a `--reason`.

### Built-in gates

A **gate** is a check that must pass before an item moves into a stage. TCW
has two of its own:

- **The records gate** runs on any move into the stage after `implement`
  (`review`, or whichever stage comes next in your project), whichever stage
  the item comes from, and on a move that goes past that stage from
  `implement` or before, or from `discarded`. It checks the item's
  `capabilities.yaml` against the records: everything declared `new` or
  `changed` exists, a `new` capability's status is not still `Missing`,
  everything declared `removed` is gone, and the same for taxonomy terms. A
  declaration that cannot be checked counts as a failure.

    A record declared `changed` must also differ from what it was when the
    implementation started. When it does not, change the record, or take its
    entry out of `capabilities.yaml` if it was listed by mistake. The check
    reads the checkout the command runs in, so run it where the record was
    changed. It compares the record's own fields, description and attachments;
    other spacing, or a conversion to the other record layout, is no change.

    An entry whose start is not recorded passes, and the move names it as not
    compared: one listed after the implementation started, a record that did not
    exist then or was renamed since, one whose project was not on this machine
    then, and any entry of an item that was moved into `implement` by hand or
    before TCW recorded starts.

    When a record was edited before the item moved into `implement`, the gate
    sees no change, so move on with `--force` and a `--reason` that says so. Two
    ways to get there: an epic moved into `implement` after one of its parts
    changed the record, and an item whose record was edited, which was then taken
    back to an earlier stage by hand (in Jira, by dragging its ticket) before TCW
    had written anything about its start. When the change is committed on a
    branch and the item has not moved yet, move it into `implement` in a checkout
    that does not have the branch's change, and commit the file: the start is
    then the old text.

- **The completion gate** runs on the move into `completed`. Every verdict
  stage TCW can read must have an accepted verdict about the latest
  implementation.

A project adds its own checks as `pre` hooks on the target stage. A failing
gate or `pre` hook refuses the move with exit code 3 and changes nothing.

No built-in gate checks that a stage's document was written: an item can
leave `spec` or `plan` with no `spec.md` or `plan.md`, because those stages
are optional and a project may decide a document is not needed. A project
that wants the check adds a `pre` hook on the next stage that fails when the
document is missing. TCW's own project configuration does this, with a `pre`
hook on `plan` that requires `spec.md` and one on `implement` that requires both.
How to write one is in [Lifecycle Hooks](configuration.md#lifecycle-hooks), and how it runs in
[the configuration reference](../../skills/configure/references/work.md#how-hooks-run).

### After the move: `post` hooks, and exit code 6

Once the item has moved, the target stage's `post` hooks run: commands a
project attaches to a stage, such as notifying a channel or committing the
item's files. A failing `post` hook does not undo the move. `advance` reports
the failure, names the file that declared the hook, and exits with code 6:
**the item moved, but something after the move failed**. A trace comment that
could not be written is reported the same way.

How hooks run, the variables they receive, and their limits are in
[the configuration reference](../../skills/configure/references/work.md#how-hooks-run).

## Inbox items and tickets without an item

**Filesystem mode** keeps raw requests as items at the `inbox` stage, created
with `tcw work new "<title>" --stage inbox`. `tcw work stage prompt inbox`
prints the instructions for sorting them: each one is taken on (moved to
`request` with `tcw work advance`), merged into an item that already covers
it, or discarded with a reason.

**Jira mode** keeps no items at `inbox`. A raw request is a ticket in Jira,
written by anyone, and it becomes an item when it is adopted:
`tcw work tickets list` prints the tickets waiting, and
`tcw work tickets adopt <KEY>` makes one an item at `request`. The
[Jira guide](jira.md) describes both.

## Creating and changing items

In a copy of `bookshelf` ([the unary example](../../examples/unary/README.md)):

<!-- tcw-example: unary/bookshelf -->

```console
$ printf 'A member can renew by replying to the reminder email.\n' | tcw work new "Renew from the reminder email" --priority high --tag feature
created docs/work/2026-12-11-renew-from-the-reminder-email/
wrote docs/work/2026-12-11-renew-from-the-reminder-email/tcw-work-item.yaml
wrote docs/work/2026-12-11-renew-from-the-reminder-email/request/request.md
bookshelf.work/2026-12-11-renew-from-the-reminder-email
$ printf 'Count the days the shelf is closed.\n' | tcw work new "Skip closed days" --parent 2026-12-10-reserve-a-book
created docs/work/2026-12-10-reserve-a-book/2026-12-11-skip-closed-days/
wrote docs/work/2026-12-10-reserve-a-book/2026-12-11-skip-closed-days/tcw-work-item.yaml
wrote docs/work/2026-12-10-reserve-a-book/2026-12-11-skip-closed-days/request/request.md
bookshelf.work/2026-12-10-reserve-a-book/2026-12-11-skip-closed-days
$ tcw work list --stage review --tag feature
bookshelf.work/2026-12-10-search-by-author
$ tcw work show bookshelf.work/2026-12-10-search-by-author
full-id: bookshelf.work/2026-12-10-search-by-author
owner: bookshelf
title: Search by author
stage: review
created: 2026-12-10
priority: medium
effort:
complexity:
tags: feature
assignee:
parent:
blocked-by: bookshelf.work/2026-12-10-reserve-a-book
blocks:
children:
path: <clone>/examples/unary/bookshelf/docs/work/2026-12-10-search-by-author

request:
  Members want to find every book by one author, not only books whose title they know.
$ tcw work edit bookshelf.work/2026-12-10-search-by-author --assignee robin --effort medium
wrote docs/work/2026-12-10-search-by-author/tcw-work-item.yaml
```

- **`tcw work new "<title>"`** creates an item at `request` (or at `inbox` with
  `--stage inbox`, filesystem mode only) and prints its full identifier. Text
  piped on standard input becomes its request. Properties can be set as it is
  created. The new folder is made at the top of the work store, or inside its
  parent's folder when it has one (see "Parents" below).
- **`tcw work list`** prints the full identifiers of unfinished items, and of
  items with no stage the model knows. `--all` adds finished items. `--stage`
  limits it to the stages named, `--parent` to one item's children,
  `--assignee` or `--mine` to one person's items. **`--tag` can be repeated**,
  and an item is listed when it carries **any** of the tags given. In Jira
  mode, tags are the ticket's labels. `--scope` adds the items of related
  projects ([the command line](cli.md) describes it).
  `--sort created`, `priority`, `effort` or `title` orders them, each child
  after its parent; `--order asc` or `desc` chooses the direction.
  `--limit <n>` prints the first ones only. What a terminal then counts as
  unfinished includes the items with no stage the model knows.
- **`tcw work show <item>`** prints everything about one item: its properties,
  its request and its comments, newest first. `--json` prints the same as one
  JSON object, with the item's `documents` too: each file's stage, kind and path,
  and a review's current verdict.
- **`tcw work edit <item>`** changes properties. A flag left out leaves the
  property alone, and an empty value clears it (`--assignee ''`). `--tag` and
  `--untag` add and remove tags; `--assign-me` assigns the item to you (your
  `user.name`, or your Jira account).
- **Blocking.** `--blocked-by <item>` says an item must wait for another;
  `--unblocked-by` takes one off. The reference is always written on the
  blocked item, by `tcw work new` or `tcw work edit` run on that item;
  `tcw work show` of the other item lists it under `blocks`. The other item may
  be in another project, even one that keeps its work in Jira and whose Jira
  settings come from a project that is not on this machine: its folder is
  enough. A project that keeps its own work in Jira needs those settings, and
  stops with exit code 7 without them.
- **Parents.** `--parent <item>` puts an item under another. An item with
  children is an **epic**; `tcw work show` lists its children (with
  `--scope down`, also those in this project's child projects), and
  `tcw work list --parent <item>` prints them. The `parent` property is what
  makes an item a child, wherever its folder is. On `tcw work new`, `--parent`
  also makes the new folder inside the parent's folder, so the child's full
  identifier is the parent's with its own folder name added:
  `demo.work/2026-10-01-payments/2026-10-24-partial-refunds`. `--flat` makes
  it at the top of the work store instead, still recording `parent`; `--flat`
  without `--parent` is refused with exit code 2. When the parent belongs to
  another project, the folder is made at the top of this project's work store,
  and `tcw work new` says so in a line starting `not nested:`.

### Moving and renaming

- **`tcw work move <item> --into <id-path>`** moves the item's folder into
  another item's folder, or into an organising folder, which is made when it
  is missing, except that a folder named like a tracker key (such as
  `TCW-1`) is never made: the move is refused with exit code 2; and a folder
  typed in other letter case than one that exists (`archive` for `Archive`)
  is refused with exit code 3, naming the folder as it is spelled, as is a
  path through a file rather than a folder;
  **`tcw work move <item> --top`** moves it back to the top of
  the work store, and removes an organising folder the move leaves empty. The
  items nested in it move with it. A move changes no `parent`: an item moved
  into another's folder without that parent gets a warning, from the move and
  from `tcw validate`, saying `parent: decides`.
- **`tcw work rename <item> <new-name>`** renames the item's folder, keeping
  its date (filesystem) or its ticket key (Jira): `<new-name>` is the words
  that follow it, in lower case and joined by hyphens
  (`tcw work rename 2026-10-01-payments card-payments`). The items nested in
  it are renamed with it, since their id-paths start with its folder's name.

`tcw work move` and `tcw work rename` change the full identifier of the item
and of every item nested in it, so both rewrite every reference to those
identifiers in this project, such as another item's `parent` or `blocked-by`
and a `tcw://` link in a document, and name each file they rewrote on
standard error. Each prints one `<old full id> -> <new full id>` line per
identifier it changed, the item first. In a copy of `bookshelf` ([the unary example](../../examples/unary/README.md)),
renaming an item that has a child:

<!-- tcw-example: unary/bookshelf -->

```console
$ tcw work rename 2026-12-10-reserve-a-book hold-a-book
wrote docs/work/2026-12-10-reserve-a-book/2026-12-10-notify-a-member-when-a-reserved-book-is-back/tcw-work-item.yaml: parent bookshelf.work/2026-12-10-reserve-a-book -> bookshelf.work/2026-12-10-hold-a-book
wrote docs/work/2026-12-10-search-by-author/tcw-work-item.yaml: blocked-by bookshelf.work/2026-12-10-reserve-a-book -> bookshelf.work/2026-12-10-hold-a-book
moved docs/work/2026-12-10-reserve-a-book to docs/work/2026-12-10-hold-a-book
bookshelf.work/2026-12-10-reserve-a-book -> bookshelf.work/2026-12-10-hold-a-book
bookshelf.work/2026-12-10-reserve-a-book/2026-12-10-notify-a-member-when-a-reserved-book-is-back -> bookshelf.work/2026-12-10-hold-a-book/2026-12-10-notify-a-member-when-a-reserved-book-is-back
references in other projects are not rewritten; tcw validate there reports them: pass on the identifiers above
```

References in other projects are not rewritten: both commands end by saying
`references in other projects are not rewritten; tcw validate there reports
them: pass on the identifiers above`. In Jira mode they also edit each moved
ticket's `TCW Item` ([the Jira guide](jira.md) says how, and what happens when
Jira stops part way).

### Comments and tags

- **`tcw work comment <item>`** adds a comment, reading its text from
  standard input.
- **Tags** must be registered before an item can carry them:
  `tcw work tags add billing` registers one, `tcw work tags rm billing`
  unregisters it, and both write `work.tags` in `.tcw/tcw-config.yaml`. A
  project whose parent links pass `config` also has the tags its parents
  register ([Configuration](configuration.md) describes what is inherited).
  In such a child, `tcw work tags add` writes an `inherit: true` entry first,
  so the child keeps its parents' tags as well as its own:

    ```yaml
    work:
        tags:
            - inherit: true
            - mobile
    ```

    `tcw work tags rm` in a child removes only the child's own tags. A tag a
    parent registers is refused with exit code 3, as in `recipes-mobile`, the
    child in [the simple-inheritance example](../../examples/simple-inheritance/README.md):

    <!-- tcw-example: simple-inheritance/recipes-mobile -->

    ```console
    $ tcw work tags rm bug
    tcw work tags rm: tag 'bug' is inherited from 'recipes'; to drop it, list this project's tags under work.tags in .tcw/tcw-config.yaml without an 'inherit: true' entry
    ```

    When a parent that passes `config` is not on this machine, the tag
    commands stop with exit code 7, since the tags cannot be known.

### Another project's items

A command changes only the project it is run in. To create or change an item
of another project, run the command in that project with the global option
`-C`, which runs `tcw` as if it had been started in that project's folder:
`tcw -C <folder> work new "<title>"`, or `tcw -C tcw://<id>.path/ work edit …`,
where `tcw://<id>.path/` is the address of that project's folder on this
machine and `tcw project path <id>` prints the folder. Naming another
project's item to a command that changes it, from here, is refused with exit
code 3, and the message gives the `tcw -C` to run. Reading another project's
items works from here, with `tcw work show` or `--scope`.
[Related projects](multi-repo.md) describes how projects are related and
found.

## References, and what `tcw validate` reports

An item's `parent` and `blocked-by` are **references** to other items, each
written as a full identifier. They may point into other projects. `tcw work
new` and `tcw work edit` refuse a reference to an item that does not exist
(exit code 4) or to a project TCW cannot find (exit code 1). `tcw validate`
checks the references already written, and each item's stage against its
files. With the filesystem backend plain `tcw validate` runs these checks; in
a Jira-mode project the stage and the references Jira links are kept in
Jira, so they run only under `tcw validate --remote`, which reads them there
([the Jira guide](jira.md#checking-the-workflow) lists what plain
`tcw validate` checks in that mode):

- a reference to an item that does not exist is a **warning**, such as
  `blocked-by references a missing item, core.work/2026-01-01-missing`;
- an item whose stage is ahead of its documents, such as an item at
  `implement` with nothing from `spec`, is a **warning** (it happens when an
  item was forced past a stage, and lasts until the item is finished);
- an item whose folder is inside another item's folder, and whose `parent` is
  not set or names another item, is a **warning** saying `parent: decides`;
- a reference into a project that is not on this machine is reported as
  **unresolved**, which is neither a warning nor an error: TCW cannot tell
  whether it is right. The finding says the reference `is in a project that
cannot be reached from here`.

A command that has to read a project that a manifest lists but that is not on
this machine, such as `tcw work show` of one of its items, stops with exit
code 5 and says where the manifest places it; when the entry names a
repository, the message ends `fetch it with 'tcw project provision <id>'`.
A project no manifest lists and no nearby folder declares is exit code 1,
`no project with ID '<id>' is known or found near this one; check the
spelling`. [Related projects](multi-repo.md) describes manifests and how a
project is found, and the exit codes are listed in
[the command-line guide](cli.md#exit-codes).

## Stage instructions and procedures

TCW ships the instructions an agent follows at each stage, and a project adds
its own:

- **`tcw work stage prompt <stage> [<item>]`** prints the instructions for one
  stage, composed with this project's bindings, and for one item when an item
  is given. It runs no checks. An agent runs it before working a stage, and
  reads all of it: its first line says how many lines long it is, and that a
  subagent handed the stage loads it the same way, never from a summary or an
  excerpt. When the text has more than 28,000 characters, a `note:` line on
  standard error comes before it: Claude Code shows a command's output whole
  only up to about 30,000, so an agent that sees part of the text saves it to
  a file and reads that. An empty item argument (`''`) counts as no item. Under Claude Code
  the `stage-prompt` skill loads the whole text into the agent, and the
  `stage-subagent` skill hands a stage to a subagent that starts with it; see
  [Using TCW from an AI harness](ai-harness.md#every-skill).
- **`tcw work lifecycle`** prints the stage table for this project: each
  stage's kind, whether it is turned on, and what it runs before, at and after
  a move.
- **`tcw work procedure <id> [<item>]`** prints one of TCW's **procedures**:
  instructions that are not a stage, such as `documentation-sync`, `search`
  or `audit-backlog`, composed with this project's text.
- **`tcw work docs`** prints the project's documentation entries: which
  documents must change with which kinds of change.

## TCW never changes git state

TCW writes an item's files and leaves recording them to you: it never stages,
commits, pulls, pushes, or switches a branch. It does **read** git where it
needs to: to find the repository a project or a work store sits in (which
`tcw project new` also does, to decide whether to add an ignore rule for your
personal files), to check whether git tracks `.tcw/tcw-config.local.yaml` or
`.tcw/tcw-manifest.local.yaml` (`tcw validate` warns when it does), to notice
that it is running in a linked git worktree, and, in `tcw project provision`,
to check that a folder already there is a clone of the declared repository.
And `tcw project provision` clones a store or project that is declared and
missing, because you asked it to. A project that wants each move committed adds it itself; the
[configuration guide's example](configuration.md#keeping-git-in-step-with-each-stage-change)
shows one way, with a prompt and a `post` hook.

## Commands

| Command                                    | What it does                                    |
| ------------------------------------------ | ----------------------------------------------- |
| `tcw work new "<title>"`                   | create an item; its request on standard input   |
| `tcw work list`                            | list items                                      |
| `tcw work show <item>`                     | everything about one item                       |
| `tcw work path [<item> [<stage>]]`         | where a file goes                               |
| `tcw work edit <item>`                     | change properties                               |
| `tcw work advance <item>`                  | move an item to its next stage, or `--to` one   |
| `tcw work discard <item> --reason "<why>"` | abandon an item                                 |
| `tcw work comment <item>`                  | add a comment from standard input               |
| `tcw work move <item> --into <id-path>`    | move the item's folder into another folder      |
| `tcw work move <item> --top`               | move the item's folder to the top of the store  |
| `tcw work rename <item> <new-name>`        | rename the item's folder and those nested in it |
| `tcw work stage prompt <stage> [<item>]`   | a stage's instructions                          |
| `tcw work procedure <id> [<item>]`         | a procedure's instructions                      |
| `tcw work lifecycle`                       | the stage table and its bindings                |
| `tcw work docs`                            | the documentation entries                       |
| `tcw work tags list` / `add` / `rm`        | the tag registry                                |
| `tcw work tickets list`                    | Jira tickets waiting to become items            |
| `tcw work tickets adopt <KEY>`             | make a Jira ticket an item                      |

Every command's options are in its `--help`, and what each prints, with the
exit codes, is in [the command-line guide](cli.md).
