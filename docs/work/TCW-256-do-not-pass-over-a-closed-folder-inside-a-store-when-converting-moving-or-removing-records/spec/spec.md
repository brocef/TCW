# Spec — Do not pass over a closed folder inside a store when converting, moving or removing records

## Capability changes

Changed: `tcw.capabilities/cli/validate-a-project`, which will say that a folder inside a store that may not be read is an error.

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
- `tcw taxonomy rm` of a term that a capability in a closed folder elsewhere may name.
- `tcw migrate`, which reads 3.x stores with its own code.

## Design

1. `Walk` gets `closed`: each folder the user may not list or enter, the topmost only.
2. `tcw validate` reports each as one error, "cannot be read, so what it holds is not checked", in place of the warning. In all three stores.
3. `convert-records` refuses with a line for each.
4. A move or rename of any object refuses when there is one in any of the three stores, through `unreadable_records`.
5. `rm` refuses when there is one inside the object's folder, a hidden one or one in `resources/` included, since all of it would be deleted.
6. `_taxonomy_failure` recognizes the finding by what it is about, not by a path in its text.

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
6. 1 to 5 hold on Python 3.11, 3.12 and 3.14.

## Risks

- A project with a folder closed on purpose can no longer rename anything in these stores until it is opened. A folder in a store that TCW may not read is not a setup the use cases know.
- One more question to the file system for each folder of a walk.
