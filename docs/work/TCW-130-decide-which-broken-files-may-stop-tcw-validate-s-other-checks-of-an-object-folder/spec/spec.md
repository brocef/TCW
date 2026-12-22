# Spec — A broken file stops only the checks that read it

## Capability changes

Changed: `tcw.capabilities/cli/validate-a-project`.

## Reproduction

Checked on 2026-12-22 on main (`338fc8a7e`). `docs/taxonomy/invoice/notes.yaml` holds `a: [1`, which is not valid YAML. Only a record's own files may be in that folder; anything else goes into its `resources/`.

- `tcw validate` reports the syntax error, says `taxonomy and capabilities checks skipped: a YAML problem above stops them`, and gives `skip` for both.
- With the YAML corrected, it reports `notes.yaml: is not one of core.taxonomy/invoice's files; move it into resources/`.

## Problem

`_file_findings` (`tcw/validate.py`, near line 639) reads every `.yaml` file in the stores. A file that cannot be read, has a syntax error or, for a state file, holds no mapping stops all taxonomy and capabilities checks, because those checks would read the file again and fail. But they read only the records of those two stores. `notes.yaml` is read by nothing, and the same holds for a work item's `capabilities.yaml`, which stops both checks today although neither reads it. So a stray file hides every other problem of two stores, and correcting it only reveals that it is in the wrong place.

## Goals

- A file that no check reads stops no check.
- When a record does stop the checks, what can be said without reading it is still said.

## Non-goals

- Running the checks that read records around a broken one. They take a store as a whole.
- The work items' checks, which already go on past an unreadable item.
- Files in `resources/`, which are not read as YAML (TCW-111).

## Design

**D1. What stops the checks.** Only a file the two stores read: the state file of one of their records, or its `description.md` where that holds its fields. Which files those are comes from the walk of the store, not from a file's name: a state file loose at the store's root is no record. Any other broken YAML file is reported as today, and the checks run.

**D2. What is still said.** When a record stops the checks, `tcw validate` still reports the shape of each tree store: a file or folder that does not belong, a reserved name, a 3.x state file, a folder that cannot be read. That is found from names (`shape_problems`, `tcw/object_folders.py`), without reading a record. The checks' results still say `skip`, because the records were not checked.

This runs only when the full checks do not, so nothing is found twice.

**D3.** Each finding is printed once, whichever way it was found.

## Abstraction litmus test

No new operation. Which files a store reads is the file store's own knowledge.

## Use cases

- **UC-1 to UC-4**: every project with a store. In a monorepo each project is checked by itself.
- **S-10** (things TCW does not own inside a project): a file another tool leaves in a record's folder is the usual cause.
- **S-6** (automated runs): the exit code does not change, since the syntax error is an error either way.

The checklist: nothing is written, and no other project is read differently.

## Acceptance criteria

1. The reproduction reports the syntax error and the `move it into resources/` finding in one run, and `taxonomy` and `capabilities` are not `skip`.
2. With a broken state file in one term and a stray file in another term's folder, one run reports both, and the two axes say `skip`.
3. A broken state file on its own gives today's output.
4. The same three under `record-layout: front-matter`, where the broken record is a `description.md`.
5. No finding is printed twice in any of them.
6. A broken `capabilities.yaml` of a work item is reported, and the taxonomy and capabilities checks run.
7. A stray YAML file that is valid gives today's output.

## Risks

- A file wrongly classed as "read by nothing" would make a check fail with an error instead of a finding. Criteria 3 and 4 cover each kind of file a store reads, and a YAML error that a check meets all the same becomes a finding instead of ending the run.
