# Implement round 1 — Place a migrated child the same way whatever the order of the children

## What was done

On the branch `fix/batch-d`.

- A 3.x project's links count the projects its `extends` entries name also before they are converted.
- The links looked at so far are compared again when a walk places more projects.
- A project that one relative finds nowhere is looked for through the others too.
- TCW-261's special case for the first is gone.

## Test result

The full suite on the merged commit 309fc2fec, on macOS: 11,194 passed, 201 skipped, none failed, on Python 3.12.13 and on 3.14.6.

Each rule of the change was broken in turn, and a test fails for each, except for the one that only saves time.

## What the plan or the spec got wrong

The spec named one cause. The tests showed a second (each link was looked at once, before a manifest reached later), and the review a third (a project found nowhere was not looked for again). Both were added to the design. The goal of one answer in every order is not reached in full: TCW-264.

## Records

None declared, and none changed.

## Rejections answered

None.

## Autonomous decisions

- The item was moved out of request on Brian's word of 2026-12-18, "Work autonomously on the backlog".
- TCW 4 does not refuse the request's layout: it takes the place it reads first. B20 stops there by TCW-166's decision, which this item keeps.
