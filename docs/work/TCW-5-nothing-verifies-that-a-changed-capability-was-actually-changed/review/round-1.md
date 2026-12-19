---
verdict: accepted
judges: 1
---

# Review round 1 — Nothing verifies that a changed: capability was actually changed

**Who reviewed.** Three read-only agents that did not write the code, one after the other, each in its own clone, with real commands and deliberate breakages. The first read `8069ba909`, the second `5527188d7` and the third `82ad53026`. Each recommended rejecting the item for the faults under Findings. The third said that with its two faults fixed as it described, no further full review was needed. They are fixed that way, each with a test that failed before. The session that wrote the code checked those last fixes itself and wrote this round.

## Acceptance criteria

Tests are in `tests/work/test_advance.py` unless said otherwise.

1. Met: `test_tcw5_a_declared_change_that_was_not_made_is_refused`, `test_tcw5_a_declared_change_from_start_to_finish` in `test_declared_changes.py`, and by hand.
2. Met: the same first test, and a reviewer's run with a term.
3. Met: `test_tcw5_a_parents_edit_does_not_change_an_overrides_revision` in `test_gates.py`.
4. Met: `test_tcw5_an_item_sent_back_keeps_its_first_starts`.
5. Met, a forced move included: `test_tcw5_a_change_declared_after_a_first_start_is_not_refused` and `test_tcw5_a_forced_move_names_what_was_not_compared`.
6. Met: `test_tcw5_the_first_move_into_implementation_records_the_starts`.
7. Met: `test_tcw5_validate_reports_a_starts_file_that_cannot_be_read` in `test_declared_changes.py`, and for Jira `test_tcw5_a_starts_file_that_cannot_be_read_is_an_error` in `jira/test_jira_validate_offline.py`.
8. Met: `test_tcw5_a_declaration_first_written_during_the_work_is_not_refused`, and the tests for an item begun before, discarded, and reopened.
9. Met: `test_tcw5_what_an_item_started_from_is_not_a_mention` in `tests/test_rewrite.py`.

## Records

The three paths in `capabilities.yaml` say what the code does. One of them, `work/declare-capability-changes-in-a-child-projects-ledger`, was missing from the declaration until the first review.

## This repository's two rules

- **Bare `pytest`, as CI runs it:** `10243 passed, 199 skipped`, none failed, at `e976ecbfc`, which holds all twelve items of this batch and the correction to TCW-208. The files were split over eight `pytest` commands run at the same time.
- **`documentation-sync`** was run over the whole difference. Its triggers fire for the guides, the `capabilities` and `work` skills, the stage prompts, the changelog and the release note, and all are updated.

## Findings

- **Accepted, mended.** An item that went back to plan with no recorded start was refused for a change it had made. The same held after a discard and after reopening a finished item.
- **Accepted, mended.** The record for another project's ledger described the old check.
- **Accepted, mended.** A forced move did not name what it did not compare.
- **Accepted, mended.** TCW's own rewriting of a record, such as a conversion of its layout, counted as a change. A change to an attachment did not.
- **Accepted, mended.** A declared record that could not be read, and later an impossible date in the declaration, ended the move into implementation after the stage was set, so its `post` hooks did not run. Nothing that goes wrong with the starts stops the move now.
- **Accepted, mended.** `tcw validate` missed a malformed starts file in Jira mode, and for an item with no declaration.
- **Accepted, mended.** A removed term was refused twice; help and guide texts were incomplete; behaviors that no test noticed.
- **Accepted as a limit, and in the guide.** A record edited before the item moves into implementation looks unchanged. The way round it is a checkout without the change, or `--force` with a reason.
- **Not part of this change.** `tcw validate` stops with "month must be in 1..12" and names no file when a declaration holds an impossible date (filed as TCW-254). A forced move from implementation straight to qa runs no records gate (filed as TCW-255). Both are so without this change.
