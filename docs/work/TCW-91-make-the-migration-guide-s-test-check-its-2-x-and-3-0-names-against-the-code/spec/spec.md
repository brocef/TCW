# Spec — Check the 2.8 migration guide's names against the two versions' own code

## Capability changes

None.

## Problem

`tests/test_migration_guide.py` holds its 2.x names in a list written by hand, accepts any text as a 3.0 name, and lets one row answer for a name that 2.x used in two places. So the guide can be wrong while the test passes. Comparing the command lines of v2.8.1 and v3.0.0, built from their sources on 2026-12-19, found that it is:

- `--tags` (`work new`, `work list`, `work edit`), `--untags` (`work edit`), `--incl-desc` and `--include-descendants` (`work list`) exist in 2.8.1, not in 3.0.0, and nowhere in the guide. A script that uses one fails after the migration.
- `work.resolutions`: `done`, `wontfix`, `duplicate` and `superseded` are in no table's first column.

Every command of 3.0 that the second column names exists, with the flags it gives.

## Goals

The test compares the guide with what the two versions really had.

## Non-goals

- Running the guide's step checks against a rehearsed project, which the request also asks for. It needs a 2.x project built by 2.8.1 itself and a reader that follows prose, for a guide whose upgrade is two major versions old. Left for Brian to decide.

## Design

1. `scripts/list_old_names.py` reads the source of the tags `v2.8.1` and `v3.0.0` and writes `tests/data/names-2.8.1-and-3.0.0.json`: every command with its long flags, and the hook variables, for both; the resolutions of 2.8.1.
2. The tests read that file, since CI checks out without tags. Where both tags are here, one test writes the names again and compares.
3. A command of 2.8.1 that 3.0.0 does not have, and each flag a command lost, must be in the first column of the command table, in a row for that command. Each command and flag in the second column must exist in 3.0.0. The same for hook variables.
4. Names that 2.x used in two places are keyed by where they were: a row for each.
5. The guide gets what is missing.

## Abstraction litmus test

No operation is added or changed.

## Use cases

- **S-9:** the upgrade from 2.8 to 3.0.

## Acceptance criteria

1. Removing the rows that name a command of 2.8.1, or a flag that the command lost, fails a test. (A command may be in two rows.)
2. A second column naming a command, flag or hook variable that 3.0.0 does not have fails a test.
3. `project`, `created`, `start` and `transitions` each need a row for each place they were in.
4. The kept file equals what the script writes from the tags.
5. The guide names the flags and resolutions above.

## Risks

- The script imports old source. It runs by hand, in a process of its own, on this repository's own tags.
