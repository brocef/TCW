# Plan — Print the lines that name an old identifier with paths as the rest of a rename spells them

One agent, on the branch `fix/small-messages`, shared with TCW-138, 140, 141, 156, 157, 174 and 256.

## Steps

1. **The line** (criteria 1, 2, 3). `tcw/rewrite.py`, `mentions`. The expectations in `tests/test_rewrite.py` and `tests/work/jira/test_jira_write.py`, and a case for each side of criterion 2.
2. **The whole suite**, as CI runs it, with bare `pytest`.

The new tests are run against the code before the change too, and must fail there.

## Documentation Sync

- `docs/changelogs/upcoming/TCW-138-rename-s-mention-lines-print-absolute-paths-while-the-other-lines-are-relative.md` and `docs/release-notes/upcoming/TCW-138-rename-s-mention-lines-print-absolute-paths-while-the-other-lines-are-relative.md`.
- The guides: no guide shows such a line.
- No other entry fires: no configuration key, skill, example or project setup changes.

## Verification

By hand, the scenarios of the QA plan with the checkout's own `tcw`.
