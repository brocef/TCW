---
verdict: accepted
judges: 1
---

# Review round 1 — Check the 2.8 migration guide's names against the two versions' own code

**Who reviewed.** A read-only agent that wrote none of the code reviewed the four items of the batch together, in two rounds. Its last report left one lookup of TCW-163 and one sentence of TCW-221 to correct; both were, the first with a test. No third round was held. The session that wrote the code wrote this round.

## Acceptance criteria

1 to 5. Met: `tests/test_migration_guide.py`.

## Records

None declared, and none changed.

## This repository's two rules

- **Bare `pytest`, as CI runs it:** The full suite on the merged commit 309fc2fec, on macOS: 11,194 passed, 201 skipped, none failed, on Python 3.12.13 and on 3.14.6. CI on what was merged: run 50467868662 on commit 309fc2fec passed (Python 3.11 and 3.14, and the web build).
- **`documentation-sync`** was run over the whole difference, and each entry whose trigger fires is written.

## Findings

Round 1, three findings, all accepted: the test for `created` could not fail, flags written alone in the second column were not checked, and two commands could lose their rows unnoticed. Round 2: nothing.
