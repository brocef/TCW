---
verdict: accepted
judges: 1
---

# Review round 1 — The web app shows an inherited capability Status without saying it is inherited

**Who reviewed.** A separate read-only agent that did not write the code read the change at `9e06fe17c` against the spec, ran the affected tests, drove the command line, the server and a browser by hand over a family of four projects, and broke the code in five places. It recommended accepting this item with no finding. The session that wrote the code wrote this round and ran the long suites. After the fixes a second one read `977ec8af6` and `702d03460` and recommended accepting both.

## Acceptance criteria

Tests are in `tests/serve/test_overrides.py` unless said otherwise.

1. Met: `test_tcw128_a_status_names_the_project_that_sets_it`, the row and page tests in `shared-components.test.tsx` and `content-views.test.tsx`, and in a browser.
2. Met: the same server test, after `app` sets the same value itself.
3. Met: `test_tcw128_a_status_two_levels_up_names_that_project`.
4. Met: the page tests, and the reviewer's partial records.
5. Met: `test_tcw128_the_command_lines_records_are_as_before`; the reviewer compared the keys with the commit before.
6. Met: the row test with `statuses`; the reviewer ran `down` and `all`.

## Records

`tcw.capabilities/web`, the one path in `capabilities.yaml`, says what the page shows.

## This repository's two rules

- **Bare `pytest`, as CI runs it:** `10226 passed, 199 skipped`, none failed, at `82ad53026`, which holds all twelve items of this batch. The files were split over eight `pytest` commands run at the same time.
- **`documentation-sync`** was run over the whole difference of the branch. Its triggers fire for the web viewer guide, the changelog and the release note, and all are updated.

## Findings

None.
