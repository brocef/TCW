# Spec — tcw show of an orphaned override says that it declares no name

An **override** is a record in one project that changes some fields of the record a parent project has at the same path. It is **orphaned** when the parent's record is moved or removed.

## Capability changes

Changed: `tcw.capabilities/taxonomy/read-a-term` and `tcw.capabilities/capabilities/read-a-capability`.

## Reproduction

Checked on 2026-12-22 on main (`338fc8a7e`). `app` has `parents: [core]` and overrides the term `invoice` with a description alone. After the folder is renamed to `old-invoice`, a path `core` does not have:

- `tcw taxonomy show old-invoice` prints `name: Old Invoice` and exits 0. No file holds that name.
- `tcw validate` reports the same record: `app.taxonomy/old-invoice is incomplete: it overrides nothing, and has no name; if it overrode an object that moved or was removed, complete it or remove it`.

## Problem

`_record` builds a name from the folder's when none is declared, in `tcw/store/fs.py:2692` for terms and `:3356` for capabilities. `show` prints it as though the record held it. The person looking at the record is not told that anything is wrong with it, and the name hides the best clue.

## Goals

- `show` says that the record declares no name, and that it overrides nothing.

## Non-goals

- `add`, which still makes a name from the path when none is given, and writes it to the file. Its help stays true.
- `list`, `search` and the web app's headings, which need something to print. `tcw validate` finds such records.
- `list --json`, which keeps the made-up name too. A list is for finding records, and `show` or `tcw validate` says what is wrong with one.
- The web app's data. The new key is not sent to it.
- Completing or removing the record.

## Design

**D1.** A record read whole, which overrides nothing and lacks a part a complete one has (`missing_parts`, `tcw/store/base.py`), carries the names of those parts: `name`, `Status` for a capability, `description.md`.

**D2.** The text of `show` prints `name: (none declared)` when `name` is among them, and the sentence `tcw validate` uses goes to standard error as a warning. The exit code stays 0: the record was found and shown.

**D3.** `--json` gains the key `missing`, a list of those parts, in `show` alone and only when there are any, as `partial` is given. `name` stays the text it is today, so a script that reads it does not break in a 4.x release.

**D4.** A record shown `partial`, because a parent is not on this machine, may take its name from that parent, so nothing is said to be missing. When it declares no name, the text prints `name: (not known: inherited content could not be read)`. JSON already says `partial`.

## Abstraction litmus test

No new operation. "Which parts are declared" is a fact about the record, which any store can give.

## Use cases

- **UC-2, UC-3, UC-4, UC-7** (a project that builds on another): the case itself. The parent may be in another repository, and its change arrives with a pull.
- **UC-6** (the parent is not on this machine): D4.
- **UC-1** (one project alone): a record written by hand without a name is shown in the same way.

The checklist: nothing is written, no other project is changed, and no file format changes. It holds whichever backend keeps the work.

## Acceptance criteria

1. For the term above, `show` prints `name: (none declared)` and not `Old Invoice`, warns on standard error with the sentence of `tcw validate`, and exits 0.
2. The same for a capability that lacks a name and a `Status`, with both named in the warning.
3. `show --json` of each holds `"missing": ["name"]` and `"missing": ["name", "Status"]`, and `name` as today. A complete record's JSON has no `missing`.
4. An override whose parent has the record shows the parent's name, with no warning.
5. With the parent not on this machine, an override with no name prints `name: (not known: inherited content could not be read)`, and nothing is called missing.

## Risks

- A script that reads the text form's `name:` line gets another text for such a record. The text form is for people, and scripts have `--json`.
