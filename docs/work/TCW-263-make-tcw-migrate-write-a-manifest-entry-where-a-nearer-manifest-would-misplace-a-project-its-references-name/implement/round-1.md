# Implement round 1 — Write a manifest entry for a project that only the references name

## What was done

On the branch `fix/batch-e`.

- `add_named` in `tcw/migrate/config.py` writes the entry, from the full identifiers the run writes, where TCW 4 would not find the folder the run read.
- Such an entry never stops a run: where a relation's entry would, the folder goes in the personal manifest, and A14 says so.
- Run in a linked git worktree, the path of an entry leads to the project from the main checkout, where TCW 4 reads it from. Entries for relations had that fault before.

## Test result

The full suite on the merged commit 28ee56f97, on macOS: 11,236 passed, 201 skipped, none failed, on Python 3.12.13 and on 3.14.6.

Each rule of the change was broken in turn, and a test fails for each.

## What the plan or the spec got wrong

The request describes a manifest that misplaces the project. The same happens with no mistake by anyone, when an ancestor further up is not near the project, so the item covers that too. The review added three cases to the design: a manifest that disagrees with the search, a sibling's `repository`, and a linked worktree.

## Records

None declared, and none changed.

## Rejections answered

None.

## Autonomous decisions

- The item was moved out of request on Brian's word of 2026-12-18, "Work autonomously on the backlog".
- The entry is written in the shared manifest, where everyone sees it, also for a project that no link of this one names.
- An entry for a project that is still 3.x makes `tcw validate` report an error until it is migrated, where it said "unresolved" before. A relation's entry does the same.
