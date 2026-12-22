# Spec — tcw serve sees a git remote added while it runs

## Capability changes

Changed: `tcw.capabilities/web`.

## Problem

To decide whether a folder is the project a manifest means, TCW compares the repository's address in the manifest with the **remotes** of the checkout found there (the addresses git fetches it from), after applying git's `insteadOf` rules, which rewrite addresses. `_repository_of` (`tcw/store/project.py`) reads both from the checkout's git `config` file and keeps them in `_REPOSITORY_CACHE` for as long as the process lives. For a command that is one run. `tcw serve` runs for days, so a remote or a rule added while it runs is not seen until it is restarted. A page goes on saying that a project cannot be reached after the person did what the message asked. The same rules in the person's own git configuration are read again each time (`_insteadof_rules_of_user`), so the two kinds behave differently.

## Goals

- The next request sees a remote or an `insteadOf` rule added to a checkout's git `config`.

## Non-goals

- Which checkout a folder belongs to. That needs a `git` process for each folder, and it stays cached for the life of the process: a folder that becomes a checkout, or a linked worktree added or removed, is still seen after a restart, as the comment above the caches says.

## Design

**D1.** The git common directory of a folder stays cached for the life of the process. The remotes and rules read from its `config` file are kept for one command, or one request of the server: the same span for which the project's configuration is read once.

**D2.** Outside a command or a request, as in a test, they are read each time.

**D3.** The file's time and size are not used to decide whether to read it again. One advisor preferred that test and one preferred reading once for each request. The second needs no argument about clocks, file systems or a read that failed: whatever went wrong lasts one request.

**D4.** The comment above the caches says which of them needs a restart.

## Abstraction litmus test

No new operation. Reading git's files to place a project is a private detail of the code that finds projects.

## Use cases

- **UC-4** and **UC-7** (projects in several repositories, placed by a manifest that names them): the case itself.
- **S-4** (worktrees share one `config`): the file read is the common directory's, as now.
- **S-7** (several requests at once): each request has its own copy, so none changes another's.
- **UC-1**: nothing changes. A project with no related project never reads it.

The checklist: nothing is written, and no lookup rule changes.

## Acceptance criteria

1. In one server, a request finds a manifest's project unreachable because its checkout has another remote. After `git remote set-url` in that checkout, the next request finds it, with no restart.
2. The same for a `url.<base>.insteadOf` rule added to the checkout's `config`.
3. Within one command, the `config` file of a checkout is read once.
4. `git` is started no more often than today.

## Risks

- One more small file read for each related repository and request.
