# Spec — Say which manifest entry settles one project ID found in two folders

## Capability changes

None: no record describes these words.

## Problem

When one command finds a project ID in two folders, it says "duplicate project id 'x' also used by <file>" (`tcw/store/project.py`, `_visit` and `_checked`) and no more. The error beside it, for a search that finds two folders at once, says which entry settles it. The usual cause is the same: two copies of one repository, such as a main checkout and a linked worktree.

## Goals

- A reader with two copies of one project knows what to write, and where.

## Non-goals

- Choosing between the copies. TCW cannot know which is meant.

## Design

The message goes on: "; if both are copies of one project, an entry for 'x' in <project>/.tcw/tcw-manifest.local.yaml (this machine) that places it at <the other folder> makes both lookups use that one".

`<project>` is the one whose link or lookup led to the second folder, and not always the project the command runs in: a project's own personal manifest is what its lookups read first. The neighbouring error can say just "add an entry", since it knows of one lookup only; here an entry in the wrong project would change nothing.

Where no project asked, the message stays as it was. Where `TCW_PROJECT_<ID>` gave the second folder, an entry would change nothing, since the variable is read first: the message names the variable, to be unset or made to name the other folder.

## Abstraction litmus test

No new operation, and none changes what it does.

## Use cases

- **S-4 (copies of a checkout)** and **UC-4:** a repository that is here as a clone and as a worktree.
- Others: none. Only words change.

## Acceptance criteria

1. Where a project and its parent place one ID in two folders, the error names both folders, a personal manifest, and the folder the entry should give.
2. With exactly that entry, the same command no longer reports the duplicate.

## Risks

- If the two are different projects that share an ID, the entry hides one of them. The message says "if both are copies of one project".
