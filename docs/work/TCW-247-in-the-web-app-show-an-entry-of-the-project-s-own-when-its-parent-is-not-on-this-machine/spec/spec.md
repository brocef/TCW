# Spec — In the web app, show an entry of the project's own when its parent is not on this machine

## Capability changes

Changed: `tcw.capabilities/web` and `tcw.capabilities/web/editing`. The second says that a request is answered with `503 Service Unavailable` when inherited content cannot be read.

## Reproduction

Checked on 2026-12-18 on main (`dfff08322`), in a project `app` whose parent `core` is missing:

- `tcw capabilities show own-cap` prints the entry with "partial: inherited content could not be read", warns, and exits 0.
- `tcw capabilities set own-cap --status Supported` changes it and exits 0.
- `GET /api/capabilities/own-cap` answers 503 `inherited-unavailable`, and the page says "Failed to load".

## Problem

The server finds the entry as the command line does (`show_row`, then `find_tree`, which reads the project's own declaration when the view cannot be built). It then reads the entry a second time for its revision (`_shown` in `tcw/serve/records.py`), through `get_term_detail` and `get_capability_detail` (`tcw/store/fs.py`, lines 3024 and 3946). Those need the project's whole view, and raise.

TCW-112 Design 4.5 chose the 503 for any request that raises `InheritedUnavailable`. Its Design 3.4, "reading the project's own objects never stops for inherited content", was applied to the command line and not to this route.

The page needs no new part: it already prints the "partial" line for a record marked so (`OverridesLine`, `content-views.tsx`).

## Goals

- An entry of the served project opens in the web app when its parent is missing, marked partial, with the reason.
- It can be edited there wherever the command line can change it.

## Non-goals

- An entry the project only inherits: there is nothing of it on this machine, and the answer stays 503.
- The wider scopes (TCW-248).

## Design

**D1. The detail of an own entry.** `get_term_detail` and `get_capability_detail`, for an object the project owns, read its own declaration alone when the view cannot be built: the record is marked `partial`, as `show` marks it. The revision then covers the project's own files.

**D2. The revision differs between the two states.** When the parent comes back while the page is open, the revision is computed over more files and no longer matches, so a save is refused as stale and the page offers to load the entry again. That is right: the page showed something else.

**D3. Saving.** A capability's save needs no view beyond its revision (D1). A term's save checks that a Feature names at least one vocabulary entry, on the combined term. Without the view:

- when the project's own declaration holds both the kind and the vocabulary, or the kind is not Feature, the check runs on it;
- when the edit changes the kind or the vocabulary and the answer depends on what is inherited, the save is refused with the message that names the missing project, 503 as today;
- an edit of other fields is allowed, as it cannot change the answer.

The same holds for what the vocabulary names (added at review): an entry there must be a Vocabulary entry, and when its own declaration gives no kind, only the missing project can tell, so the save is refused.

**D4. The reason.** The answer carries `unavailable`, the message the command line prints as its warning, and the page shows it under the "partial" line. It says what is missing and how to get it.

## Abstraction litmus test

No new operation. `get_term_detail` and `get_capability_detail` gain the rule that `show` has had since TCW-112: an object read from its own declaration. Taxonomy and capabilities are files of the repository in both backends.

## Use cases

- **UC-6** (a related project that is not on this machine) is the case. Its first requirement, that reading the project's own taxonomy and capabilities still works, is now met for single entries in the web app. Its known gap naming this item is removed.
- **S-3:** the same with work kept in Jira; the two axes do not depend on it.
- **S-4, S-7:** the revision check keeps its promise when the parent appears between reading and saving (D2).
- The checklist: the change writes only the served project's own files, and fetches nothing.

## Acceptance criteria

With `app` as above, holding a capability `own-cap`, a term `widget`, and `shared/pay`, which overrides one of `core`'s:

1. `GET` of each answers 200 with `"partial": true`, no `overrides`, and `unavailable` naming `core`. The record equals what `show --json` prints.
2. The page shows the entry, "partial: inherited content could not be read" and the reason, and no "Failed to load".
3. Saving a field or the description of `own-cap`, and the description or a label of `widget`, writes it, answers 200 with the new revision, and a second save with that revision works. A save with an old revision is refused with 409.
4. For an entry that overrides one of `core`'s, a revision read without `core` is refused as stale once `core` is back, and the other way round. An entry that overrides nothing has the same revision in both states, since it is the same text.
5. A Feature whose own declaration has both kind and vocabulary can be saved, and emptying its vocabulary is refused as today. Changing the kind or vocabulary of an own term that does not set both is refused with 503 naming `core`, and nothing is written. Changing its description is saved.
6. `GET` of an entry that only `core` has answers as before: 404 by its path alone, as the command line exits 4, and 503 by `core`'s full identifier or under `scope=up`.
7. With `core` present, every answer is as before and has no `unavailable`.

## Risks

- Someone may edit an override without seeing what it overrides. The page says so in amber, and the command line allows the same.
