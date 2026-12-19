# Spec — Show one capability or taxonomy entry when another one's file cannot be read

## Capability changes

None. `tcw.capabilities/capabilities/read-a-capability` and `tcw.capabilities/capabilities/set-a-capabilitys-status` name no other record as a condition, so this makes them true.

## Reproduction

In a project with the capabilities `one` and `two`, write `a: [` into the state file of `two`. On `main` at `a505b5d45`:

- `tcw capabilities show one` prints the YAML error of `two` and exits 1. So do `--scope own` and the full identifier.
- `tcw capabilities set one --status Partial` prints the same error and exits 1, **and has written the change**: the state file of `one` says `Status: Partial` afterwards.

## Problem

A capability's "modified" date is the newest of its own files' dates over the projects that declare it. To work it out, `FsCapabilitiesStore._record` asks for `member._declarations().get(path)` (`tcw/store/fs.py:3285`), which reads every capability of that project. Everything else on the way to one object reads that object alone: `_declaration_at` exists "so one object's read is not stopped by a sibling whose file is malformed" (`:1945`). `set` writes first and then reads the capability back for its answer, so it meets the same error after the write.

The taxonomy's `_record` (`:2619`) does not ask for the declarations, so a term is not affected.

## Goals

- `show` of one capability, and the web app's page of it, work while another capability's file is broken.
- `set` reports what it did.

## Non-goals

- **`list`, `search` and the wider scopes of `show`** (`up`, `down`, `all`) need every record. They go on stopping with the message that names the file. Leaving the broken record out would be an answer that looks complete and is not, and `tcw validate` is the command that goes on past such a file.
- Writes that check every record first, such as `rm` and `rename`, which look for references. They stop before they write.

## Design

`_record` asks `_declaration_at(path)` for the one declaration. That function uses what is already read when every declaration has been, so a listing reads nothing twice.

The web app reads the chosen taxonomy entry or capability when its list holds it. When the list could not be read it cannot say, so the entry is read then too. The notice about the list stays (TCW-246 D4). Found when the page was tried by hand: the server's answer alone did not bring the page back.

## Abstraction litmus test

No new operation. Reading one object without reading the others is what any store does.

## Use cases

- **UC-1, UC-2:** the fault is the same in one project, and for an inherited capability whose owner has a broken neighbour: there the owner's records were all read.
- No other case is touched: nothing about where a store is, or who owns a record, changes.

## Acceptance criteria

1. With `two` broken, `tcw capabilities show one` prints `one` and exits 0: with no scope, with `--scope own`, and by its full identifier. Its "modified" date is the same as before `two` was broken.
2. The same for a capability inherited from a parent project in which another capability is broken.
3. With `two` broken, `tcw capabilities set one --status Partial` writes the change and exits 0.
4. With `two` broken, `GET /api/capabilities/one` answers 200, and the web app opened at `/capabilities/one` shows `one` under the notice that the list could not be read.
5. `tcw taxonomy show` of one term works while another term's file is broken.
6. `tcw capabilities list` still exits 1 and names the broken file.

## Risks

- None known beyond the code that reads the date. Criterion 1 checks that the date does not change.
