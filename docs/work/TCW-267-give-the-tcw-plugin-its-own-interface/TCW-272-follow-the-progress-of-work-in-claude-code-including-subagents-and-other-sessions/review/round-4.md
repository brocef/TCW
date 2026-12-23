---
verdict: rejected
judges: 4
---

# Review round 4

The same separate reviewer checked implement round 4, at `25c8fecaa`, and ran its earlier cases again. The lead session
accepts the finding.

## Checks

- Round 3's findings are settled. The 85 forms of commands are read as before. `late.py`, `wrong.py` and `wt.py` are right in
  2.1.357 and 2.1.299.
- The whole suite was stopped to free the computer for other work.

## What implement must do

1. After a `cd` into another checkout in an earlier command, a list read more than a minute after a move puts this
   checkout's old stage back into the footer and the shared entry. The limit of one minute, new in round 4, brought this in.
2. State the known limit of round 4 truly: "not moved" also stays after the next list and after the view is opened.

Rare, and left as it is:

- A plain move with `-C` in a checkout that is behind this one keeps this one's stage. "Not moved" is not said.
- Two refused tries whose output a pipe cuts, followed by `ls` of a folder that holds one later stage.

## Criteria

Criterion 4 is not met because of point 1. The others are as in round 1.
