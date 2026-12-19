# Spec — Check the version stamps of migrate's records when they are read back

## Capability changes

None. No record says what `tcw migrate` does with a record it cannot use.

## Reproduction

On 2026-12-18, with the code of `main`. Two 3.x projects with one capability, and a `.tcw/tcw-migration.yaml` from an earlier run.

1. The record says `tcw-version: 9.1.0` and holds a section this TCW does not know. `tcw migrate` ends with exit code 0. The section is gone, and the version is this TCW's.
2. The record is not valid YAML. `tcw migrate` ends with exit code 0, and every id that was in the record is gone.

## Problem

- **The migration record.** `read_record` (`tcw/migrate/record.py:23`) answers `{}` for a file that cannot be read, that is not YAML or not a mapping, and never looks at its `tcw-version`. `plan_record` then writes a new file over it. The record holds the 3.x ids of capabilities, which nothing else keeps, so this is a loss and not only a wrong reading, as the request has it.
- A related project's record that cannot be read is an empty one too (`tcw/migrate/overrides.py:107`, `tcw/migrate/stores.py:497`). An override's pointer is then said to name nothing, and the cause is not said.
- **The progress record.** `load` (`tcw/migrate/progress.py:91`) checks its shape and not its version. One of a newer TCW that still has the shape is followed as this one's. One without it is called "not a progress record tcw migrate wrote", with the advice to restore the project from version control.

## Goals

- Neither record is used, followed or written over when this TCW cannot read it, and the message says why and what to do.

## Non-goals

- `tcw validate` does not check the migration record. Only `tcw migrate` reads it.
- A record of an older 4.x stays readable, as every other file of TCW.

## Design

1. **Reading the migration record** gives the mapping, or a reason it cannot be used: the file cannot be read or is not valid YAML, it is not a mapping, it gives a key twice (of which a plain reader keeps the last), `version_problem` finds its version missing, malformed or newer, or a section a run adds to is of the wrong kind. No file, or one with nothing in it, is an empty record, as today. What else the record holds is kept when a run adds to it; comments are not, as in every state file TCW writes.
2. **The project's own record** with a reason is a new blocker, **B21**, when the run would add to it. Nothing is written. The advice: for a newer version, to upgrade TCW; else to repair the file or restore it from version control. A run with nothing to add does not touch the file, and is not stopped by it.
3. **A related project's record** with a reason is B21 as well, naming that file, when this run converts an override whose source that project is. Where it is only read to follow a name an earlier run moved, the same blocker, when a reference of this project names a capability of that source: without it the reference could be left wrong. A run that names none does not need the record and is not stopped. An override that cannot be resolved while a source's record cannot be read gets B21 alone, and not B9, whose advice would be wrong.
4. **The progress record** of a newer TCW is B17 with its own text: which TCW wrote it, and to finish the run with that TCW or a later one. Nothing is deleted or restored. One with no version, or a malformed one, is not a record `tcw migrate` wrote, as today.
5. **A rename of a capability** edits the record's values in place. It is refused when the record cannot be used, with the records it already refuses for (`unreadable_records`). Skipped, as today, the record would keep the old path with no word. Renames of terms and work items do not read it.

## Abstraction litmus test

No new operation. Both records are files of the repository in every mode.

## Use cases

- **UC-2 (a library others read):** its record is what a project that migrates later reads.
- **S-9 (upgrades):** two people with different versions of TCW 4 and one unfinished run.

## Acceptance criteria

1. Reproduction 1: exit code 3, B21 names the file and both versions, and no file changed.
2. Reproduction 2: exit code 3, B21 says that the file cannot be read, and no file changed. The same for a file that is not a mapping, and one with no `tcw-version`.
3. A record of an older 4.x, or of another patch of this version: the run adds to it, and keeps what it held.
4. The run has nothing to add to a record it cannot use: it is not stopped.
5. A parent's record cannot be used, and this project overrides one of its capabilities by its 3.x id: B21 names the parent's file.
6. A progress record of a newer TCW: B17 names both versions and says to finish with that TCW. It does not advise restoring or deleting. Exit code 3, and nothing changed.
7. A progress record of this version or an older 4.x is followed as today; one with no version is refused as one that `tcw migrate` did not write.
8. `tcw capabilities rename` with a record it cannot use changes nothing and names the file. `tcw taxonomy rename` is not stopped.

## Risks

A rename of a capability that worked can now be refused, in a project whose record is broken. The message names the file to repair, and the guide says when the record may be deleted.
