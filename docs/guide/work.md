# The Work component

A **work item** is one change to a project: to what its users can do, to its
machinery, or to the project itself. This guide explains what an item is,
the stages it moves through, the files it keeps, and the commands that create
and move it.

See also [the command line](cli.md) for what every command prints and the exit
codes, [Configuration](configuration.md) for changing how stages behave,
[Related projects](multi-repo.md) for parent links and other projects' items, and
[Using TCW with Jira](jira.md) for a project that keeps its items on Jira tickets.

## Contents

- [Work Items](#work-items)
    - [Item Properties](#item-properties)
    - [Work Backends](#work-backends)
- [Lifecycle Stages](#lifecycle-stages)
    - [Verdicts](#verdicts)
    - [QA Verdicts](#qa-verdicts)
    - [Stage Instructions](#stage-instructions)
    - [Work Inbox](#work-inbox)
- [Item Folders](#item-folders)
    - [Stage Documents and Rounds](#stage-documents-and-rounds)
    - [Handoffs](#handoffs)
    - [Comments](#comments)
- [Stage Transitions](#stage-transitions)
    - [Target Stages](#target-stages)
    - [Built-in Gates](#built-in-gates)
        - [Ledger Gate](#ledger-gate)
        - [Completion Gate](#completion-gate)
    - [Forced Transitions](#forced-transitions)
    - [After a Transition](#after-a-transition)
    - [Checking a move without making it](#checking-a-move-without-making-it)
    - [Discarding and reopening an item](#discarding-and-reopening-an-item)
- [Working with items](#working-with-items)
    - [Creating an item](#creating-an-item)
    - [Finding and reading items](#finding-and-reading-items)
    - [Changing an item's properties](#changing-an-items-properties)
    - [Setting parents and blockers](#setting-parents-and-blockers)
    - [Moving and renaming an item's folder](#moving-and-renaming-an-items-folder)
    - [Tagging items](#tagging-items)
- [Commands](#commands)

## Work Items

A work item is an [object](cli.md#objects), as a taxonomy term and
a capability are. It is a **folder in the work store** (the folder
`tcw work path` prints, `docs/work/` unless the project says otherwise) holding a
**state file**, `tcw-work-item.yaml`, whose presence makes the folder an item.
The folder may sit at the top of the work store, inside another item's folder (a
**nested** item), or inside an **organising folder**, a plain folder that holds
items and is not one itself.

An item's stage is a property of the item, not where its folder sits: taking an
item from one stage to the next never moves its folder. The folder moves only when
you ask, with `tcw work move` or `tcw work rename`
([below](#moving-and-renaming-an-items-folder)). TCW never deletes an item's
folder either; an item that is abandoned goes to the `discarded` stage and is kept.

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
in [the command line](cli.md#naming-an-object), and full identifiers in other
projects in [Linking and validation](linking-and-validation.md#full-identifiers).

### Item Properties

Every item has the same **properties**, wherever the project keeps its work:

| Property           | Values                                                     |
| ------------------ | ---------------------------------------------------------- |
| title              | any text                                                   |
| stage              | one of the [stages](#lifecycle-stages)                     |
| priority           | `highest`, `high`, `medium` (the default), `low`, `lowest` |
| effort, complexity | `low`, `medium`, `high`, `very-high`, or empty             |
| tags               | tags registered for the project (`tcw work tags list`)     |
| assignee           | who is working on it, or empty                             |
| parent             | the item it belongs under, or empty                        |
| blocked-by         | items that must finish first                               |

An item with children, the items that name it as their `parent`, is an
**epic**.

`blocks` and `children` are not stored; `tcw work show` works them out from
the other items' `blocked-by` and `parent`. It counts this project's own items
unless `--scope` says otherwise; in a project with child projects it says so on
standard error, naming them.

### Work Backends

A project's **work backend** is where it keeps its work items' stage, properties,
requests and comments. There are two, and this guide covers both:

- **The filesystem backend** keeps everything about an item in files in your
  repository. The properties are in `tcw-work-item.yaml` in the item's folder, a
  short YAML file you can read and edit like any other. Its first line names the
  TCW version that wrote it, `tcw-version: 4.0.0`.
- **The Jira backend** keeps them on the item's ticket, so that people outside
  engineering can read and change them there: its summary, status, priority,
  labels, assignee, parent and "blocks" links, and, when the project names them,
  custom fields for effort and complexity. The folder's `tcw-work-item.yaml` holds
  only the version line, the ticket's key, and any parent or blocker Jira
  cannot link ([the Jira guide](jira.md#parents-and-blockers-jira-cannot-link)
  describes those).

An item's other documents are files in its folder with either backend.

Two things happen only in Jira mode, because a backend reports honestly what it
cannot map. An item's **priority can be empty** when the Jira project has no
priority field. And a parent or blocking ticket that has **no item** of its
own is not dropped: `tcw work show` lists its key as `untracked`.

## Lifecycle Stages

A **lifecycle stage** is a step an item can be at. Every item goes through the
same table of stages. `tcw work lifecycle` prints it for your project: each
stage's kind, whether it is turned on, and what it runs before, at and after a
move.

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
- `implement`: build it, and change the capabilities and terms it affects.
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
  ([Turning stages on and off](configuration.md#turning-stages-on-and-off));
  items then move straight past them.

Two moves have a check built into TCW: the one past `implement`, and the one into
`completed`. Both are under [Built-in Gates](#built-in-gates).

### Verdicts

A **verdict** is the result of a `review` or `qa` round: the work is accepted or
rejected. The round holds it in **front matter**, a short block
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

The **current verdict** of a stage is read from its latest round. A verdict is
about one `implement` round, so it is `stale`, and stops counting, once there is a
later one: the work changed after the verdict was written. A round with
no usable front matter counts as `invalid`, and a stage with no rounds yet as
`none`. Only an `accepted` verdict about the latest implementation lets an item go
forward, and a `rejected` one sends it back to `implement`.

### QA Verdicts

In filesystem mode, by default, the agent working the `qa` stage judges the
result against the request and writes `qa/round-N.md` itself. A project that
wants a person to decide says so in its own
[stage prompt](configuration.md#stage-prompts)
for `qa`. The agent then runs the checks, shows the person the evidence, asks
for accepted or rejected with a reason, and writes the round holding that
decision, with `decided-by: <name>` in its front matter beside `verdict` and
`judges`.

In Jira mode, qa happens on the ticket: a person accepts or rejects, by moving
it or by telling the agent, which then moves it with the person's reason, and
no round file is written. The
[Jira guide](jira.md#accepting-or-rejecting-the-work) describes it.

### Stage Instructions

TCW ships the instructions an agent follows at each stage, and a project adds
its own. `tcw work stage prompt <stage> [<item>]` prints them for one stage, and
for one item when an item is given; an empty item (`''`) counts as none. It runs
no checks. Under Claude Code the `stage-prompt` and `stage-subagent` skills load
the same text; see [Workflow Skills](ai-harness.md#workflow-skills). How TCW
puts the text together, and how a project changes it, is
[Dynamic Prompting](configuration.md#dynamic-prompting).

### Work Inbox

The **work inbox** is the `inbox` stage: requests somebody has filed and nobody
has yet decided whether to take on.

**Filesystem mode** keeps raw requests as items at the `inbox` stage, created
with `tcw work new "<title>" --stage inbox`. `tcw work stage prompt inbox`
prints the instructions for sorting them: each one is taken on (moved to
`request` with `tcw work advance`), merged into an item that already covers
it, or discarded with a reason.

**Jira mode** keeps no items at `inbox`. A raw request is a ticket in Jira,
written by anyone, and it becomes an item by **adoption**:
`tcw work tickets list` prints the tickets waiting, and
`tcw work tickets adopt <KEY>` makes one an item at `request`. The
[Jira guide](jira.md#adopting-tickets) describes both.

## Item Folders

```
docs/work/2026-10-01-payments/
├── tcw-work-item.yaml              the parent item's properties
└── 2026-10-15-refund-a-payment/    a child item, nested in its parent's folder
    ├── tcw-work-item.yaml          the item's properties (filesystem mode)
    ├── capabilities.yaml           the capabilities and terms this item changes
    ├── capabilities-start.yaml     what those were at the start (written by TCW)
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

- its files: `tcw-work-item.yaml`; `capabilities.yaml`, which names the
  capabilities and terms the item adds, changes or removes
  ([Declared Changes](taxonomy-and-capabilities.md#declared-changes)); and
  `capabilities-start.yaml`, which TCW writes for the
  [ledger gate](#ledger-gate);
- `comments/` and one folder per stage, named after the stage;
- the folders of the items nested in it, each holding its own
  `tcw-work-item.yaml`;
- one `resources/` folder for everything else.

So a document that belongs to no stage, such as a long design too big for the
item's request or its ticket, goes in `resources/`. TCW does not look inside
`resources/`. The names `resources`, `comments` and the stage names, in any
letter case, are kept for these folders: `tcw work move` refuses one as an
organising folder's name with exit code 2 (`'Resources' in Resources is a
reserved name`).

The store's root and each organising folder may hold a `README.md` describing the
items in it, spelled exactly so. `tcw validate` reports any other file or folder
that is out of place, and an organising folder that holds no item;
[Linking and validation](linking-and-validation.md#checks) lists what it says
about each.

### Stage Documents and Rounds

A stage's files sit in a folder named after the stage. `request`,
`spec`, `plan` and `postmortem` each keep one document. `implement`, `review` and
`qa` instead keep a **round**, a new numbered document, for each attempt.
`tcw work path` prints
where a file goes, so nobody has to assemble a path by hand:

```sh
tcw work path <item>                      # the item's folder
tcw work path <item> spec                 # spec/spec.md
tcw work path <item> implement --next     # the next implement round to write
tcw work path <item> implement --handoff  # a new handoff file for implement
tcw work path <item> --list               # every file the item has, one per line
```

### Handoffs

A **handoff** is a note for whoever works on the stage next: what was done,
what is left, what to check first. It is a file named with the time it was
written, `<stage>/handoff-<time>.md`, at the path
`tcw work path <item> <stage> --handoff` prints. Handoffs are kept, and the newest
one is read when the work resumes. In Jira mode, the `request` and `qa` stages are
kept in Jira and have no folder, so a handoff for them is a comment on the ticket
whose first line is `Handoff`.

### Comments

A **comment** is a short dated note on the item: a question, a decision, the
reason for a move. `tcw work comment <item>` adds one, reading its text from
standard input, and `tcw work show <item>` prints them all, newest first.
Filesystem mode keeps each in `comments/<time>.md`; Jira mode keeps them as
the ticket's comments.

## Stage Transitions

A **transition** is a change of an item's stage. It never moves the item's folder.
`tcw work advance`, or its shorthand `tcw work discard`, makes one: it decides the
target stage, checks the rules, runs the target stage's checks, moves the item to
that stage, and runs what the target stage runs afterwards.

On success it prints the item's new stage. When that stage has
[instructions](#stage-instructions), it also writes one line to standard
error naming the command that loads them, `tcw work stage prompt <stage>
<item>` (where the TCW plugin is installed, the `stage-prompt` skill), so the
next stage is not started without its text.

Whenever a transition carries a reason, TCW saves a **trace comment** on the item
saying where it moved from and to, whether it was forced, the reason, and any check
it was forced past.

TCW writes an item's files and never commits them ([Git State](cli.md#git-state)).
A project that wants each transition committed adds that itself, as
[this example](configuration.md#keeping-git-in-step-with-each-stage-change) does.

### Target Stages

A bare `tcw work advance <item>` moves the item to the next stage that is
turned on. From `review` or `qa`, the next stage depends on the current
[verdict](#verdicts): accepted goes forward, rejected goes back to `implement`,
and anything else (`none`, `invalid`, `stale`) is refused with a message saying
which round to write.

`tcw work advance <item> --to <stage>` names the target. Going back to an
earlier stage needs no `--force`, though the target stage's checks still run.
Going forward past a stage that is turned on is a **skip**, and needs
`--force` with a `--reason`. Moving forward out of `review` or `qa` without an
accepted verdict needs them too. Some moves need a `--reason` whatever their
direction: reopening an item that is `completed` or `discarded`, and, in a
Jira-mode project, leaving `qa`, whose verdict Jira keeps.

### Built-in Gates

A **gate** is a check TCW itself makes before an item changes stage. TCW has two.
A project adds its own checks as `pre`
[lifecycle hooks](configuration.md#lifecycle-hooks) on the target stage. A failing
gate or `pre` hook refuses the transition with exit code 3 and changes nothing.

No built-in gate checks that a stage's document was written: an item can
leave `spec` or `plan` with no `spec.md` or `plan.md`, because those stages
are optional and a project may decide a document is not needed. A project
that wants the check adds a `pre` hook on the next stage that fails when the
document is missing. TCW's own project configuration does this, with a `pre`
hook on `plan` that requires `spec.md` and one on `implement` that requires both.

#### Ledger Gate

The **ledger gate** checks that the changes an item declares in its
`capabilities.yaml`
([Declared Changes](taxonomy-and-capabilities.md#declared-changes)) have been made.
It runs on any move into the stage after `implement` (`review`, or whichever stage
comes next in your project), whichever stage the item comes from, and on a move
that goes past that stage from `implement` or before, or from `discarded`.

For capabilities and for taxonomy terms, it checks that:

- everything declared `new` or `changed` exists;
- a `new` capability's status is not still `Missing`;
- everything declared `changed` differs from what it was when the implementation
  started;
- everything declared `removed` is gone.

A declaration that cannot be checked counts as a failure.

**Each is checked in the ledger of the project its full identifier names**, and
only an object of that project's own satisfies it. So a project that changes an
inherited capability declares its override, under its own ID. A path removed from a
project that still shows an inherited object there counts as removed.

**How TCW knows what it was at the start.** When an item with a
`capabilities.yaml` first moves into `implement`, TCW writes
`capabilities-start.yaml` beside it: what each capability and term listed as
`changed` was at that moment, as a short code made from its content. The gate
compares them with it. Only TCW writes this file. Commit
it with the item's folder, and do not edit it. An item that goes back from
`implement` or a later stage, or is discarded there, and has neither this file
nor an implementation round gets an empty one, also when it has no
`capabilities.yaml`: it says that the start has
passed, so that something edited in the meantime is never taken for the start.

**When something declared `changed` has not changed,** change it, or take it
out of `capabilities.yaml` if it was listed by mistake. The check
reads the checkout the command runs in, so run it where the change was
made. It compares the object's own fields, description and attachments;
other spacing, or a conversion to the other
[metadata layout](taxonomy-and-capabilities.md#metadata-layout), is no change.

**A `changed` capability or term whose start is not known passes**, and the command
names it as not compared: one listed after the implementation started, one that did
not exist then or was renamed since, one whose project was not on this machine
then, and any in an item that was moved into `implement` by hand or
before TCW kept starts.

**When it was edited before the item moved into `implement`**, the gate
sees no change, so move on with `--force` and a `--reason` that says so. Two
ways to get there: an epic moved into `implement` after one of its parts
made the change, and an item whose capability or term was edited, which was then
taken back to an earlier stage by hand (in Jira, by dragging its ticket) before TCW
had written anything about its start. When the change is committed on a
branch and the item has not moved yet, move it into `implement` in a checkout
that does not have the branch's change, and commit the file: the start is
then the old text.

#### Completion Gate

The **completion gate** runs on the move into `completed`. Every verdict
stage TCW can read must have an accepted verdict about the latest
implementation.

### Forced Transitions

`--force` moves the item to the target stage even when a gate, a `pre` hook or a
rule about [which stage may follow](#target-stages) refuses. It requires
`--reason` saying why. Every check still runs, and the trace comment names what
failed. In a copy of `bookshelf`, of
[the unary example](../../examples/unary/README.md)
([how the samples were run](../../examples/README.md#samples-in-the-guides)),
the comment is the last part of what `tcw work show` prints; `<clone>` stands
for the folder TCW was cloned into:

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

### After a Transition

Once the item has moved, the target stage's `post`
[lifecycle hooks](configuration.md#lifecycle-hooks) run: commands a
project attaches to a stage, such as notifying a channel or committing the
item's files. A failing `post` hook does not undo the transition. `advance` reports
the failure, names the file that declared the hook, and exits with code 6:
**the item moved, but something after the move failed**. A trace comment that
could not be written is reported the same way.

How hooks run, the variables they receive, and their limits are in
[the configuration reference](../../skills/configure/references/work.md#how-hooks-run).

### Checking a move without making it

`tcw work advance <item> --dry-run` answers whether the transition would be allowed
and prints the target, without moving anything. It runs TCW's own checks and the
target's `pre` hooks, so those hooks must be safe to run twice. It answers only for
TCW's checks: in Jira mode, it can say yes to a move that the Jira workflow then
does not offer.

### Discarding and reopening an item

`tcw work discard <item> --reason "<why>"` moves an item to `discarded` from
any stage. A reason is required, and is kept in the trace comment.

An item at `completed` or `discarded` is **finished**. Reopening it is a transition
like any other, with `--to` naming the stage to go back to and a `--reason`.

## Working with items

In a copy of `bookshelf` ([the unary example](../../examples/unary/README.md)),
creating, finding, reading and changing items:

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

### Creating an item

**`tcw work new "<title>"`** creates an item at `request` (or at `inbox` with
`--stage inbox`, filesystem mode only) and prints its full identifier. Text
piped on standard input becomes its request. Properties can be set as it is
created. The new folder is made at the top of the work store, or inside its
parent's folder when it has one (see
[Setting parents and blockers](#setting-parents-and-blockers)).

### Finding and reading items

- **`tcw work list`** prints the full identifiers of unfinished items, and of
  items with no stage the model knows. `--all` adds finished items. `--stage`
  limits it to the stages named, `--parent` to one item's children,
  `--assignee` or `--mine` to one person's items. **`--tag` can be repeated**,
  and an item is listed when it carries **any** of the tags given. In Jira
  mode, tags are the ticket's labels. `--scope` adds the items of related
  projects ([the command line](cli.md#scope) describes it).
  `--sort created`, `priority`, `effort` or `title` orders them, each child
  after its parent; `--order asc` or `desc` chooses the direction.
  `--limit <n>` prints the first ones only. What a terminal then counts as
  unfinished includes the items with no stage the model knows.
- **`tcw work show <item>`** prints everything about one item: its properties,
  its request and its comments, newest first. `--json` prints the same as one
  JSON object, with the item's `documents` too: each file's stage, kind and path,
  and a review's current verdict.

### Changing an item's properties

**`tcw work edit <item>`** changes properties. A flag left out leaves the
property alone, and an empty value clears it (`--assignee ''`). `--tag` and
`--untag` add and remove tags; `--assign-me` assigns the item to you (your
`user.name`, or your Jira account).

A command changes only the items of the project it runs in.
[Changing another project's objects](multi-repo.md#changing-another-projects-objects)
says how to create or change an item elsewhere.

### Setting parents and blockers

An item's `parent` and `blocked-by` are
[references](linking-and-validation.md#references) to other items, each written
as a full identifier. They may point into other projects. `tcw work new` and
`tcw work edit` refuse a reference to an item that does not exist (exit code 4)
or to a project TCW cannot find (exit code 1). `tcw validate` checks the
references already written; what it reports is in
[Linking and validation](linking-and-validation.md#checks).

- **Blockers.** `--blocked-by <item>` says an item must wait for another;
  `--unblocked-by` takes one off. The reference is always written on the
  blocked item, by `tcw work new` or `tcw work edit` run on that item;
  `tcw work show` of the other item lists it under `blocks`. The other item may
  be in another project, even one that keeps its work in Jira and whose Jira
  settings come from a project that is not on this machine: its folder is
  enough. A project that keeps its own work in Jira needs those settings, and
  stops with exit code 7 without them.
- **Parents.** `--parent <item>` puts an item under another. `tcw work show` lists
  an epic's children (with
  `--scope down`, also those in this project's child projects), and
  `tcw work list --parent <item>` prints them. The `parent` property is what
  makes an item a child, wherever its folder is. On `tcw work new`, `--parent`
  also makes the new folder inside the parent's folder, so the child's full
  identifier is the parent's with its own folder name added:
  `demo.work/2026-10-01-payments/2026-10-24-partial-refunds`.
  [Child Object Folders](cli.md#child-object-folders---parent-and---flat) says
  when the folder is made at the top of the work store instead.

### Moving and renaming an item's folder

- **`tcw work move <item> --into <id-path>`** moves the item's folder into
  another item's folder, or into an organising folder, which is made when it
  is missing. Three moves are refused: into an organising folder that does not
  exist and is named like a ticket key, such as `TCW-1` (exit code 2); into a
  folder typed in other letter case than one that exists, such as `archive` for
  `Archive` (exit code 3, naming the folder as it is spelled); and through a file
  rather than a folder (exit code 3).
- **`tcw work move <item> --top`** moves it back to the top of
  the work store, and removes an organising folder the move leaves empty.
- **`tcw work rename <item> <new-name>`** renames the item's folder, keeping
  its date (filesystem) or its ticket key (Jira): `<new-name>` is the words
  that follow it, in lower case and joined by hyphens
  (`tcw work rename 2026-10-01-payments card-payments`).

The items nested in the folder move with it, or are renamed with it, since their
id-paths start with its folder's name. A move changes no `parent`: an item moved
into another's folder without that parent gets a warning, from the move and
from `tcw validate`, saying `parent: decides`.

Both commands change the full identifier of the item and of every item nested in
it, so both rewrite every reference to those identifiers in this project, such
as another item's `parent` or `blocked-by` and a `tcw://` link in a document,
and name each file they rewrote on standard error. Each prints one
`<old full id> -> <new full id>` line per identifier it changed, the item first.
In a copy of `bookshelf` ([the unary example](../../examples/unary/README.md)),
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

References in other projects are not rewritten, as both commands end by saying.
In Jira mode they also edit each moved ticket's `TCW Item`
([the Jira guide](jira.md#ticket-changes-on-move-and-rename) says how, and what
happens when Jira stops part way).

### Tagging items

Tags must be registered before an item can carry them:
`tcw work tags add billing` registers one, `tcw work tags rm billing`
unregisters it, and both write `work.tags` in `.tcw/tcw-config.yaml`. Then
`--tag` on `tcw work new` or `tcw work edit` puts it on an item.

A project can also have the tags its parents register.
[Inherited Configuration](configuration.md#inherited-configuration) says how a
child adds to them, and why it cannot remove one.

## Commands

| Command                                    | What it does                                                        |
| ------------------------------------------ | ------------------------------------------------------------------- |
| `tcw work new "<title>"`                   | create an item; its request on standard input                       |
| `tcw work list`                            | list items                                                          |
| `tcw work show <item>`                     | everything about one item                                           |
| `tcw work path [<item> [<stage>]]`         | where a file goes                                                   |
| `tcw work edit <item>`                     | change properties                                                   |
| `tcw work advance <item>`                  | move an item to its next stage, or `--to` one                       |
| `tcw work discard <item> --reason "<why>"` | abandon an item                                                     |
| `tcw work comment <item>`                  | add a comment from standard input                                   |
| `tcw work move <item> --into <id-path>`    | move the item's folder into another folder                          |
| `tcw work move <item> --top`               | move the item's folder to the top of the store                      |
| `tcw work rename <item> <new-name>`        | rename the item's folder and those nested in it                     |
| `tcw work stage prompt <stage> [<item>]`   | a stage's [instructions](#stage-instructions)                       |
| `tcw work procedure <id> [<item>]`         | a [procedure's](configuration.md#procedures) instructions           |
| `tcw work choice <choice> [<item> ...]`    | a [choice](configuration.md#choices) for a person to make           |
| `tcw work lifecycle`                       | the [stage table](#lifecycle-stages) and its bindings               |
| `tcw work docs`                            | the [documentation entries](configuration.md#documentation-entries) |
| `tcw work tags list` / `add` / `rm`        | the tag registry                                                    |
| `tcw work tickets list`                    | Jira tickets waiting to become items                                |
| `tcw work tickets adopt <KEY>`             | make a Jira ticket an item                                          |

Every command's options are in its `--help`, and what each prints, with the
exit codes, is in [the command-line guide](cli.md).
