---
verdict: accepted
judges: 1
---

# Review round 1 — In the web app, show an entry of the project's own when its parent is not on this machine

**Who reviewed.** A separate read-only agent that did not write the code read the change at `9e06fe17c` against the spec, ran the affected tests, drove the command line, the server and a browser by hand over a family of four projects, and broke the code in five places. It recommended rejecting this item for two small faults, named under Findings. Both are mended in `51da8f69b`. The session that wrote the code wrote this round and ran the long suites. After the fixes a second one read `977ec8af6` and `702d03460` and recommended accepting both.

## Acceptance criteria

Tests are in `tests/serve/test_overrides.py` unless said otherwise.

1. Met: `test_tcw247_an_own_entry_opens_marked_partial`, and `test_tcw247_the_detail_of_an_own_object_is_its_own_declaration` in `tests/test_tree_parent_missing.py`.
2. Met: `content-views.test.tsx`, `web/e2e/missing-parent.spec.ts`, and in a browser.
3. Met: `test_tcw247_an_own_capability_is_saved` and `test_tcw247_an_own_term_is_saved`.
4. Met as now worded: `test_tcw247_a_revision_does_not_survive_the_parents_return`.
5. Met: the three tests on a Feature, the third added for the first finding.
6. Met as now worded: `test_tcw247_an_entry_only_the_parent_has_cannot_be_read`.
7. Met: `test_tcw247_with_the_parent_here_nothing_is_unavailable`.

## Records

`tcw.capabilities/web` and `tcw.capabilities/web/editing` say what the code does. The second did not until the review: see Findings.

## This repository's two rules

- **Bare `pytest`, as CI runs it:** `10226 passed, 199 skipped`, none failed, at `82ad53026`, which holds all twelve items of this batch. The files were split over eight `pytest` commands run at the same time.
- **`documentation-sync`** was run over the whole difference of the branch. Its triggers fire for the web viewer guide, `docs/development/use-cases.md`, the changelog and the release note, and all are updated.

## Findings

- **Accepted, mended.** A Feature could be saved with a vocabulary entry whose kind only the missing parent gives. `_require_ref` now refuses it when the entry's own declaration has no kind. Its test failed before.
- **Accepted, mended.** The record `web/editing` said that "only" two things answer 503, and the web viewer guide left one out. Both now name what is refused.
- **Accepted, mended.** The wording of criteria 4 and 6.
- **Not part of this change.** `show` of one capability fails when another in the same project has broken YAML, on main as well. It is filed as TCW-252.
- **Second review, accepted, mended.** The changelog did not name the 503 for a store that is not fetched.
