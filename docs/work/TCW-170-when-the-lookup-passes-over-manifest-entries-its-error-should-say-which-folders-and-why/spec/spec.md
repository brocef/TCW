# Spec — Say which manifest entry the lookup passed over, and why

## Capability changes

Changed: `cli/find-a-projects-folder-from-its-id`, which says what the error names.

## Problem

Two errors of the project lookup (`tcw/store/project.py`) leave out what they know.

1. The manifests of related projects are read last, and an entry there that names a wrong folder is passed over (`_answer`). When nothing else finds the project, the error says "no manifest lists it". Reproduced: the manifest of `side` lists `core` at a folder that holds other files, and `tcw project path core` in `app` still says that no manifest lists it.
2. In a linked worktree, a relative path that leaves it is read where it lands only when a checkout of the entry's repository is there (`read_as_written`). Otherwise it is read beside the main checkout. When a checkout is there and none of its remotes names the repository, the error names only the folder beside the main checkout. Reproduced: "places it at …/f/core, which is a TCW 3.x project … run 'tcw migrate' in it", while the checkout the person meant, `…/f2/core`, needs only its remote. `tcw validate` already says this for a store's path (`passed_over_message`).

## Goals

- An error that follows a passed-over entry or folder names it and says why.

## Non-goals

- Which entry or folder is used.
- A whole manifest that cannot be read and is reached only in passing. Its problem is reported in its own project, and nothing is known of what it lists.
- A warning when the folder beside the main checkout is the right project: nothing failed.

## Design

1. `_answer` keeps the problem of each entry it passes over. When every entry is passed over, the error's remedy starts with them: "one entry was passed over: the entry for '<id>' in `<manifest>` places it at `<folder>`, which …; no folder next to `<project>` or enclosing it declares it; correct that entry, or add one to …". An entry whose folder is only missing, or holds an older copy of the project, is still the one the error is about, as today: fetching or migrating is what helps there. With none, the words are today's.
2. `_entry_answer` adds to its message, whether the folder is wrong or not there, where the path lands and why that is not read: "its path leads to `<landing>`, but no remote of the checkout there names the repository the entry declares, `<url>`, so it is read beside the main checkout; if the project at `<landing>` is the one meant, add that repository's remote to its checkout, or correct the remote's URL". `passed_over` decides, as for a store, and one function writes the sentence for both.

## Abstraction litmus test

No new operation: finding a project's folder on this machine is outside the store interface.

## Use cases

- **UC-3 and UC-4 (several repositories):** an entry in a sibling's manifest.
- **S-4 (copies of a checkout: a linked worktree):** the second error.

## Acceptance criteria

1. `core` is listed only in a related project's manifest, at a wrong folder: the error names that manifest, the folder and the reason, and does not say that no manifest lists it. `tcw project path` and `tcw validate` both say it, with the exit codes of today.
2. Two such entries: both are named.
3. A later entry that finds the project still decides, and nothing is said of the one passed over.
4. In a linked worktree, an entry whose path lands on a checkout with no matching remote: the error names both folders and the repository, for a wrong folder beside the main checkout and for one that is not there.
5. A path that lands on nothing, or on no checkout: the words are today's.
6. The store's sentence does not change.

## Risks

A long message. It is the only place the reason is known.
