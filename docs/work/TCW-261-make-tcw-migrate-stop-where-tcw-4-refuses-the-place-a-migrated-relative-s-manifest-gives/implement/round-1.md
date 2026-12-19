# Implement round 1 — Make tcw migrate stop where TCW 4 refuses the place a migrated relative's manifest gives

## What was done

On the branch `fix/batch-c`.

- An entry whose folder holds another project, or files that are none, or whose path cannot be expanded, is B5, which names the manifest and what is wrong.
- An entry of another project's manifest that the search disagrees with is B20, which names the entry to add.
- An entry that cannot be expanded counts as overruling the search, so the active project's own entry is written.
- The folder is read by TCW 4's own rules, and only where TCW 4 will follow the link, or the conversion needs the project, does a problem stop the run.

## Test result

The full suite on the merged commit 0cb8dd4f6, on macOS: 11,123 passed, 201 skipped, none failed, on Python 3.12.13 and on 3.14.6.

Every rule of the change was broken in turn, and a test fails for each. Many of its tests were added for this.

## What the plan or the spec got wrong

The spec's first design stopped runs that TCW 4 has nothing against, such as one whose parent misplaces another child. Review found this, and the spec says now when a problem counts. The report said that the home folder of nobody could be in any manifest. A shared one that holds such a path already stopped with B5; only a personal one did not.

## Records

None declared, and none changed.

## Rejections answered

None.

## Autonomous decisions

- The item was moved out of request on Brian's word of 2026-12-18, "Work autonomously on the backlog".
- A case that TCW 4 refuses is a blocker, not a warning: the result of the run would not work.
- B5 and B20 are used again, with new reasons, and no new code was made: what the person does is the same.
