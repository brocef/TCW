---
verdict: accepted
judges: 1
---

# Review round 1 — Name the repository in the manifest entry that provision suggests

**Who reviewed.** A separate read-only agent that did not write the code read `origin/main...c83c6abac` against the seven specs, ran the affected tests on Python 3.12 and 3.14, ran the new tests against the old code, and tried the commands in projects of its own. It accepted this item. The session that wrote the code wrote this round.

## Acceptance criteria

1. Met: `tests/test_project_provision.py`.
2. Met by hand: the entry was fetched, and the one the old message advised was not.

## Records

None changed.

## This repository's two rules

- **Bare `pytest`, as CI runs it:** `10448 passed, 199 skipped`, none failed, at `553dc3498`, on Python 3.14, the files split over four `pytest` commands run at the same time. After it only one message and its test changed, and two guides; the eight test files that use them passed on Python 3.12 and 3.14. CI ran the whole suite on what was merged, `4f7aac512`, on Python 3.11 and 3.14: passed (run 50431893447).
- **`documentation-sync`** was run over the whole difference. Its triggers fire for the changelog and the release note, and all are updated.

## Findings

- **Left as it is:** "no manifest lists it; add it to …" does not mention a repository either. The project may already be on the machine, so it need not.
