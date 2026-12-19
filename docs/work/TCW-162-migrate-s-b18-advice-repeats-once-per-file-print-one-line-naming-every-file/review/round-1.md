---
verdict: accepted
judges: 1
---

# Review round 1 — Say once, for all the files, which git rule would ignore them

**Who reviewed.** A read-only reviewer that did not write the code read the whole branch, ran the messages on both Python versions, and accepted all seven items after the fixes below, on condition that the suite passes. The session that wrote the code wrote this round.

## Acceptance criteria

1 to 4. Met: `tests/migrate/test_migrate_ignored.py`; 2 also by hand.

## Records

None declared, and none changed.

## This repository's two rules

- **Bare `pytest`, as CI runs it:** The full suite, on the merged code of all seventeen items that go out together: 10,643 passed, 201 skipped, none failed, on Python 3.14.6 and the same on 3.12.13. CI on what was merged: run 50443549110 passed, for Python 3.11, Python 3.14 and the web app.
- **`documentation-sync`** was run over the whole difference. Its triggers fire for the guide, the changelog and the release note, and all are updated.

## Findings

- None. It followed the advice as printed in four layouts, and each run then passed. A file two rules ignore needs a second run, as before: git reports one rule at a time.
