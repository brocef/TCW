# Implement round 1 — Repair misplaced sentences, broken references and overloaded headings in the guides

## What was done

On the branch `fix/batch-e`.

- Subheadings in the long sections of the guides on the command line, the taxonomy and capabilities, and work items.
- The web viewer guide names only the commands for the web client, and links to `CONTRIBUTING.md`.

## Test result

The full suite on the merged commit 28ee56f97, on macOS: 11,236 passed, 201 skipped, none failed, on Python 3.12.13 and on 3.14.6.

## What the plan or the spec got wrong

The request's parts 1, 2, 3 and 5 were gone with the rewrite for 4.0. The spec first counted six long sections. There were eight, and a ninth is one list and stays whole.

## Records

None declared, and none changed.

## Rejections answered

None.

## Autonomous decisions

- The item was moved out of request on Brian's word of 2026-12-18, "Work autonomously on the backlog".
- Where part 6 stops: at 100 lines under one heading, counted once. The request asks to agree on that before the start.
