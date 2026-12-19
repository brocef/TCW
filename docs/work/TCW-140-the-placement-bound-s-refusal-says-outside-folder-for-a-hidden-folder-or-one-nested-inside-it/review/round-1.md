---
verdict: accepted
judges: 1
---

# Review round 1 — Say which part of the rule a refused clone location breaks

**Who reviewed.** A separate read-only agent that did not write the code read `origin/main...c83c6abac` against the seven specs, ran the affected tests on Python 3.12 and 3.14, ran the new tests against the old code, and tried the commands in projects of its own. A second one read the answer to the finding. It accepted this item. The session that wrote the code wrote this round.

## Acceptance criteria

1, 3. Met: `tests/test_project_provision.py`, and three of the places by hand.
2. Met: `tests/test_fetch_project.py`.
4. Met: `docs/guide/multi-repo.md`.

## Records

None changed.

## This repository's two rules

- **Bare `pytest`, as CI runs it:** `10448 passed, 199 skipped`, none failed, at `553dc3498`, on Python 3.14, the files split over four `pytest` commands run at the same time. After it only one message and its test changed, and two guides; the eight test files that use them passed on Python 3.12 and 3.14. CI ran the whole suite on what was merged, `4f7aac512`, on Python 3.11 and 3.14: passed (run 50431893447).
- **`documentation-sync`** was run over the whole difference. Its triggers fire for the guide, the changelog and the release note, and all are updated.

## Findings

- **Accepted, mended.** Some reasons were untrue of the place named: a path that ends in a link, one that cannot be followed, and one ending in `..`. `tests/test_fetch_project.py` has six such places.
