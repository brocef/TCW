---
verdict: accepted
judges: 1
---

# Review round 1 — Keep a hand-quoted "tcw-version" key as written when a state file is edited

**Who reviewed.** A read-only reviewer that did not write the code read both items and tried them on Python 3.14. It rejected both at first, for five findings, then checked the corrections and accepted both. The session that wrote the code wrote this round.

## Acceptance criteria

1, 2 and 4. Met: `tests/test_record_layout_write.py`, in both layouts and for a work item.
3 and 5. Met: the same file.

## Records

None changed, as the spec says.

## This repository's two rules

- **Bare `pytest`, as CI runs it:** The full suite, on the merged code of all seventeen items that go out together: 10,643 passed, 201 skipped, none failed, on Python 3.14.6 and the same on 3.12.13. After the last corrections, the tests of every file they touch pass on both. CI on what was merged: run 50443549110 passed, for Python 3.11, Python 3.14 and the web app.
- **`documentation-sync`** was run over the whole difference. Its triggers fire for the changelog and the release note, and both are written.

## Findings

- **Accepted.** With the version on the line after a quoted key, or in a JSON file with its keys at the start of the line, an edit left a file that could not be read; the code before this change handled both. A line is now kept only when it gives a version by itself. This also mends the same case with an unquoted key, which was broken already.
