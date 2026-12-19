---
verdict: accepted
judges: 1
---

# Review round 1 — Read the projects above an upstream project when migrate predicts a load order

**Who reviewed.** Read-only agents that wrote none of the code reviewed both items, in four rounds. All four rejected TCW-211. The second, the first that covered TCW-210, accepted it. What the fourth found, and a manifest entry for a reference written in full by hand, was corrected or added with tests, and its families were run again. No fifth round was held, so those last corrections were not read by anyone else. The session that wrote the code wrote this round.

## Acceptance criteria

1 to 6. Met: `tests/migrate/test_migrate_unread_upstream.py`, `tests/migrate/test_migrate_extends.py`, and the measurement. Measured on 600 random families in 3,518 runs: the load order each run names is the one `tcw validate` names at the end in all of them (before the change, in 3,471). 280 of the runs end with a load-order warning, and 356 did before. Three end with one only now; in the one that was looked at, the reorder made without a message before had changed which project wins. This was measured one commit earlier; the last commit changes only which manifest entries are written for references, and these families have none.

## Records

None declared, and none changed.

## This repository's two rules

- **The suite, as CI runs it:** The full suite on commit e03d2779e, whose code is what was merged, on macOS: 11,280 passed, 201 skipped, none failed, on Python 3.12.13 and on 3.14.6. CI on what was merged: run 50483501971 on commit 46b3725da passed (Python 3.11 and 3.14, and the web build).
- **`documentation-sync`** was run over the whole difference, and each entry whose trigger fires is written.

## Findings

Round 1: a reference stopped that TCW 3 accepts, a run stopped for a project that is not on this machine, a missing manifest entry, an entry for a missing folder that hid a project, stops that the spec did not name, and superfluous A8 lines. Round 2: two references given to the wrong project, the first round's reference and manifest faults in two more cases, one more stop for a missing project, and a lost B14. All accepted and corrected, each with a test. Round 3: a reference given to a child that lacks the term, a lost stop (B5) for a parent at a missing folder, a reference with two readings decided without a message, and a project read although its folder is missing. All corrected. Round 4: a project lost when a child names the one that leads to it, and two uncertain readings decided without a message. Both corrected. Not taken up from round 4: going by a term folder that shows TCW 3 did not read a project. The folder may have been added after that project moved to TCW 4, so the run stops and asks, or takes the reading that TCW 3 accepted; the spec says so. Left: a chain of 300 upstream projects ends in Python's recursion limit; manifests that disagree, with a project that has no entry of its own, can be asked in another order after a reorder. An answer that depends on what is asked first is on TCW-264.
