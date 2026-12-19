# Spec — Name the personal manifest that is read in a linked worktree

## Capability changes

None: no record describes these words.

## Problem

In a linked worktree with no personal manifest, TCW reads the main checkout's (`personal_file`, `tcw/store/project.py:104`). Five messages say to add an entry to `.tcw/tcw-manifest.local.yaml` or name the one in the asking project: "declared by more than one folder", "no manifest lists it", "found at … by the search", "duplicate project id" and three of `tcw/provision.py`. Whoever creates that file in the worktree hides the main checkout's, with every entry in it.

## Goals

- Following the message once settles the error and breaks nothing else.

## Non-goals

- Reading both files.
- The shared manifest, which each worktree has.
- The two texts that give the general rule for an absolute path (`store_location_problem` in `tcw/config.py`, `_entry` in `tcw/store/manifest.py`). They are made before it is known which project asks, and name the kind of file.

## Design

`personal_manifest(root)` gives the text for the file that is read for the project at `root`. Where that file is in `root`, or there is none anywhere, it is `.tcw/tcw-manifest.local.yaml`, as today. Where it is the main checkout's, it is that file's whole path. Every message that advises such an entry uses it. In `tcw/provision.py`, "in this project" and "in <folder>" follow only the relative form.

## Abstraction litmus test

No new operation: personal files are files on one machine.

## Use cases

- **S-4 (copies of a checkout: a linked worktree) with S-5 (personal configuration).**
- A project that is not in a worktree: no change.

## Acceptance criteria

1. In a linked worktree without a personal manifest, beside a main checkout that has one, each of the messages names the main checkout's file.
2. The same worktree with a personal manifest of its own, or where neither has one: the words are today's.
3. An entry added where the message says settles the error, and the other entries still apply.

## Risks

None. Only words change.
