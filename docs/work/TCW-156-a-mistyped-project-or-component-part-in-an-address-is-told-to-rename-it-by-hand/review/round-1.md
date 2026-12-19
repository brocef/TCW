---
verdict: accepted
judges: 1
---

# Review round 1 — Refuse a mistyped project or namespace without advice to rename a folder

**Who reviewed.** A separate read-only agent that did not write the code read `origin/main...c83c6abac` against the seven specs, ran the affected tests on Python 3.12 and 3.14, ran the new tests against the old code, and tried the commands in projects of its own. It accepted this item. The session that wrote the code wrote this round.

## Acceptance criteria

1, 2. Met: `tests/test_ids.py`, and by hand.
3. Met: the tests of `tcw validate` for such a folder, unchanged.

## Records

None changed.

## This repository's two rules

- **Bare `pytest`, as CI runs it:** `10448 passed, 199 skipped`, none failed, at `553dc3498`, on Python 3.14, the files split over four `pytest` commands run at the same time. After it only one message and its test changed, and two guides; the eight test files that use them passed on Python 3.12 and 3.14. CI ran the whole suite on what was merged, `4f7aac512`, on Python 3.11 and 3.14: passed (run 50431893447).
- **`documentation-sync`** was run over the whole difference. Its triggers fire for the changelog and the release note, and all are updated.

## Findings

- **As the spec says:** `v1.2/x` and `node.js/x` no longer get the advice to rename a folder from a command; `tcw validate` still gives it.
