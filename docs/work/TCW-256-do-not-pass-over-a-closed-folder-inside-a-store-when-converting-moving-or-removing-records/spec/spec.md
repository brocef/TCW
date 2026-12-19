# Spec — Do not pass over a closed folder inside a store when converting, moving or removing records

## Capability changes

Changed:

- `tcw.capabilities/cli/validate-a-project` will say that a folder inside a store that may not be read is an error.
- `tcw.capabilities/cli/convert-records-between-layouts`, `taxonomy/remove-a-local-term`, `capabilities/remove-a-capability`, `capabilities/reset-an-override` `work/rename-a-work-item` and `work/adopt-a-jira-ticket` will say that they refuse beside one.

## Problem

`walk` (`tcw/object_folders.py`) is the one place that lists a store. A folder this user may not list or enter comes out of it as an organising folder with nothing in it. So:

- `plan` (`tcw/convert_records.py`) converts the other records and sets `record-layout`, and the closed one stays in the layout the project no longer reads;
- `unreadable_records` (`tcw/rewrite.py`), which stops a move when a record that could name the old identifier cannot be read, does not see it;
- `removal_blockers` (`tcw/object_folders.py`) finds nothing below it, so `rm` deletes files until the closed folder stops it;
- `tcw validate` warns that the folder "holds no TCW object", which is not known.

`tcw validate` also says twice why a closed taxonomy cannot be read, when `taxonomy.path` holds `..` or a link and a capability names a Subject: `_taxonomy_failure` looks for the resolved path in a finding that gives the path as configured.

## Goals

- What cannot be read is said, and nothing is converted, moved or removed beside it.

## Non-goals

- `list`, `show` and `search`, which leave out what they cannot read. `tcw validate` reports it.
- A file that cannot be read, which each of these commands already reports.
- `rm` of a term or capability that one of its own kind in a closed folder elsewhere may name.
- A closed folder whose name starts with a dot. No record is looked for there; only a removal, which would delete it, refuses.
- `tcw migrate`, which reads 3.x stores with its own code.

## Design

1. `Walk` gets `closed`: each folder where an object may be that the user may not list or enter, the topmost only. The walk does not go into one. An object's fixed folders and its `resources/` hold no object but may hold a document with a link to one: the walk names them (`fixed`) without going in, and `unread_folders` lists every folder the user may not read, those at any depth in these included.
2. `tcw validate` reports each as one error, "cannot be read, so what it holds is not checked", in place of the warning. In all three stores. It says nothing else about what is in it, nor that a folder above it holds no object.
3. `convert-records` refuses with a line for each of `closed`, the folders where a record may be.
4. A move or rename of any object refuses when `unread_folders` lists any in one of the three stores, or when a store is closed whole, at its own path or in a checkout of the repository it declares (`closed_stores`): it rewrites references and links in all three. `tcw validate` reports such a checkout too.
5. `rm` and `tcw capabilities reset` refuse when there is one inside the object's folder, a hidden one or one in `resources/` included, since all of it would be deleted. `tcw taxonomy rm` refuses too when a capability that might name the term cannot be read, as `_capability_referrers` already promised.
6. `tcw work tickets adopt` refuses while the walk's `closed` is not empty and no folder for the key was found: the one an interrupted run left may be in there. Before this item a folder of mode 444 showed its names to the walk, and one of mode 000 did not.
7. `_taxonomy_failure` recognizes the finding by what it is about, not by a path in its text.

"May not" is what `os.access` answers, the test that `closed_folder` (TCW-208) also makes.

## Abstraction litmus test

No new operation. The stores of records are files in both modes, and the walk is private to them. For work items, `tcw validate` and the moves ask the same walk.

## Use cases

- **S-8 (half-finished):** a command that would stop half way refuses first.
- **S-12 (Windows):** `os.access` there answers for the read-only attribute alone, so nothing changes.
- **S-6 (unattended runs):** `tcw validate` fails in a checkout with such a folder, where it passed with a warning.
- Others: none.

## Acceptance criteria

With a folder of mode 000, and again of mode 444, inside the taxonomy store:

1. `tcw validate` reports it in one error and exits 1.
2. `tcw project convert-records --to front-matter` refuses, names it and changes no file.
3. `rename` of the term above it, of another term and of a capability refuse, name it and change no file.
4. `rm` of the term above it refuses, names it and changes no file. The same for a closed `resources/` and a closed hidden folder in it.
5. With `taxonomy.path: ../terms` closed and a capability that names a Subject, `tcw validate` reports one error.
6. 1 holds for a folder beside the terms, one in a folder of its own, a `resources/` and an item's `spec/`, with no other finding about it.
7. With the capabilities or the work store closed whole, at its own path or (capabilities) in a checkout of its declared repository, `rename` of a term refuses and changes no file, and `tcw validate` reports the store once.
8. `tcw taxonomy rm` refuses with the capabilities store, or a capability's folder, closed; `tcw capabilities reset` refuses with a closed `resources/` in the override, saying that it cannot be read.
9. A folder at any depth in a `resources/` or a stage folder is reported and stops a rename. A hidden one does neither.
10. `tcw work tickets adopt` of a ticket refuses, writing nothing to Jira or here, while a folder that may hold one for its key is closed.
11. 1 to 10 hold on Python 3.11, 3.12 and 3.14.

## Risks

- A project with a folder closed on purpose can no longer rename anything in these stores until it is opened. A folder in a store that TCW may not read is not a setup the use cases know.
- One more question to the file system for each folder of a walk.
