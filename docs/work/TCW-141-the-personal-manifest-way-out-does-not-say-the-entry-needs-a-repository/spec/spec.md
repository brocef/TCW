# Spec — Say that an entry that places a clone elsewhere needs a repository

## Capability changes

None: no record describes these words.

## Problem

When `tcw project provision` refuses where another project's manifest places a clone, it suggests an entry in a manifest that is read first (`_way_out`, `tcw/provision.py`). It does not say that the entry needs a `repository`. Entries for one project are never merged, so an entry with a path alone says where the project is and not where to fetch it from, and the next run ends with exit 5. `docs/guide/multi-repo.md` says so; the message does not.

## Goals

- Following the message once is enough.

## Non-goals

- Merging entries.

## Design

Both forms of the suggestion say "add an entry for '<id>', with its path and its repository, to …".

**The sweep.** Two other messages suggest such an entry in `tcw/provision.py`: one for a project that moved while the command ran, whose folder is already here, and one that says "pointing elsewhere", for a project that was just fetched. Neither asks for a fetch, so neither needs a repository. "More than one folder declares it" (`tcw/store/project.py`) also concerns folders that are here.

## Abstraction litmus test

No new operation, and none changes what it does.

## Use cases

- **UC-4, UC-6 and S-5 (personal configuration):** a person who places a workspace's repository somewhere else on their machine.
- Others: none. Only words change.

## Acceptance criteria

1. Both forms of the suggestion name the path and the repository.
2. An entry written as the message says is fetched by the next run.

## Risks

None.
