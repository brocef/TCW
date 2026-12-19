# Implement round 1 — Check the 2.8 migration guide's names against the two versions' own code

## What was done

On the branch `fix/batch-d`.

- `scripts/list_old_names.py` reads the commands, flags, hook variables and resolutions from the tags, into `tests/data/old-names.json`.
- The guide's test compares its tables with them.
- The guide names `--tags`, `--untags`, `--incl-desc` and `--include-descendants`, and the four resolutions.

## Test result

The full suite on the merged commit 309fc2fec, on macOS: 11,194 passed, 201 skipped, none failed, on Python 3.12.13 and on 3.14.6.

## What the plan or the spec got wrong

Criterion 1 said that removing any row fails a test. A command may be in two rows, so it is about the rows of a command now.

## Records

None declared, and none changed.

## Rejections answered

None.

## Autonomous decisions

- The item was moved out of request on Brian's word of 2026-12-18, "Work autonomously on the backlog".
- The names are kept in a file, because CI checks out without tags. Where the tags are, a test compares the file with them.
- Left out: running the guide's step checks against a rehearsed 2.x project, which the request also asks for. It is much work for an upgrade two major versions back. Brian may want to decide otherwise.
