---
verdict: accepted
judges: 1
---

# Review round 1 — tcw work show of an epic prints no children when all of them are in other projects

**Who reviewed.** A separate read-only agent that did not write the code read the change at `24fdf8150` against the spec, ran the affected tests and commands in its own clone, and broke the code in several places. It recommended accepting this item. The session that wrote the code wrote this round and ran the long suites. After the fixes a second one, which read the branch after the faults of the first were mended, recommended accepting it.

## Acceptance criteria

Tests are in `tests/work/test_scope_work.py`.

1. Met: `test_tcw160_show_names_the_child_projects_it_did_not_count`.
2. Met: `test_tcw160_show_says_nothing_of_children_otherwise`.
3. Met: the same test.
4. Met: `test_tcw160_the_child_projects_items_are_not_read`.

## Records

`tcw.capabilities/work/read-a-work-item` says what `show` prints.

## This repository's two rules

- **Bare `pytest`, as CI runs it:** `10226 passed, 199 skipped`, none failed, at `82ad53026`, which holds all twelve items of this batch. The files were split over eight `pytest` commands run at the same time.
- **`documentation-sync`** was run over the whole difference of the branch. Its triggers fire for the command line guide, the changelog and the release note, and all are updated.

## Findings

- **Accepted, mended.** A case no test covered: an epic with some of its parts in this project and others not.
