# Using TCW with Jira

A project whose `.tcw/tcw-config.yaml` sets `work.backend: jira` keeps its
work items on Jira tickets. This guide is for both sides of that arrangement:
the people outside engineering who write and follow tickets in Jira, and the
engineers and agents who work the items with `tcw`. The first two sections are
for everyone; everything after
[For people outside engineering](#for-people-outside-engineering) is for engineers
and agents.

This is also where every change a `tcw` command makes to a ticket is described.
Everything about items that does not depend on Jira, such as the stages, the item
folder, nested items and moving an item, is in [the work guide](work.md). An item's
**full identifier**, such as `shop.work/SHOP-42-refund-a-payment`, is its name
everywhere; [Linking and validation](linking-and-validation.md#full-identifiers)
describes it.

## Contents

- [Jira and Repository Responsibilities](#jira-and-repository-responsibilities)
- [For people outside engineering](#for-people-outside-engineering)
    - [Writing a ticket](#writing-a-ticket)
    - [Following progress](#following-progress)
    - [Accepting or rejecting the work](#accepting-or-rejecting-the-work)
    - [A ticket that will not be worked on](#a-ticket-that-will-not-be-worked-on)
    - [Feedback on a finished request](#feedback-on-a-finished-request)
- [Setting up the Jira backend](#setting-up-the-jira-backend)
    - [Connecting a project to Jira](#connecting-a-project-to-jira)
    - [Stage Mapping](#stage-mapping)
    - [Checking the Jira setup](#checking-the-jira-setup)
    - [Inherited Jira Settings](#inherited-jira-settings)
    - [Shared Jira Projects](#shared-jira-projects)
- [Work Items and Their Tickets](#work-items-and-their-tickets)
    - [Item Folders in Jira Mode](#item-folders-in-jira-mode)
    - [Adopting tickets](#adopting-tickets)
    - [Moving an item out of QA](#moving-an-item-out-of-qa)
    - [Ticket Changes by Command](#ticket-changes-by-command)
    - [Ticket Changes on Move and Rename](#ticket-changes-on-move-and-rename)
    - [Parents and Blockers Jira Cannot Link](#parents-and-blockers-jira-cannot-link)
- [Network Access](#network-access)
- [Migration of TCW 3.x Tickets](#migration-of-tcw-3x-tickets)
- [Limits](#limits)

## Jira and Repository Responsibilities

Each fact about an item has one home, and nothing is copied between the two:

| Jira owns                                      | The repository owns                                                                        |
| ---------------------------------------------- | ------------------------------------------------------------------------------------------ |
| the request (the ticket's description)         | the spec, the plan and every round                                                         |
| the status, which is the item's stage          | handoffs for the stages worked in the repository                                           |
| the assignee                                   | the changes to capabilities and terms the item declares, `capabilities.yaml`               |
| priority, effort and complexity                | the taxonomy and the capabilities                                                          |
| labels, which are the item's tags              | a parent or blocker Jira cannot link (see [below](#parents-and-blockers-jira-cannot-link)) |
| the parent, and "blocks" links between tickets |                                                                                            |
| comments                                       |                                                                                            |

The taxonomy and capabilities are never stored in Jira: they describe the product,
and they live and change with its code.

## For people outside engineering

### Writing a ticket

A ticket is written in plain language, by anyone. Its description is the
item's **request**, and the request has five sections:

- **What and why**: the change, and the reason for it.
- **Product changes**: what users will be able to do differently. "None" is a
  valid answer.
- **Out of scope**: what is deliberately left out.
- **Constraints**: deadlines, compatibility, anything that limits the answer.
- **References**: links, each with a line on why it matters.

`tcw work stage prompt request` prints the full template, with what the agent
does when a section is missing: it comments on the ticket, listing what is
missing and proposing wording, and does not rewrite the description on its own.

The requester decides when the request is ready to be worked on. They can move
the ticket on in Jira themselves, or tell the agent they are working with to do
it. When told, the agent puts any wording the requester adopted into the
description (or asks them to paste it in, if it cannot edit Jira), checks it,
and moves the item with `tcw work advance`, which posts a comment naming who
asked for the move. Moving it that way also runs any checks and hooks the
project attached to the move, which a move made in Jira does not.

### Following progress

The ticket's status is the item's stage: when the item moves, the ticket
moves. When the spec is written, a comment whose first line is `QA plan`
appears on the ticket, describing in plain language how the change will be
checked; a revised spec posts a new one.

### Accepting or rejecting the work

QA happens on the ticket. When the item reaches the QA status, a person
decides:

- **Accept** by moving the ticket on to its finished status.
- **Reject** by moving it back to the implementation status, **with a comment
  saying why**: that comment is what whoever does the work next reads.

Or tell the agent that ran the checks: "accepted", or "rejected, because …".
It carries out the decision by moving the ticket, with a comment naming you and
your reason. The agent never decides the verdict itself, and does not take an
instruction given before you saw its findings as one.

### A ticket that will not be worked on

A ticket waiting in the inbox may be turned down, as a duplicate or for
another reason. The agent sorting the inbox comments on it with the reason,
and a person closes it in Jira; TCW has no command that closes a ticket.

### Feedback on a finished request

After an item is finished, a project can ask for a postmortem comment: a note
on the ticket, written in the request's own language, saying what the request
missed. A project turns it on in its own instructions for the `postmortem`
stage.

## Setting up the Jira backend

### Connecting a project to Jira

A minimal configuration, with the status names TCW's own Jira project uses:
every optional stage turned on, `spec` at `Specifying`, `plan` at `Planning`
and `qa` at `In QA`.

```yaml
# .tcw/tcw-config.yaml
tcw-version: 4.0.0
id: shop
work:
    backend: jira
    jira:
        site: https://example.atlassian.net
        project: SHOP
        credentials:
            email-env: TCW_JIRA_EMAIL
            token-env: TCW_JIRA_TOKEN
        fields:
            project: TCW Project
            item: TCW Item
    stages:
        inbox: { status: Inbox }
        request: { status: Request }
        spec: { status: Specifying }
        plan: { status: Planning }
        implement: { status: In Progress }
        review: { status: In Review }
        qa: { status: In QA }
        completed: { status: Done }
        discarded: { status: Discarded }
```

- **Credentials are named, never written.** `email-env` and `token-env` name
  two environment variables, and TCW reads their values only when it sends a
  request. Set them in the shell that runs `tcw`:

    ```sh
    export TCW_JIRA_EMAIL=you@example.com
    export TCW_JIRA_TOKEN=<your Jira API token>
    ```

    When they are not set, a command that needs Jira stops with exit code 1
    and names them:

    ```
    tcw work list: Jira credentials are not set: TCW_JIRA_EMAIL, TCW_JIRA_TOKEN. Export them, or correct work.jira.credentials in .tcw/tcw-config.yaml.
    ```

    The end names the file, or the
    [environment override](configuration.md#personal-configuration), that set the
    names of these two variables, such as your personal file or a parent project's
    configuration.

- **Two custom fields** tie a ticket to an item: a text field holding the TCW
  project's ID (`TCW Project`) and one holding the item's full identifier
  (`TCW Item`), nested id-path included, such as
  `shop.work/SHOP-40-payments/SHOP-42-refund-a-payment` for an item whose
  folder is inside its parent's. They must be on both the issue type's create
  screen and its edit screen.

Every key, its default and its rules are in the configure skill's
[`jira.md`](../../skills/configure/references/jira.md). The `setup` skill
walks through a first setup.

### Stage Mapping

A project's **stage mapping** says which Jira status stands for each stage, one
status to one stage, so that a ticket's status is its item's stage. Every stage
that is turned on has one, except `postmortem`, since nothing ever moves into it.

To change an item's stage, TCW applies a **Jira transition**: one of the moves the
Jira workflow offers from the ticket's current status. The reference says
[how TCW picks one](../../skills/configure/references/jira.md#stages-and-statuses)
when the workflow offers several, or none it can use.

A ticket can also be moved by hand in Jira. TCW reads the ticket's status as
the item's stage, so a move made by hand counts as a forced one with no
reason given. A ticket in a status that no stage maps to has **no stage**:
`tcw work list` still shows it, and moving it needs `--to`, `--force` and a
`--reason` (discarding it needs only the reason).

### Checking the Jira setup

`tcw validate` never contacts Jira. It checks the shape of the configuration, and
what the item folders hold on their own;
[Linking and validation](linking-and-validation.md#checks) lists those checks.
The checks that need an item's properties, which Jira holds, wait for `--remote`.

`tcw validate --remote` also reads Jira, and changes nothing there. It prints
findings only, one per line:

- a status that does not exist;
- a move between two stages that no Jira transition offers;
- a transition screen that asks for a field other than the comment;
- a configured field missing from a create or edit screen;
- an item folder whose ticket is missing, or whose `TCW Item` names another item;
- a ticket that still holds a TCW 3.x `TCW Item` value
  (see [Migration of TCW 3.x Tickets](#migration-of-tcw-3x-tickets));
- a check it could not make, such as a move with no ticket at that status to try.

It then runs the work-item checks plain `tcw validate` runs in a
filesystem-mode project: a `parent` or `blocked-by` naming an item that does
not exist, an item whose stage is ahead of its documents, and the capabilities and
terms each unfinished item's `capabilities.yaml` declares (a file plain
`tcw validate` already reported as malformed is not reported again). A declaration
that could not be checked because its project, or the repository its ledger
is kept in, is not on this machine is reported as unresolved, as
[Linking and validation](linking-and-validation.md#findings) describes.
When Jira cannot be reached it exits with code 5.

Fixing the workflow is done in Jira, by someone allowed to change it. The
`setup` skill walks through it with you; TCW changes nothing in a Jira
workflow itself.

### Inherited Jira Settings

A project can [inherit](configuration.md#inherited-configuration) its `work.jira`
settings from a parent, key by key. So a family of
projects can keep one site, one set of credential names and one pair of
field names in a shared parent, and each child sets only `project` when its
tickets are in another Jira project. `tcw project config --origin` names the
project and file each value came from.

Two things are always the project's own and never come from a parent:
`work.backend: jira`, which each Jira-mode project writes in its own
`.tcw/tcw-config.yaml`, and the stages with their Jira statuses
(`work.stages`). So the shared parent may keep its own items in files: its
`work.jira` is then there for its children only, and `tcw validate` in it
reports only what is wrong whoever reads it, such as a key TCW does not know
or an address that is no Jira site, and not a key that is missing.
A project that means to use Jira itself and leaves `backend: jira` out keeps
its items in files, and a Jira `status` on any of its stages is an error that
says so. A child of a Jira-mode parent that does not write
`work.backend: jira` keeps its items in files.

One person can also use other credential variables than the team's, with an
environment override such as
`TCW_WORK_JIRA_CREDENTIALS_EMAIL_ENV__SHOP=SHOP_EMAIL`, which makes the
project `shop` read its email from `SHOP_EMAIL`.
[Personal Configuration](configuration.md#personal-configuration) describes these.

When a parent that could pass `work.jira` is not on this machine, TCW cannot
tell which Jira settings apply, so every command that reads or changes an item
stops with exit code 7 before any request is sent.
[Missing Parents](configuration.md#missing-parents) lists what still works and what
to do.

### Shared Jira Projects

Several TCW projects may keep their tickets in one Jira project; each ticket's
`TCW Project` field says which TCW project it belongs to. When one command
reads several projects, such as `tcw work list --scope down` in a parent,
projects that share one Jira site and Jira project, one account (the same
email and the same token) and one stage mapping (the same status for each
stage) are read with one search, and each ticket is given to the project its
`TCW Project` names. Projects that differ in any of these are read with a
search each. A search is kept only for the rest of that command, or, in the
web app, for the rest of one request; a write to Jira in the same command
or request makes the next search ask Jira again, so it sees the write.

Under the default scope, the web app reads its board with one search, or two while
a tag filter is ticked: one for the tagged items and one for every item, which an
item's `blocks` and `children` are worked out from.

## Work Items and Their Tickets

### Item Folders in Jira Mode

In the repository, each item still has a folder in the work store, named with
the ticket's key and then the title's words, `SHOP-42-refund-a-payment`. The
folder may sit at the top of the work store or inside another item's folder
(a **nested** item); TCW finds a key-named folder at any depth.

The folder's state file, `tcw-work-item.yaml`, holds the line naming the TCW
version that wrote it, the ticket's key (`ticket: SHOP-42`), and any parent or
blocker Jira cannot link. The rest of the folder is the item's documents.

TCW writes the ticket's key alone, so a state file it writes does not publish the
address of your Jira site when item folders are committed to a public
repository; where TCW shows a link to the ticket, it builds one from
`work.jira.site` and the key. This holds for the files `tcw work new` and
`tcw work tickets adopt` write, and for those `tcw migrate` writes from a 3.x
item file whose link is on `work.jira.site` and names the folder's key. A
file written by TCW 4.0.0 holds the link instead
(`ticket: https://example.atlassian.net/browse/SHOP-42`); TCW 4.1 still
accepts it, and it can be changed to the key by hand.

### Adopting tickets

**Adoption** makes a work item out of a ticket somebody wrote in Jira.

`tcw work tickets list` prints the tickets waiting, one key per line, oldest
first; `--json` gives each one's key, summary, status, creation time, reporter,
web address and description. `--limit <n>` prints the first `n` only. By default
these are the tickets of this Jira project at the inbox status with no
`TCW Item` yet. A project can offer more with its own Jira query,
[`work.jira.inbox-query`](../../skills/configure/references/jira.md#workjirainbox-query).
Either way, the list holds only tickets that adopting would accept: in this Jira
project, at the inbox or request status, and not already an item.

`tcw work tickets adopt <KEY>` makes one an item:

```sh
tcw work tickets list
tcw work tickets adopt SHOP-42      # prints shop.work/SHOP-42-refund-a-payment
```

It fills in the ticket's `TCW Project` and `TCW Item`, writes the item's folder,
and moves the ticket to the request status. A ticket further along than the
request status is refused: adopting it would skip stages with no trace. So is
any ticket, with nothing written, while a folder in the work store that you may
not read could hold the one for it. Adopting runs the `request` stage's `post`
hooks, as a move into `request` would, and no `pre` hooks or gates; a project's
`post` hook, such as the
[git example](configuration.md#keeping-git-in-step-with-each-stage-change),
therefore runs for an adopted item. Creating an item with `tcw work new` runs no
hooks.

### Moving an item out of QA

The `qa` decision is kept in Jira: it is the ticket's next
status, not a file. So a bare `tcw work advance` from `qa` is refused, because
TCW cannot read a verdict Jira keeps. Moving on names the target and gives a
reason, which is posted as a comment on the ticket:

```sh
tcw work advance SHOP-42 --to completed --reason "accepted by Dana: every QA plan scenario passes"
tcw work advance SHOP-42 --to implement --reason "rejected by Dana: refunds over 30 days still fail"
```

A rejection's reason is the comment the implementation reads next.

### Ticket Changes by Command

- **`tcw work new "<title>"`** creates the ticket, with its summary, request,
  properties, `TCW Project` and `TCW Item`, then writes the item's folder.
  With `--parent <item>`, the folder is made inside the parent's, and
  `TCW Item` holds the nested full identifier; `--flat` makes it at the top
  of the work folder instead. Standard output is the new
  item's full identifier, or the ticket's key when TCW stopped after creating
  the ticket.
- **`tcw work edit <item>`** changes the ticket's summary, priority, effort,
  complexity, labels and assignee, and its Jira parent and "blocks" links.
- **`tcw work advance <item>`** and **`tcw work discard <item>`** apply a
  Jira transition, and post a comment when the move carries a reason.
- **`tcw work comment <item>`** posts a comment.
- **`tcw work tickets adopt <KEY>`** fills in `TCW Project` and `TCW Item` and
  moves the ticket to the request status.
- **`tcw work move <item>`** and **`tcw work rename <item> <new-name>`** edit the
  `TCW Item` of the item's ticket and of the ticket of every item nested in
  it, then move or rename the folder. They change no other field.

`tcw work show` prints people's display names, and its `--json` their Jira account
IDs; see [Object Keys](cli.md#object-keys).

These commands change only the project they run in, and use only its Jira
settings.
[Changing another project's objects](multi-repo.md#changing-another-projects-objects)
says how to change an item elsewhere, whether or not that project uses Jira.

### Ticket Changes on Move and Rename

`tcw work move` and `tcw work rename` change an item's full identifier, so they
change the `TCW Item` of every ticket whose item's folder moves: the item's own and
those of the items nested in it. TCW first reads each of those tickets, and stops
before any edit when one is missing, or holds a value that is neither the old
full identifier nor the new one. A ticket still holding a TCW 3.x value stops
it with exit code 3, `<KEY> still holds a TCW 3.x TCW Item; run 'tcw migrate'
in this project first`. It then sets each ticket, and moves or renames the
folder last. A rename keeps the key at the front of the folder's name.

When Jira refuses an edit, or cannot be reached part way, the command stops with
exit code 1 or 5, leaves the folder where it was, and names the tickets it set
and those `still to be set`. A ticket whose edit was sent and never answered
`may or may not have been set`. The message ends with
`run the same command again to finish the move` and the command. Running it
again skips each ticket that already names the new full identifier and finishes
the rest. On success it prints one `<old full id> -> <new full id>` line per
identifier it changed, as in filesystem mode
([the work guide](work.md#moving-and-renaming-an-items-folder) describes moving
and renaming).

### Parents and Blockers Jira Cannot Link

Jira links only tickets on one site. A parent or blocker given to
`tcw work new` or `tcw work edit` becomes a Jira link when it is an item of
this project, or an item of another Jira-mode project whose tickets are on the
same site. Anything else, such as an item of a filesystem-mode project, or of
a project whose tickets are on another site, is **recorded** in the item's
`tcw-work-item.yaml` instead, and the command says so:

```
shop.work/SHOP-42-refund-a-payment's blocker app.work/2026-10-01-checkout is not a ticket on https://example.atlassian.net, so it is recorded in docs/work/SHOP-42-refund-a-payment/tcw-work-item.yaml and Jira shows no link for it
```

**Jira does not show a recorded reference**: a person reading the ticket in Jira
sees no parent or "blocks" link for it. TCW reads it from the folder as the
item's parent or blocker, so `tcw work show` lists it with the item's other
references, and `tcw validate` checks it without contacting Jira. Setting the
parent to a ticket on this site later removes the recorded one; `--parent ''`
removes both. The web app's create form accepts a blocker or parent in another
project the same way, and shows the same sentence as a warning.

## Network Access

Every command that reads or changes an item asks Jira: `new`, `list`, `show`,
`edit`, `advance`, `discard`, `comment`, `move`, `rename`, `tickets`, and
`stage prompt` for a named item. When Jira cannot be reached they
exit with code 5. When `work.jira.site` names a host that answers but is not
a Jira site, so Jira answers "not found" for something every site has, they
exit with code 1 and ask you to check that `work.jira.site` names your Jira
site; a ticket or project that does not exist is still exit code 4.

When a Jira transition has no screen, TCW posts the move's reason as a separate
comment, after the move. If the connection fails while that comment is being
posted, TCW reads the ticket's newest comments to see whether Jira received
it, and says nothing if it did. Otherwise the move stands and the command
exits with code 6: either the note was not posted, or, when the comments
cannot be read either, it may have been, and you should read them with
`tcw work show <item>` before adding it with `tcw work comment`.

These work offline: `tcw validate` without `--remote`, which never calls Jira;
`tcw work lifecycle`, `tcw work docs` and `tcw work tags`; `tcw work path`, for
an item too; and `tcw work stage prompt <stage>` with no item. A `tcw://` link to a work item is
checked offline too, by whether the item's folder exists.

## Migration of TCW 3.x Tickets

In 3.x, `TCW Item` held the project's ID and the folder name joined by a
slash, such as `shop/SHOP-42-refund-a-payment`; in 4.0 it holds the full
identifier. Until a ticket's value is converted, `tcw work list` leaves the ticket
out, with one warning that names the keys of such tickets, and
`tcw validate --remote` reports each one as an error. That happens after a
`tcw migrate --no-jira` run, which converts the files only, and after a run that
stopped part way through the tickets.

`tcw migrate` converts them: it edits the `TCW Item` of each ticket in the
project's Jira project whose `TCW Project` names it and that still holds a 3.x
value, whatever the ticket's status, and changes no other field. Running it again
edits the tickets still left, and `--dry-run` lists them and changes nothing.

**Converting the tickets affects everyone who shares that Jira project**: anyone
still using TCW 3.x stops seeing them. Convert them only when everybody upgrades
together. The
[migration guide](../upgrading/migration-guide-3.X-to-4.0.0.md#jira---no-jira-and-converting-the-tickets-last)
walks through the whole move.

In 3.x, a project's entry for another project could also carry a `jira` block,
used to create tickets in that project from here. In 4.0 there is no such
block, and `tcw migrate` drops it from the configuration and reports it. The
item is made in the other project instead, with
[`tcw -C`](multi-repo.md#changing-another-projects-objects).

## Limits

- **Jira Cloud only.** Self-hosted Jira (Server and Data Center) is not
  supported.
- **Two people adopting the same ticket at the same moment** are not kept
  apart: TCW takes no lock in Jira. Agree who sorts the inbox, and check the
  ticket with `tcw work show` afterwards if you are unsure.
- **Team-managed Jira projects** may have no priority field. Items then have
  no priority, and `tcw work show` prints it empty.
- **Transition screens.** TCW fills in only the comment on a Jira transition's
  screen; a Jira transition whose screen requires anything else cannot be used by
  TCW.
- **One issue type and one status per stage.** A Jira-mode project creates
  its items' tickets of one configured issue type (a part made under another
  item takes the child type Jira's hierarchy gives it), and every enabled
  stage maps to its own status, shared by every type's workflow, so
  `tcw work advance` always moves the ticket.
  Only `spec`, `plan`, `review`, `qa` and `postmortem` can be turned off, and
  a turned-off stage is skipped, not kept in files. There is no way to keep
  some stages local while the ticket stays where people left it, to map
  stages differently for different issue types, or to have a
  filesystem-mode item take its request from a ticket or comment on it.
  A team whose workflows cannot change keeps its projects in filesystem
  mode, and writes the ticket's key in the item's request (and copies what
  the ticket needs back by hand). The two TCW fields are needed only in Jira
  mode. Loosening these limits belongs to the work-system overhaul planned
  for TCW 5.0; 4.0 keeps the requirements 3.x had.
