---
verdict: accepted
judges: 1
---

# Review round 1 — One test for whether a folder declares a TCW project

**Who reviewed.** A read-only reviewer that did not write the code read the whole branch, ran the messages on both Python versions, and accepted all seven items after the fixes below, on condition that the suite passes. The session that wrote the code wrote this round.

## Acceptance criteria

1. Met: a search of `tcw/` and `tests/` finds neither name.
2. Met: the whole suite.
3. Met: `tests/test_project_files.py`, each kind of folder with and without `any_root_file`.

## Records

None declared, and none changed.

## This repository's two rules

- **Bare `pytest`, as CI runs it:** The full suite, on the merged code of all seventeen items that go out together: 10,643 passed, 201 skipped, none failed, on Python 3.14.6 and the same on 3.12.13. CI on what was merged: run 50443549110 passed, for Python 3.11, Python 3.14 and the web app.
- **`documentation-sync`** was run over the whole difference. Only the changelog's trigger fires.

## Findings

- **Accepted.** `tcw migrate` stopped on Python 3.12 beside a 3.x project whose `.tcw/` cannot be opened. Mended, with a test. In 60 states of a folder, old and new answers are now equal on both versions, but for `.tcw/` itself.
