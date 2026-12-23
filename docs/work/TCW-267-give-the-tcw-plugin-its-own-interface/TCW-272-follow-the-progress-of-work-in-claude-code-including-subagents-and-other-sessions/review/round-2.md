---
verdict: rejected
judges: 2
---

# Review round 2

The same separate reviewer checked implement round 2, at `f0bfc3155`. The lead session accepts all findings.

## Checks

- `python scripts/run_tests.py -j 8`: 11885 passed, 201 skipped. The mod's tests: 816 passed.
- Findings 1, 2 and 4 to 7 of round 1 are settled. Twelve of the reviewer's 13 new breaks were noticed.

## What implement must do

1. A move that worked is called "not moved" while Jira's list is late, which round 2 brought in: after `--to spec`, as the
   review stage tells agents to send an item back, and after a second try, as `advance A || advance A --force`.
2. The same for a move whose output is thrown away and followed by `echo "exit $?"`, or cut by `head -1`.
3. A test for more stage lines than moves.

## Criteria

Criterion 4 is not met because of point 1. The others are as in round 1.
