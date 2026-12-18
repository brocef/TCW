---
verdict: accepted
judges: 1
---

# Review round 1 — List the projects that are here when a --scope view covers a missing parent

**Who reviewed.** A separate read-only agent that did not write the code read the change at `9e06fe17c` against the spec, ran the affected tests, drove the command line, the server and a browser by hand over a family of four projects, and broke the code in five places. It recommended accepting this item, with two minor findings. The session that wrote the code wrote this round and ran the long suites. After the fixes a second one read `977ec8af6` and `702d03460` and recommended accepting both.

## Acceptance criteria

Tests are in `tests/test_scope_trees.py` unless said otherwise.

1. Met: `test_tcw248_one_childs_entries_are_listed_without_the_missing_parent`, on both axes.
2. Met: the same, and `test_tcw248_a_childs_entry_is_shown_without_the_missing_parent`; TCW-112's test of exit 7 passes unchanged.
3. Met: the first test, with each filter.
4. Met: `test_tcw248_a_view_that_groups_still_stops`.
5. Met: `test_tcw248_a_child_with_an_unreadable_file_is_still_unavailable`.
6. Met: `test_tcw248_a_childs_entries_are_listed_and_open` in `tests/serve/test_overrides.py`, and in a browser.
7. Met: read against the code by the reviewer, after the changes under Findings.

## Records

The seven paths in `capabilities.yaml` say what the code does. Two, `read-a-capability` and `read-a-term`, were added at review.

## This repository's two rules

- **Bare `pytest`, as CI runs it:** `10226 passed, 199 skipped`, none failed, at `82ad53026`, which holds all twelve items of this batch. The files were split over eight `pytest` commands run at the same time.
- **`documentation-sync`** was run over the whole difference of the branch. Its triggers fire for the command line, related projects, taxonomy and web viewer guides, `docs/development/use-cases.md`, the taxonomy, capabilities and setup skills, the changelog and the release note, and all are updated.

## Findings

- **Accepted, mended.** With an unreadable file in the child, the warning first said that its declarations are shown, and then that it is unavailable. The first is now printed only when something is shown.
- **Accepted, mended.** Two records did not mention `show --project`, four texts said that only a project below works where any other covered project does, and the setup skill named only `--scope up`.
