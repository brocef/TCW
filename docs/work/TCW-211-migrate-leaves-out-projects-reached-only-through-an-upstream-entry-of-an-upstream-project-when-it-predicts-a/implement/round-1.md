# Implement round 1 — Read the projects above an upstream project when migrate predicts a load order

## What was done

On the branch `fix/batch-f2`.

- `Family._walk_above` in `tcw/migrate/family.py` finds the projects above an `upstream` one, which TCW 4 reads and TCW 3 did not.
- `_value_orders` in `tcw/migrate/config.py`: a reorder of parents is written when it keeps, for each axis, the order of the projects that pass it.
- `View.owner_among` in `tcw/migrate/references.py` reads a short reference first with the projects that TCW 3 surely read.
- A project found only so gets a manifest entry where a reference names it and TCW 4 would not find it, also where the user wrote that reference in full by hand.

## Test result

The full suite on commit e03d2779e, whose code is what was merged, on macOS: 11,280 passed, 201 skipped, none failed, on Python 3.12.13 and on 3.14.6.

Each rule of the change was broken in turn, and a test fails for each, except for one that only saves repeated work.

Measured on 600 random families in 3,518 runs: the load order each run names is the one `tcw validate` names at the end in all of them (before the change, in 3,471). 280 of the runs end with a load-order warning, and 356 did before. Three end with one only now; in the one that was looked at, the reorder made without a message before had changed which project wins. This was measured one commit earlier; the last commit changes only which manifest entries are written for references, and these families have none.

## What the plan or the spec got wrong

The request is about load orders only. The same gap made `tcw migrate` write a reference to a term that does not exist, so the item covers that too. The first design compared whole load orders, as before, and so held back reorders that change no value. Between the third and fourth review, what is above a child's upstream was left out as having no effect. The measurement showed that a reorder could then change the load order of a child without a message, so it went back in. The first measurement proved nothing: since TCW-164 the random families of TCW-165 had no conflict left, and they now pass capabilities.

## Records

None declared, and none changed.

## Rejections answered

None.

## Autonomous decisions

- The item was moved out of request on Brian's word of 2026-12-18, "Work autonomously on the backlog".
- Where a project on TCW 4 no longer shows whether TCW 3 refused a reference, the project's term is taken and not its parent's. D1 says what is not known.
- A reference that can name a project's term, or a term in another project's folder of that name, stops the run when a project already on TCW 4 hides which one TCW 3 read. Main chose one without a message.
- A loop or an unusable manifest far above now stops the run, since TCW 4 stops there too.
- The narrower rule for a reorder, and the order in which a reference is read, also change runs without a far project. Both were needed here, and main was wrong without them.
