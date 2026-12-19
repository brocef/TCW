---
verdict: accepted
judges: 1
---

# Review round 1 — Name the place that set the Jira credentials' variable names

**Who reviewed.** A read-only reviewer that did not write the code read the whole branch, ran the messages on both Python versions, and accepted all seven items after the fixes below, on condition that the suite passes. The session that wrote the code wrote this round.

## Acceptance criteria

1 to 4. Met: `tests/config/test_personal_allowlist.py`, and 1 and 2 by hand.
5. Met: `tests/migrate/test_migrate_legacy.py`.

## Records

None declared, and none changed.

## This repository's two rules

- **Bare `pytest`, as CI runs it:** The full suite, on the merged code of all seventeen items that go out together: 10,643 passed, 201 skipped, none failed, on Python 3.14.6 and the same on 3.12.13. CI on what was merged: run 50443549110 passed, for Python 3.11, Python 3.14 and the web app.
- **`documentation-sync`** was run over the whole difference. Its triggers fire for the guide, the changelog and the release note, and all are updated.

## Findings

- None. It compared the messages before and after a rewrite of the function, in 78 combinations.
