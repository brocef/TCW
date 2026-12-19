---
verdict: accepted
judges: 1
---

# Review round 1 — Name the personal manifest that is read in a linked worktree

**Who reviewed.** A read-only reviewer that did not write the code read the whole branch, ran the messages on both Python versions, and accepted all seven items after the fixes below, on condition that the suite passes. The session that wrote the code wrote this round.

## Acceptance criteria

1, 2. Met: `tests/test_manifest_worktree.py` for the messages of the lookup, and `tests/test_project_provision.py` for one of provisioning; its other two use the same function.
3. Met: the same file, and by hand.

## Records

None declared, and none changed.

## This repository's two rules

- **Bare `pytest`, as CI runs it:** The full suite, on the merged code of all seventeen items that go out together: 10,643 passed, 201 skipped, none failed, on Python 3.14.6 and the same on 3.12.13. CI on what was merged: run 50443549110 passed, for Python 3.11, Python 3.14 and the web app.
- **`documentation-sync`** was run over the whole difference. Its triggers fire for the guide, the changelog and the release note, and all are updated.

## Findings

- **Accepted.** `_changed_answer` named a file the lookup does not read when the asking project is in a linked worktree and the active one is not. Mended, with a test.
- **Accepted.** No test covered provisioning in a worktree that borrows the file. One was added.
- **Not changed.** Two general texts name the file by its short name. The spec now lists them under non-goals.
