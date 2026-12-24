# TCW — Taxonomy · Capabilities · Work

TCW keeps three things about a software project inside the repository, next to
the code: what the project deals with, what a user can do with it, and what is
being changed. One command-line tool, `tcw`, and an agent plugin for Claude Code,
Codex, and Pi keep all three in step with the code.

| Component        | Answers                                                 |
| ---------------- | ------------------------------------------------------- |
| **Taxonomy**     | What things does this project deal with?                |
| **Capabilities** | What can a user do with those things?                   |
| **Work**         | What are we changing, and where does each change stand? |

## Contents

- [Problem Statement](#problem-statement)
- [Installation](#installation)
    - [Plugin](#plugin)
    - [CLI](#cli)
    - [Cloud Environment Instructions](#cloud-environment-instructions)
- [Using TCW from an AI harness](#using-tcw-from-an-ai-harness)
- [Overview](#overview)
- [Why taxonomy and capabilities live in the repository](#why-taxonomy-and-capabilities-live-in-the-repository)
- [Taxonomy](#taxonomy)
- [Capabilities](#capabilities)
- [Work](#work)
    - [Filesystem](#filesystem)
    - [Jira](#jira)
- [TCW Local Web App](#tcw-local-web-app)
- [Documentation](#documentation)
- [Contributing](#contributing)
- [Reporting problems](#reporting-problems)
- [License](#license)
- [Further Reading](#further-reading)

## Problem Statement

Ask three people at a company with twenty repositories what one of those
repositories does, what a user can do with it, and what is being changed in it
right now. You get three different answers, assembled from four different places:
a ticket tracker that knows about work but not about the product, a wiki whose
glossary was last edited two years ago, a `FOLLOWUPS.md` that only grows, and
design documents that stopped matching the code some time back.

None of those places is wrong on purpose. They drift because none of them sits
next to the code, and nothing makes them move when the code moves.

TCW puts all three in the repository. One commit carries a code change and the
description of what it changed, and a reviewer sees both in the same diff.

## Installation

### Plugin

In **Claude Code**:

```
/plugin marketplace add brocef/TCW
/plugin install tcw
```

Or, in the Claude **web app** or **desktop app**, open the plugin directory, add
`brocef/TCW` as a marketplace, and install `tcw` from it — no terminal needed.

**Then start a new session.** The plugin installs the `tcw` CLI at session start
by installing, from PyPI with `pipx`, the `tcw-cli` release whose version is the
plugin's own, so a plugin update brings the matching CLI. A plugin installed
mid-session cannot run its CLI until the next session begins. That first session
needs network access. It installs over an existing `pipx install tcw-cli` rather than beside it, and
leaves a development checkout (`pip install -e .`) alone. If `tcw` goes missing
anyway, `pipx install tcw-cli` is the whole fix — the **`setup`** skill
carries the cases where it is not. When the `tcw` CLI and the plugin's skills
come from different releases, the session tells you which versions they are and
what to run to line them up; it never stops your work.

In Claude Code 2.1.299 or newer the plugin also shows work items inside Claude Code,
with `/tcw-work-item`. What it shows, and how to turn it off, is in
[Reading work items inside Claude Code](docs/guide/ai-harness.md#reading-work-items-inside-claude-code).
`/tcw-browse` lists the project's work items, terms and capabilities to find one and read it, and TCW's
skills suggest stages and items while you type; see
[Finding items, terms and capabilities](docs/guide/ai-harness.md#finding-items-terms-and-capabilities-inside-claude-code).
It also keeps the questions Claude has asked you above the prompt until you answer them.
`/tcw-questions` lists them; you can type your answers there, and it puts them in the prompt for you to send.
For that it adds two tools and a section to Claude's instructions, and a note to your
messages that Claude Code does not show;
[Claude's open questions in view](docs/guide/ai-harness.md#claudes-open-questions-in-view)
says exactly what, and one setting turns it off.
When Claude asks you to decide on several work items, `/tcw-choices` lets you pick an answer for each from a list; see
[Answering a choice about several items](docs/guide/ai-harness.md#answering-a-choice-about-several-items).
The footer names the work item that a session works on, and `/tcw-progress` shows how it goes there, in
its subagents and in your other sessions; see
[Following work in progress](docs/guide/ai-harness.md#following-work-in-progress).

In **Codex**:

```bash
codex plugin marketplace add brocef/TCW --ref main
codex plugin add tcw@tcw
```

Codex has no session-start hook, so ask the agent to run the **`setup`**
skill — it runs the same install script Claude runs automatically. Every tcw
skill also asks the agent to run the plugin's version check once per session,
which warns when the CLI and the skills come from different releases.

In **Pi**:

```bash
pi install git:github.com/brocef/TCW
```

Add `-l` to install for the current project instead of your personal settings.
For a development checkout, use `pi install /absolute/path/to/TCW`.
Start a new Pi session, then run `/skill:setup` to install or check the `tcw`
CLI. You can also install it yourself with `pipx install tcw-cli`.

TCW itself, `tcw serve` included, does not need Node.js or any of its packages (see
[CLI](#cli) below). Local-path installation uses the checkout directly.

How the three differ is in
[Using TCW from an AI harness](docs/guide/ai-harness.md#harness-differences).
If you write a Claude Code plugin that needs TCW, it can bring TCW along; see
[Making a plugin that needs TCW](docs/guide/depend-on-tcw.md).

### CLI

```sh
pipx install tcw-cli
```

Use this when you want the CLI without an agent harness at all. The PyPI package
is named **`tcw-cli`** because `tcw` was taken by an unrelated project; the
command it installs is still `tcw`.

Requires **Python ≥ 3.11** (its only runtime dependency is PyYAML); every
command, `tcw serve` included, runs on Python alone. Released wheels carry the
prebuilt web assets, so there is no frontend build step and no network needed
after install.

### Cloud Environment Instructions

A cloud agent session — Claude Code on the web, a Codex cloud task, a CI job —
starts from a clean image and is thrown away when it ends, so a `tcw` you install
by hand is gone by the next one. Install it as part of the environment's own
setup, and every session gets it without anyone remembering to.

**Claude Code on the web.** Add a script to your repository:

```sh
#!/usr/bin/env bash
# Make `tcw` available in a disposable agent container.
# Exit 0 on every path — a session must start even when this cannot finish.
set -u

command -v tcw >/dev/null 2>&1 && exit 0

# pipx where it exists; otherwise install into the container's own interpreter.
# That is the right answer *here* and nowhere else: the container is disposable
# and single-purpose, so there is no user environment to damage.
if command -v pipx >/dev/null 2>&1; then
    pipx install tcw-cli >/dev/null 2>&1 || echo "tcw: pipx install tcw-cli failed"
elif ! python3 -m pip install tcw-cli >/dev/null 2>&1 &&
    ! python3 -m pip install tcw-cli --break-system-packages >/dev/null 2>&1; then
    echo "tcw: pip install tcw-cli failed — the tcw CLI is not available."
fi

# An install that landed outside PATH is installed and unusable. $CLAUDE_ENV_FILE
# is the harness's own channel for repairing that.
if ! command -v tcw >/dev/null 2>&1 && [ -n "${CLAUDE_ENV_FILE:-}" ]; then
    userbin="$(python3 -m site --user-base 2>/dev/null)/bin"
    [ -x "$userbin/tcw" ] && echo "export PATH=\"$userbin:\$PATH\"" >>"$CLAUDE_ENV_FILE"
fi

exit 0
```

Then wire it to `SessionStart` in your repository's `.claude/settings.json`:

```json
{
    "hooks": {
        "SessionStart": [
            {
                "hooks": [
                    {
                        "type": "command",
                        "command": "\"${CLAUDE_PROJECT_DIR}\"/scripts/tcw_session_setup.sh"
                    }
                ]
            }
        ]
    }
}
```

Three things make the difference between a hook that helps and one that wastes a
session:

- **Exit 0 on every path, and print only on failure.** A hook that fails the
  session start over a missing CLI has cost more than the CLI was worth.
- **Print to stdout.** Claude Code adds a `SessionStart` hook's stdout to the
  agent's context, where it will be read; stderr becomes a transcript notice
  nobody sees.
- **Check for `tcw` first.** The hook runs every session, including the ones
  where a previous install is still there.

**Codex cloud.** A Codex cloud environment does not read a hook from your
repository. Its install steps go in the environment's **setup script**, which you
set in the environment's settings. Two things differ from Claude Code:

- **The setup script has internet access; the agent does not, by default.**
  Install `tcw` in the setup script, not by asking the agent to do it later.
- **The setup script runs in its own shell**, so an `export` there never reaches
  the agent. Repair `PATH` by writing to `~/.bashrc` instead.

```sh
if ! command -v tcw >/dev/null 2>&1; then
    if command -v pipx >/dev/null 2>&1; then
        pipx install tcw-cli
    else
        python3 -m pip install tcw-cli || python3 -m pip install tcw-cli --break-system-packages
    fi
fi

# An install that landed outside PATH: make the agent's shell find it.
userbin="$(python3 -m site --user-base 2>/dev/null)/bin"
if ! command -v tcw >/dev/null 2>&1 && [ -x "$userbin/tcw" ]; then
    echo "export PATH=\"$userbin:\$PATH\"" >>~/.bashrc
fi
```

**If your project has related projects, or a store in another repository**,
the container holds only the repository it cloned, so those are named but
absent. Run `tcw project provision` after the install: it clones each related
project and each store that the project's manifests name with a repository and
that this machine does not have, into the folder the manifest gives, and does
nothing on a machine that already holds them. A **manifest**,
`.tcw/tcw-manifest.yaml`, is the file that says where each related project is.
See [Related projects](docs/guide/multi-repo.md).

Installing the **plugin** in a Claude Code session is a separate step from
installing the CLI, and only needed where the harness does not carry your plugins
in: append `claude plugin marketplace add brocef/TCW` and
`claude plugin install tcw@tcw` to the same script, guarded on `command -v claude`.

## Using TCW from an AI harness

With the plugin installed, you use TCW by asking an agent. In Claude Code:

```
/tcw:setup start using TCW in this repository
/tcw:commands-plan-work Let customers export their invoices as PDF
/tcw:commands-drive-work-to-completion <item>
```

`<item>` is the work item's identifier, as `tcw work list` prints it.

[Using TCW from an AI harness](docs/guide/ai-harness.md) goes through the
everyday workflows, lists every skill and agent, and says what differs in Codex
and Pi.

## Overview

TCW describes a project along three axes. **Taxonomy** is the project's
vocabulary and its features. **Capabilities** are the things a user can do,
each with a status. **Work** is the set of changes being made, each moving through
a series of stages. The three link by one-directional pointers: a capability
names the taxonomy entries it involves, and a work item names the capabilities
it changes. None of them copies another's content.

A repository adopts TCW with one command:

```sh
tcw project new --id my-project                # all three axes
tcw project new --id my-project taxonomy work  # …or only some of them
```

That writes `.tcw/tcw-config.yaml` and creates the folders under `docs/`.
`tcw validate` then checks every file, reference and link, and exits non-zero on
any error, so it works as a check in CI.

**The CLI enforces the rules; the agent plugin supplies the judgment.** Which
stage moves are allowed, references that must resolve, and the checks before an
item can be completed are enforced by `tcw` itself. Deciding what a request
means, writing a spec, or judging whether work is finished is what the plugin's
skills guide an agent through.

**Many repositories, one model.** A project can inherit taxonomy, capabilities
and configuration from other projects, in the same repository or in others. See
[Related projects](docs/guide/multi-repo.md).

## Why taxonomy and capabilities live in the repository

The product's description, its vocabulary, its features and what its users can
do, changes in the same commit as the code that changes it. A reviewer sees both
in one diff, and the `implement` stage is where the description is changed, by
whoever writes the code.

Because the description is files in the repository, any commit shows the
product as it was at that moment. Anyone can read it, with nothing more than a
file viewer, at any point in the project's history.

That also means documentation could be generated from it: for example,
a knowledge base that updates with every change and lets a reader pick any
point in time to see the product as it was then. TCW does not do this today; the
terms and capabilities are kept in a form that would allow it.

Tickets describe changes, and are short-lived; terms and capabilities describe
the product, and last. So they are never stored in Jira, whichever backend a project
uses for its work items.

## Taxonomy

The project's language. **Vocabulary** entries are its basic terms, such as
`Invoice` or `Customer`; **Feature** entries are the parts of the product that
work on them.

In `bookshelf`, the project of [the unary example](examples/unary/README.md),
adding a term and a feature and listing the terms prints this. These commands
write files, so run them in a copy of the example
([how the samples were run](examples/README.md#samples-in-the-guides)):

<!-- tcw-example: unary/bookshelf -->

```console
$ printf 'A book a member gives to the shelf.\n' | tcw taxonomy add Donation
wrote docs/taxonomy/donation/tcw-taxonomy.yaml
wrote docs/taxonomy/donation/description.md
bookshelf.taxonomy/donation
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
bookshelf.taxonomy/member
bookshelf.taxonomy/shelf
```

More in [Taxonomy and Capabilities](docs/guide/taxonomy-and-capabilities.md).

## Capabilities

What a user can do, such as "Download an invoice as PDF". Each capability has a
**status**, which says what the product does today: `Supported`, `Partial`,
`Missing`, `Blocked` or `Omitted`. A parent project can also mark one
`Delegated`: each project that inherits it sets its own.

In the same `bookshelf` project ([the unary example](examples/unary/README.md)),
in a copy, adding a capability, listing the missing ones and changing its
status:

<!-- tcw-example: unary/bookshelf -->

```console
$ printf 'A member asks the desk for a book by its title.\n' | tcw capabilities add lending/request-a-book "Request a book" --status Missing
wrote docs/capabilities/lending/request-a-book/tcw-capability.yaml
wrote docs/capabilities/lending/request-a-book/description.md
bookshelf.capabilities/lending/request-a-book
$ tcw capabilities list --status Missing
bookshelf.capabilities/lending/request-a-book
bookshelf.capabilities/lending/reserve-a-book
$ tcw capabilities set lending/request-a-book --status Supported
wrote docs/capabilities/lending/request-a-book/tcw-capability.yaml
```

More in [Taxonomy and Capabilities](docs/guide/taxonomy-and-capabilities.md).

## Work

Every change being made to the project is a **work item**: a folder that holds
the change's documents and moves through these stages.

```mermaid
%%{init: {"themeVariables": {"edgeLabelBackground": "#b45309", "textColor": "#ffffff"}}}%%
flowchart LR
    inbox("inbox"):::stage
    request("request"):::stage
    spec("spec"):::optional
    plan("plan"):::optional
    implement("implement"):::stage
    review("review"):::optional
    qa("qa"):::optional
    completed("completed"):::terminal
    discarded("discarded"):::terminal
    postmortem(["postmortem<br/><i>worked alongside, never moved into</i>"]):::side

    inbox --> request --> spec --> plan --> implement --> review --> qa --> completed
    review -.->|rejected| implement
    qa -.->|rejected| implement
    completed -.- postmortem

    classDef stage fill:#1d4ed8,stroke:#93c5fd,stroke-width:2px,color:#ffffff
    classDef optional fill:#1d4ed8,stroke:#93c5fd,stroke-width:2px,stroke-dasharray:5 4,color:#ffffff
    classDef terminal fill:#1d4ed8,stroke:#93c5fd,stroke-width:4px,color:#ffffff
    classDef side fill:#6b7280,stroke:#d1d5db,stroke-width:2px,stroke-dasharray:5 4,color:#ffffff
    linkStyle default stroke:#d97706,stroke-width:2px
```

Dashed boxes are stages a project can turn off; an item then moves straight
past them. Any item can be moved to `discarded`, with a reason.

In a copy of `bookshelf` ([the unary example](examples/unary/README.md)),
creating an item, moving a checked-in item from `request` to its next stage,
and listing the unfinished items:

<!-- tcw-example: unary/bookshelf -->

```console
$ printf 'Members leave books on the shelf for others to borrow.\n' | tcw work new "Accept donated books"
created docs/work/2026-12-11-accept-donated-books/
wrote docs/work/2026-12-11-accept-donated-books/tcw-work-item.yaml
wrote docs/work/2026-12-11-accept-donated-books/request/request.md
bookshelf.work/2026-12-11-accept-donated-books
$ tcw work advance 2026-12-10-email-a-reminder-before-a-loan-is-due
wrote docs/work/2026-12-10-email-a-reminder-before-a-loan-is-due/tcw-work-item.yaml
spec
next: before working the `spec` stage, load its instructions in full with `tcw work stage prompt spec bookshelf.work/2026-12-10-email-a-reminder-before-a-loan-is-due` (where the TCW plugin is installed, the `stage-prompt` skill).
$ tcw work list
bookshelf.work/2026-12-10-email-a-reminder-before-a-loan-is-due
bookshelf.work/2026-12-10-fix-renewals-counting-the-wrong-day
bookshelf.work/2026-12-10-let-members-donate-books
bookshelf.work/2026-12-10-renew-a-loan-online
bookshelf.work/2026-12-10-reserve-a-book
bookshelf.work/2026-12-10-reserve-a-book/2026-12-10-notify-a-member-when-a-reserved-book-is-back
bookshelf.work/2026-12-10-search-by-author
bookshelf.work/2026-12-10-show-a-book-s-shelf-on-its-page
bookshelf.work/2026-12-11-accept-donated-books
```

A project keeps its work items in one of two places. Specs, plans, taxonomy and
capabilities are in the repository either way.

### Filesystem

The default: everything about an item is a file in the repository. More in
[The Work component](docs/guide/work.md).

### Jira

Jira keeps the request, the status and everything else people outside
engineering read or change. More in [Using TCW with Jira](docs/guide/jira.md).

## TCW Local Web App

`tcw serve` starts a local web app for reading and editing the project it is run
in. It needs nothing else installed, and works offline.

More in [Local Web App](docs/guide/web-viewer.md).

## Documentation

| Document                                                             | Covers                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                 |
| -------------------------------------------------------------------- | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| [Using TCW from an AI harness](docs/guide/ai-harness.md)             | The everyday workflows through the plugin's skills, every skill and agent, and how Claude Code, Codex and Pi differ                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                    |
| [The Work component](docs/guide/work.md)                             | Work items, their stages and folders, nesting, renaming and moving items, and every `tcw work` command, for both backends                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                              |
| [Using TCW with Jira](docs/guide/jira.md)                            | The Jira backend: who owns what, writing and following tickets, setting up, statuses, adopting tickets, QA on the ticket                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                               |
| [Configuration](docs/guide/configuration.md)                         | `.tcw/tcw-config.yaml`: where to keep your own prompt files and hook scripts, what a parent passes down, personal configuration and environment variables, stage bindings, how hooks run, documentation entries, and the opt-in git example                                                                                                                                                                                                                                                                                                                                                                                            |
| [The command line](docs/guide/cli.md)                                | What every command prints on standard output and standard error, `--scope`, `--project` and `-C`, full identifiers, and the exit codes                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                 |
| [Taxonomy and Capabilities](docs/guide/taxonomy-and-capabilities.md) | Declaring vocabulary, features and capabilities, from a request to the ledger, renaming and moving them, drift, and inheriting and overriding both                                                                                                                                                                                                                                                                                                                                                                                                                                                                                     |
| [Related projects](docs/guide/multi-repo.md)                         | Parents and children, manifests, finding a related project, working in another project with `-C`, stores in another repository, and `tcw project provision`                                                                                                                                                                                                                                                                                                                                                                                                                                                                            |
| [Linking and validation](docs/guide/linking-and-validation.md)       | `tcw://` references between objects, and `tcw validate` as a CI check                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                  |
| [Local Web App](docs/guide/web-viewer.md)                            | Everything about `tcw serve`                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                           |
| [Making a plugin that needs TCW](docs/guide/depend-on-tcw.md)        | For authors of Claude Code plugins: naming TCW as a dependency, which versions to accept, and what your users do first                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                 |
| [Configuration reference](skills/configure/SKILL.md)                 | Every configuration key, and which ones a person may override                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                          |
| [The abstraction rules](.tcw/prompts/lifecycle/abstraction.md)       | Why every operation must work for a backend that is not a filesystem, in full                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                          |
| [Release notes](docs/release-notes/)                                 | What changed for users in each version                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                 |
| Migration guides                                                     | Upgrading across a breaking release: [3.x → 4.0](docs/upgrading/migration-guide-3.X-to-4.0.0.md), [0.10 → 0.11](docs/upgrading/migration-guide-0.10.X-to-0.11.0.md), [0.12 → 0.13](docs/upgrading/migration-guide-0.12.X-to-0.13.0.md), [0.14 → 0.15](docs/upgrading/migration-guide-0.14.X-to-0.15.0.md), [0.15 → 0.16](docs/upgrading/migration-guide-0.15.X-to-0.16.0.md), [0.21 → 1.0](docs/upgrading/migration-guide-0.21.X-to-1.0.0.md), [1.x → 2.0](docs/upgrading/migration-guide-1.X-to-2.0.0.md), [2.4 → 2.5](docs/upgrading/migration-guide-2.4.X-to-2.5.0.md), [2.8 → 3.0](docs/upgrading/migration-guide-2.8-to-3.0.0.md) |

Every command also has `--help`.

## Contributing

Working on TCW itself (setting up a checkout, running the tests, how work is
tracked in this repository, measuring the skill layer and releasing) is
described in [`CONTRIBUTING.md`](CONTRIBUTING.md).

## Reporting problems

File bugs and suggestions on
[GitHub issues](https://github.com/brocef/TCW/issues). With the plugin installed,
the `extras-report` skill gives you a ready-to-fill template.

## License

Apache License 2.0; see [`LICENSE`](LICENSE).

## Further Reading

- [`AGENTS.md`](AGENTS.md): the working rules for contributing. Read it first.
- [`.tcw/prompts/lifecycle/abstraction.md`](.tcw/prompts/lifecycle/abstraction.md): the rule that
  keeps TCW's model independent of the filesystem, in full.
- `tcw work list`: what is being changed in this repository right now.
