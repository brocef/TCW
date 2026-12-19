---
verdict: accepted
judges: 1
---

# Review round 1 — Test where a clone goes when a worktree's path lands on a 3.x copy

**Who reviewed.** A read-only reviewer that did not write the code read the whole branch, ran the messages on both Python versions, and accepted all seven items after the fixes below, on condition that the suite passes. The session that wrote the code wrote this round.

## Acceptance criteria

1. Met: `test_a_clone_goes_where_the_lookup_reads_a_3x_copy`. With the test in `_read_from` made to ask for a 4.0 project alone, the folder it gives is the one beside the main checkout, and this test is the only one of its file that fails.

## Records

None declared, and none changed.

## This repository's two rules

- **Bare `pytest`, as CI runs it:** The full suite, on the merged code of all seventeen items that go out together: 10,643 passed, 201 skipped, none failed, on Python 3.14.6 and the same on 3.12.13. CI on what was merged: run 50443549110 passed, for Python 3.11, Python 3.14 and the web app.
- **`documentation-sync`** was run over the whole difference. Only the changelog's trigger fires.

## Findings

- None.
