# Implement round 1 — Keep a project that extends names when tcw migrate cannot read a project far above it

## What was done

On the branch `fix/lost-parent`.

- `_classify` in `tcw/migrate/config.py` gives up at a project it could not read only when a blocker says why. Otherwise the `extends` entry becomes a parent link.

## Test result

All tests of `tcw migrate`: all pass on Python 3.12.13 and 3.14.6. On the code before, 5 of the 7 new tests fail, each for the missing parent. The full suite is the one CI runs.

## What the plan or the spec got wrong

The first spec, changelog and release note said that the loss happens only when a project is migrated before its parents. It also happens with the parents first, when the project's own `upstream` entry names a project with a parent. All are corrected.

## Records

None declared, and none changed.

## Rejections answered

None.

## Autonomous decisions

- The item was moved out of request on Brian's word of 2026-12-18, "Work autonomously on the backlog".
- The link is written, and the run is not stopped, when it cannot be known whether a project far above already passes it on. A link too many brings in no other project, though it can change the load order, of which `tcw validate` can warn; one too few loses what is inherited without a word.
- Found while TCW-216 was reviewed, and mended at once because nothing told the user of the loss.
