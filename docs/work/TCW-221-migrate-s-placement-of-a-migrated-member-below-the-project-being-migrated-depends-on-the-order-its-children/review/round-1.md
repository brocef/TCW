---
verdict: accepted
judges: 1
---

# Review round 1 — Place a migrated child the same way whatever the order of the children

**Who reviewed.** A read-only agent that wrote none of the code reviewed the four items of the batch together, in two rounds. Its last report left one lookup of TCW-163 and one sentence of TCW-221 to correct; both were, the first with a test. No third round was held. The session that wrote the code wrote this round.

## Acceptance criteria

1 to 4. Met: `tests/migrate/test_migrate_family_lookup.py`, and every other test of `tcw migrate`. In 400 random families the order decides in 7, and in 16 before.

## Records

None declared, and none changed.

## This repository's two rules

- **Bare `pytest`, as CI runs it:** The full suite on the merged commit 309fc2fec, on macOS: 11,194 passed, 201 skipped, none failed, on Python 3.12.13 and on 3.14.6. CI on what was merged: run 50467868662 on commit 309fc2fec passed (Python 3.11 and 3.14, and the web build).
- **`documentation-sync`** was run over the whole difference, and each entry whose trigger fires is written.

## Findings

Round 1: three more layouts in which the order decides. One is fixed here (a project that one child finds nowhere), one became B20 in every order, and one is TCW-264. The notes claimed too much, and were narrowed. Round 2: one sentence of the release note was still too wide, corrected. Two findings that main has too went to TCW-264.
