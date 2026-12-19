# Plan — Say that a ticket edit whose answer was lost may have been made

One agent, on one branch with the other three of TCW-258, 164, 136 and 121. The numbers after a step are the criteria it covers.

## Steps

1. **The message (1 to 5).** `tcw/work/jira/backend.py` and `tcw/move.py`. Tests in `tests/work/jira/test_jira_move.py`.

New tests are also run against the code before the change, where they must fail.

## Documentation Sync

- `docs/changelogs/upcoming/TCW-136-a-ticket-edit-whose-answer-was-lost-is-reported-as-still-to-be-set.md` and `docs/release-notes/upcoming/TCW-136-a-ticket-edit-whose-answer-was-lost-is-reported-as-still-to-be-set.md`: a user sees the change.
- `docs/guide/jira.md`, "Moving and renaming an item".

## Verification

By hand, the scenarios of the QA plan with the checkout's own `tcw`.
