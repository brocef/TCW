# Spec — Say why a store below a closed folder cannot be read, and let no rename pass over it

## Capability changes

None: no record describes these cases.

## Reproduction

On 2026-12-18, with the code of `main`.

Each with a folder this user may not open (mode 000, or 444 in the third).

1. `app` declares its taxonomy in a repository whose clone, at `checkout`, is closed. `tcw validate` says the clone "already exists and is not a clone; move it aside". `tcw capabilities rename billing charging` exits 0, and a term in that clone keeps a link to `billing`.
2. `docs/taxonomy` is a link to a closed folder, and a capability names a Subject. `tcw validate` prints "docs/taxonomy: cannot be read" and, for the capability, "Subject and Feature not checked: <the folder the link leads to>: cannot be read".
3. A hidden folder in `docs/taxonomy` with mode 444 holds two YAML files. `tcw validate` prints "not a regular file" for each.

## Problem

`closed_stores` (`tcw/store/fs.py`) asks whether the folder of a store is closed, and for a store in a declared repository it can only ask when the store opens. With a closed folder above the store, `resolve_store` finds nothing there, so it goes on to "is not a clone" or "has no store at", and `closed_stores` passes over the failure. `unreadable_records` (`tcw/rewrite.py`), which stops a rename, then knows nothing of the store.

`_taxonomy_failure` (`tcw/validate.py`) compares the finding's place with the store's resolved folder, which is not how a link was reported. `_file_findings` reads each file by itself and does not ask about its folder.

## Goals

- A rename or a move refuses while a store it would have to rewrite is below a closed folder.
- `tcw validate` gives the true reason, once.

## Non-goals

- A store that was never fetched. It is not on this machine, and a rename goes on as today. The same holds for a clone below a closed folder of its own: whether it was fetched cannot be known, and TCW-208 decided that this is `unresolved` and no error.
- Folders closed inside a store: TCW-256 covers them.

## Design

1. `resolve_store`, where it finds the declared repository's clone without a store, asks `closed_folder` first, of the clone and of the store's folder in it. A closed one is a `StoreDeclarationError` that says "<folder> cannot be read: <why>".
2. `closed_stores` also asks about the places a declared repository's store could be when the store does not open: the folder where this project would find its checkout of that repository if every folder were open (the same entries, in the same order, as finding the store uses), the store's folder in it (a checkout that can be entered is not closed, though its names cannot be listed, since whether it holds the store can be seen), the clone's folder, and the store's folder in that. The first closed one is the answer.
3. `_taxonomy_failure` also compares the finding's place with the folder as configured, or the default.
4. `_file_findings` reports a folder whose files cannot be opened once, "cannot be read", and none of its files.

## Abstraction litmus test

No new operation. Permissions on folders belong to the filesystem adapter.

## Use cases

- **UC-4 (many repositories), S-4 (clones) and S-8 (half-finished states):** a store in another repository's checkout.

## Acceptance criteria

1. The declared repository's clone is closed: `tcw validate` says it cannot be read, and neither "is not a clone" nor "has no … store at". It exits 1.
2. The same clone, and the same with a closed checkout that a manifest places: `rename` and `move` refuse, name the folder, and write nothing.
3. A repository that was never fetched: `rename` goes on, as today.
4. A clone that is open and has no `.git`, or no store: the messages are today's.
5. `docs/taxonomy` is a link to a closed folder and a capability names a Subject: one error says why.
6. A hidden folder with mode 444: one error, naming the folder.

## Risks

A rename that went through before is refused. It left references behind, so that is the purpose.
