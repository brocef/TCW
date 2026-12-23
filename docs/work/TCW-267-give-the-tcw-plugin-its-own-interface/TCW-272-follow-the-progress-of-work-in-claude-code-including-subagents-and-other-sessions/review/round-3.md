---
verdict: rejected
judges: 3
---

# Review round 3

The same separate reviewer checked implement round 3, at `9d2fa73f7`. The lead session accepts all findings.

## Checks

- Round 2's findings are settled. Reading the item itself did no harm after `/clear`, with another item in hand, with a
  subagent's move, or with a `tcw` that hangs.
- The whole suite was stopped, since the code had to change. The mod's tests: 824 passed.

## What implement must do

1. A move back in another checkout, as `tcw -C <folder> work advance A --to spec`, leaves an earlier "not moved" and the old
   stage in the footer. Round 2 brought this in.
2. Small: after a move whose stage was printed while Jira's list was late, a later return by someone else never shows.
3. Tests for three breaks in `hand.ts` that went unnoticed.

## Criteria

Criterion 4 is not met because of point 1. The others are as in round 1.
