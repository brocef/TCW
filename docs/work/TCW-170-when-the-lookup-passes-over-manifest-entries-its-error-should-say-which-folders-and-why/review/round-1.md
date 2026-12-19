---
verdict: accepted
judges: 1
---

# Review round 1 — Say which manifest entry the lookup passed over, and why

**Who reviewed.** A read-only reviewer that did not write the code read the whole branch, ran the messages on both Python versions, and accepted all seven items after the fixes below, on condition that the suite passes. The session that wrote the code wrote this round.

## Acceptance criteria

1 to 3. Met: `tests/test_manifest_cousins.py`.
4, 5. Met: `tests/test_manifest_worktree.py`, which also follows the advice and sees that checkout read.
6. Met: `tests/test_worktree_remote_forms.py`, unchanged.

## Records

`cli/find-a-projects-folder-from-its-id`: what the error names.

## This repository's two rules

- **Bare `pytest`, as CI runs it:** The full suite, on the merged code of all seventeen items that go out together: 10,643 passed, 201 skipped, none failed, on Python 3.14.6 and the same on 3.12.13. CI on what was merged: run 50443549110 passed, for Python 3.11, Python 3.14 and the web app.
- **`documentation-sync`** was run over the whole difference. Its triggers fire for the guide, the changelog and the release note, and all are updated.

## Findings

- **Accepted.** An entry passed over is not named when another entry's folder is only missing, against the guide and the record. Both were corrected: the entry to act on there is the other one.
- **Accepted.** "so it was passed over" read badly after a long reason. The error now starts with "one entry was passed over:".
- **Not changed.** The reason for a file that is not valid YAML takes several lines, as in every other message.
