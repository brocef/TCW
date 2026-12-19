---
verdict: accepted
judges: 1
---

# Review round 1 — Refuse the move into review until the item has an implement round

**Who reviewed.** A read-only reviewer that did not write the code read the whole branch, ran the messages on both Python versions, and accepted all seven items after the fixes below, on condition that the suite passes. The session that wrote the code wrote this round.

## Acceptance criteria

1 to 3. Met: `tests/test_require_artifact.py`.
4. Met: its older tests, unchanged.
5. Met: `tests/test_repo_lifecycle.py`.

## Records

None declared, and none changed.

## This repository's two rules

- **Bare `pytest`, as CI runs it:** The full suite, on the merged code of all seventeen items that go out together: 10,643 passed, 201 skipped, none failed, on Python 3.14.6 and the same on 3.12.13. CI on what was merged: run 50443549110 passed, for Python 3.11, Python 3.14 and the web app.
- **`documentation-sync`** was run over the whole difference. Only the changelog's trigger fires, and the stage table in `AGENTS.md` is brought into line.

## Findings

- None.
