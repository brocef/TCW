---
verdict: accepted
judges: 1
---

# Review round 1 — Test that the README and guides' sample output still matches what tcw prints in the example projects

**Who reviewed.** A read-only agent that wrote none of the code reviewed the item once and rejected it, with five findings. All five were corrected, each checked by a test or by repeating the reviewer's case. No second review was held, since only the test module and one sentence changed. The session that wrote the code wrote this round.

## Acceptance criteria

1 to 5. Met: `tests/test_doc_samples.py`, and scenarios 2 and 3 of the QA plan. Each rule of the comparison was broken in turn, and a test fails for each.

## Records

None declared, and none changed.

## This repository's two rules

- **The suite, as CI runs it:** 11,445 tests pass and 201 are skipped on Python 3.14 and on 3.12, on the four items merged together (TCW-193, TCW-205, TCW-137, TCW-264). CI on what was merged: green on commit f4e7a7c37 (run 50495862228: the suite on Python 3.11 and 3.14, and the web build).
- **`documentation-sync`** was run over the whole difference, and each entry whose trigger fires is written.

## Findings

- The lines shown for a correction held `<day>` and `<time>` and lacked the sample's indentation, so following the instruction damaged a sample, and its test then passed. Corrected: the lines are shown as they have to stand, and a sample that holds such a name or lacks its indentation is reported.
- The days that the example holds were read from the working tree, where a file that git ignores could make a right sample fail. They are read from the fresh copy now.
- Two samples failed under a Latin-1 locale. `tcw` is run with UTF-8 now.
- Blank lines at the end of the output were not compared. They are now.
- No test covered a time that the example holds. There is one now.
