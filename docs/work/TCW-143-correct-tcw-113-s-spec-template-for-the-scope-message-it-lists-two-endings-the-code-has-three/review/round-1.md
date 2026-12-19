---
verdict: accepted
judges: 1
---

# Review round 1 — Correct TCW-113's spec template for the scope message: it lists two endings, the code has three

**Who reviewed.** A read-only reviewer that did not write the text. It checked each text against the code, and tried 322 families of projects and the two installs. The session that wrote the code wrote this round.

## Acceptance criteria

1. Met: read in the spec.
2. Met: the guide's list compared with `_not_covered` in `tcw/scope.py`.

## Records

None declared, and none changed.

## This repository's two rules

- **Bare `pytest`, as CI runs it:** The full suite, on the merged code of all seventeen items that go out together: 10,643 passed, 201 skipped, none failed, on Python 3.14.6 and the same on 3.12.13. After the last corrections, the tests of every file they touch pass on both. CI on what was merged: run 50443549110 passed, for Python 3.11, Python 3.14 and the web app.
- **`documentation-sync`** was run over the whole difference. No other entry's trigger fires: nothing in the code changes, so there is no changelog entry and no release note.

## Findings

- **None.** The note, the guide and `tcw/scope.py` give the same three endings.
