---
verdict: accepted
judges: 1
---

# Review round 1 — Predict a related project's parent order from what its own run will see

**Who reviewed.** Read-only agents that wrote none of the code reviewed both items, in four rounds. All four rejected TCW-211. The second, the first that covered TCW-210, accepted it. What the fourth found, and a manifest entry for a reference written in full by hand, was corrected or added with tests, and its families were run again. No fifth round was held, so those last corrections were not read by anyone else. The session that wrote the code wrote this round.

## Acceptance criteria

1 to 3. Met: `test_a_related_project_s_order_is_decided_by_what_its_own_run_sees`, and the measurement. Measured on 600 random families in 3,518 runs: the load order each run names is the one `tcw validate` names at the end in all of them (before the change, in 3,471). 280 of the runs end with a load-order warning, and 356 did before. Three end with one only now; in the one that was looked at, the reorder made without a message before had changed which project wins. This was measured one commit earlier; the last commit changes only which manifest entries are written for references, and these families have none.

## Records

None declared, and none changed.

## This repository's two rules

- **The suite, as CI runs it:** The full suite on commit e03d2779e, whose code is what was merged, on macOS: 11,280 passed, 201 skipped, none failed, on Python 3.12.13 and on 3.14.6. CI on what was merged: run 50483501971 on commit 46b3725da passed (Python 3.11 and 3.14, and the web build).
- **`documentation-sync`** was run over the whole difference, and each entry whose trigger fires is written.

## Findings

Round 2, the first that covered this item: the test passed without the change, and the spec's example had the same weakness. Both corrected. In 12,000 random families of the reviewer the change altered 9 predictions, and all 9 then matched what was written.
