---
verdict: accepted
judges: 1
---

# Review round 1 — Say that a ticket edit whose answer was lost may have been made

**Who reviewed.** A read-only reviewer that did not write the code read the whole branch and tried the cases on Python 3.14 and, for closed folders, 3.12, and read the corrections its findings led to. Its last report accepts all four items. A second read-only reviewer read the two small corrections that came after it, to the folder check of TCW-258 and to a phrase of TCW-164's warning, and accepts both. The session that wrote the code wrote this round.

## Acceptance criteria

1 to 5. Met: `tests/work/jira/test_jira_move.py`.

## Records

None changed, as the spec says.

## This repository's two rules

- **Bare `pytest`, as CI runs it:** The full suite, on the merged code of all seventeen items that go out together: 10,643 passed, 201 skipped, none failed, on Python 3.14.6 and the same on 3.12.13. After the last corrections, the tests of every file they touch pass on both. CI on what was merged: run 50443549110 passed, for Python 3.11, Python 3.14 and the web app.
- **`documentation-sync`** was run over the whole difference. Its triggers fire for the guide, the changelog and the release note, and all are updated.

## Findings

- **Not changed.** A connection that was refused counts as an answer that was lost, so an edit that was never sent is said to be in doubt too. That errs on the safe side.
