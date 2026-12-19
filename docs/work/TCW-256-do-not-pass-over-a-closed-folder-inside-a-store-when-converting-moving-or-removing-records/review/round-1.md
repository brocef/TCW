---
verdict: accepted
judges: 1
---

# Review round 1 — Do not pass over a closed folder inside a store when converting, moving or removing records

**Who reviewed.** A separate read-only agent that did not write the code read `origin/main...c83c6abac` against the seven specs, ran the affected tests on Python 3.12 and 3.14, ran the new tests against the old code, and tried the commands in projects of its own. It rejected this item. A second one rejected the answer too. A third one judged each of the eleven criteria on Python 3.12 and 3.14, broke seven parts of the change one at a time, each time making a test fail, and accepted it. The session that wrote the code wrote this round.

## Acceptance criteria

1 to 6. Met: `tests/test_closed_folders.py`, and 1 to 4 by hand.
7. Met: `tests/test_closed_folders.py`, for a store at its own path, below a closed folder and in a fetched checkout; by hand for the first.
8, 9. Met: `tests/test_closed_folders.py`.
10. Met: `tests/work/jira/test_jira_nested.py`.
11. Met: 3.12 and 3.14 here, 3.11 in CI.

## Records

`capabilities.yaml` names seven records, and each says when its command refuses or what it reports.

## This repository's two rules

- **Bare `pytest`, as CI runs it:** `10448 passed, 199 skipped`, none failed, at `553dc3498`, on Python 3.14, the files split over four `pytest` commands run at the same time. After it only one message and its test changed, and two guides; the eight test files that use them passed on Python 3.12 and 3.14. CI ran the whole suite on what was merged, `4f7aac512`, on Python 3.11 and 3.14: passed (run 50431893447).
- **`documentation-sync`** was run over the whole difference. Its triggers fire for the guide, the changelog and the release note, and all are updated.

## Findings

- **Accepted, mended, from the first review:** a rename passed over a store closed whole; nothing mentioned a closed `resources/` or stage folder; `tcw validate` added warnings about what it could not know; `tcw capabilities reset` gave the wrong reason; `tcw taxonomy rm` went ahead beside capabilities it could not read.
- **Accepted, mended, from the second:** the same for a store in a fetched checkout, and for a folder deeper in `resources/` or a stage folder; `tcw work tickets adopt` could make a second folder for a key, which this change had made worse; a store path that no system takes stopped a rename.
- **Filed as TCW-258, from the third:** a fetched store below a closed folder is still passed over by a rename, and two wordings of `tcw validate` for a closed store are wrong. `main` did the same before this change.
- **As the spec says:** a closed folder whose name starts with a dot is not looked for.
