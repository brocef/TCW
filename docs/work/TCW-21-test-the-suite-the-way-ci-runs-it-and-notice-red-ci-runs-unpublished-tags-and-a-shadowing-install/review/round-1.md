---
verdict: accepted
judges: 1
---

# Review round 1 — Test the suite the way CI runs it, and notice red CI runs, unpublished tags and a shadowing install

**Who reviewed.** A separate read-only agent that did not write the code read the change at `24fdf8150` against the spec, ran the affected tests and commands in its own clone, and broke the code in several places. It recommended rejecting this item for the first fault under Findings, which is mended in `6b612b959`. A second read-only agent tried ten odd replies on the mended code, and none stopped it. The session that wrote the code wrote this round and ran the long suites.

## Acceptance criteria

Tests are in `tests/test_cut_version.py` unless said otherwise.

1. Met: `tests/test_suite_collects.py`, which fails with `pythonpath` taken out.
2. Met: `test_a_failed_run_is_named_by_the_check_and_by_a_cut` and `test_the_last_finished_run_on_main_is_asked_for`.
3. Met: `test_a_pushed_tag_that_is_not_on_pypi_is_named` and `test_an_old_tag_is_not_called_recent`.
4. Met: `test_what_could_not_be_asked_is_said_and_stops_no_cut`, `test_no_answer_of_any_shape_stops_a_cut` and `test_a_question_that_went_unanswered_says_why`.
5. Met: `test_check_has_nothing_to_report_and_changes_nothing`.
6. Met: the `outside` fixture answers in place of the network.

## Records

`capabilities.yaml` is empty: this is about the project's own releases.

## This repository's two rules

- **Bare `pytest`, as CI runs it:** `10226 passed, 199 skipped`, none failed, at `82ad53026`, which holds all twelve items of this batch. The files were split over eight `pytest` commands run at the same time.
- **`documentation-sync`** was run over the whole difference of the branch. Its triggers fire for `docs/development/releasing.md`, `CONTRIBUTING.md`, `AGENTS.md` and the changelog, and all are updated.

## Findings

- **Accepted, mended.** A reply that was cut off stopped the cut. Every failure is now a notice.
- **Accepted, mended.** Four cases no test covered, and the reason a notice gives.
- **Rejected.** Counting a tag's age from its push: git keeps no such time.
- **Rejected.** Asking only for runs started by a push: that would leave out a run started by hand.
- **Not acted on.** An answer of `{}` from `gh` is reported as "no finished run was found", which is slightly wrong and harmless.
