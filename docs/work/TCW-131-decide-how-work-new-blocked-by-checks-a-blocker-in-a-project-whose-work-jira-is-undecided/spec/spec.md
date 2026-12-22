# Spec — Name a blocker in a project whose Jira settings are not here

## Capability changes

Changed: `tcw.capabilities/work/manage-blocking-relations`.

## Problem

`lib` keeps its work items in files. `app` keeps its own in Jira and takes its `work.jira` settings from a parent that is not on this machine. In `lib`, `tcw work new "…" --blocked-by app.work/APP-1-thing` exits 7 and makes nothing, although `APP-1-thing` is there to see in `app`'s work folder.

The command has to know that the blocker exists, and `existing_item` (`tcw/work/open.py`) asks `app`'s backend. Opening that backend needs the Jira settings, though the question, "is this folder one of your items?", does not. `tcw validate` answers it from the folders alone, through `item_folders`.

## Goals

- A project that keeps its work in files can name such an item as a blocker or a parent.

## Non-goals

- A project that keeps its work in Jira. It has to know whether `app`'s ticket is on its own Jira site, since then the reference is a Jira link and not a line in a file. That answer is in the missing settings, so exit 7 stays.
- A blocker named by its ticket key. `app.work/APP-1` still opens the whole backend and exits 7, and the folder's name, which `tcw validate` and a look at the folder give, works instead.
- Naming an item that is not there. That is still refused, with exit 4.

## Design

**D1.** For a full identifier of another project, `existing_item` asks `item_folders`, as `tcw validate` does. For a project that keeps its work in Jira that is a look at its folders, and for one that keeps it in files it is its backend, as today.

**D2.** This holds for each reference a command is about to store: `--blocked-by` and `--parent`, of `new` and of `edit`. It holds too for `tcw work list --parent`, the function's other caller, which only reads. `--unblocked-by` opens no project at all for a full identifier, as in the web app, so a reference that can be added can be removed (added at review).

**D3.** `existing_item` no longer returns a backend. Neither of its callers uses it.

**D4.** Where the Jira backend decides between a link and a line in a file (`_place`, `tcw/work/jira/backend.py`), nothing changes.

## Abstraction litmus test

No new operation. "Is this one of your items?" is already an operation of the backend (`is_item_folder`), and `item_folders` is the reading of it that needs no Jira settings.

## Use cases

- **UC-4** (many repositories, not all of them here) and **UC-6** (a related project that is not on this machine): the case itself. The missing project is a parent of the one named.
- **S-3** (files and Jira side by side): the project that writes keeps files, and the one it names uses Jira.
- **S-8** (offline): no request is made to Jira, before or after.

The checklist: the item is written in the active project alone. The other project is only read.

## Acceptance criteria

1. In `lib`, `tcw work new … --blocked-by app.work/APP-1-thing` exits 0 and records `app.work/APP-1-thing`. The same for `--parent`, and for both with `tcw work edit`.
2. With an item `app` does not have, it exits 4, says `no work item app.work/…`, and writes nothing.
3. In a project that keeps its work in Jira, the same command still exits 7, and no request is made.
4. An identifier whose letters differ in case from the folder's is refused, on macOS and Windows too.
5. With `app`'s settings all here, every result is as today.

## Risks

- `app`'s folder may be there while its ticket was deleted. `tcw validate` has the same limit, and says a missing item later.
