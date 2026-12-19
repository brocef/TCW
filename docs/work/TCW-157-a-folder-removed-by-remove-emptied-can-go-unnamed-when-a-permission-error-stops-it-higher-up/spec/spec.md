# Spec — Name every empty folder that was removed, also when the next one cannot be

## Capability changes

None: no record describes these words.

## Problem

`remove_emptied` (`tcw/object_folders.py:789`) removes each folder that a move or a removal left empty, from the deepest up, and returns their names at the end. When a folder higher up cannot be removed for a reason other than holding something, such as a missing permission, it raises, and the names of those already removed are lost. `tcw … move` and `rename` (`tcw/move.py:445`) then warn about the one that stopped it and do not name the others. `rm` and `reset` (`tcw/store/fs.py`, `_rm_object`) pass over the error and name none.

## Goals

- Every folder that is gone is named.

## Non-goals

- Removing the folder that refused.

## Design

`remove_emptied` gives each name as soon as its folder is gone, instead of a list at the end. Both callers already go through the names one at a time, so each is printed or recorded before the next folder is tried.

## Abstraction litmus test

No new operation, and none changes what it does.

## Use cases

- **S-8 (half-finished):** what was done before the error is said.
- Others: none.

## Acceptance criteria

1. When `a/b` is removed and `a` cannot be, a move prints the line for `a/b` and then the warning, and `rm` prints `removed …/a/b`.
2. With no error, the same folders are removed and named, in the same order, as before.

## Risks

- A caller that does not go through the names removes nothing. There are two callers, and both do; the function's description says it.
