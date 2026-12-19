# Implement round 1 — Make the documentation layout checks catch the cases they currently miss

## What was done

On the branch `fix/manifests`.

- The folder map's reader reports a row that stands apart from the table, and reads every line that Markdown reads as a row.
- The files and commands bound to each stage are written out in a test, so none can be dropped together with its sentence.
- `docs/guide/examples/` and `docs/migration-guide-` count as paths that moved.

## Test result

The whole suite, split by file, on the merged code: 11,026 tests passed, none failed and 201 were skipped, on Python 3.12.13 and on 3.14.6.

## What the plan or the spec got wrong

The padding of two tables, which the request asks for, was already right.

## Records

None declared, and none changed.

## Rejections answered

None.

## Autonomous decisions

- The item was moved out of request on Brian's word of 2026-12-18, "Work autonomously on the backlog".
- The bindings are written out a second time, in the test. Changing one on purpose now means changing both.
