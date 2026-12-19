---
verdict: accepted
judges: 1
---

# Review round 1 — Run the records check when a forced move leaves implementation past the next stage

**Who reviewed.** A separate read-only agent that did not write the code read `cd9f2478d..ff7b7d58e` and `c3a9c0431` against the specs, ran the affected tests on Python 3.12 and 3.14, broke the code in copies of its own, and tried the commands. It compared every pair of stages, under every combination of disabled stages, with its own version of the spec's rule, and found no difference. It recommended accepting this item. The session that wrote the code wrote this round.

## Acceptance criteria

1, 3, 8. Met: the `test_tcw255_…` tests in `tests/work/test_advance.py`, and by hand.
2, 7. Met: `tests/work/test_advance.py`.
4, 5, 6. Met: `tests/work/test_stage_table.py`, and the reviewer's comparison.

## Records

`tcw.capabilities/work/advance-a-work-item` says when the records check runs.

## This repository's two rules

- **Bare `pytest`, as CI runs it:** `10347 passed, 199 skipped, 1 failed` at `de6d5623a`, on Python 3.14, the files split over eight `pytest` commands run at the same time. The one failure was `tests/test_no_node.py`, whose list of functions that may say "node" lacked a new one; it was added in `277e57ac8`, which changes that test file alone, and the file passes. The fixes after it (`dfa4b1b4c`) were tested with the 126 test files that use the changed code or read TCW's source, all passing. CI ran the whole suite on what was merged, `5a51bec77`, on Python 3.11 and 3.14: passed, both jobs and the web build (run 50423220824).
- **`documentation-sync`** was run over the whole difference. Its triggers fire for three guides, the `configure` skill, the changelog and the release note, and all are updated.

## Findings

- **Accepted, mended.** The linking guide still said that the gate runs only before the stage after `implement`.
- **As the spec says:** the only moves newly refused without `--force` are from `discarded` to `qa` or `completed`.
