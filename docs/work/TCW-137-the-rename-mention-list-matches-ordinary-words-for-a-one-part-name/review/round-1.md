---
verdict: accepted
judges: 1
---

# Review round 1 — The rename mention list matches ordinary words for a one-part name

**Who reviewed.** A read-only reviewer that did not write the code, with the spec, the plan and the differences. Its verdict was not to merge before two findings were corrected. The session that wrote the code wrote this round.

## Acceptance criteria

1 to 4. Met: the parametrized test and the two tests after it in `tests/test_rewrite.py`, and the QA run in the example project.

## Records

None declared, and none changed.

## This repository's two rules

- **The suite, as CI runs it:** 11,445 tests pass and 201 are skipped on Python 3.14 and on 3.12, on the four items merged together (TCW-193, TCW-205, TCW-137, TCW-264). CI on what was merged: green on commit f4e7a7c37 (run 50495862228: the suite on Python 3.11 and 3.14, and the web build).
- **`documentation-sync`** was run over the whole difference, and each entry whose trigger fires is written.

## Findings

All four findings that belong to the change were accepted and corrected, each with a test:

1. A term in a capability's field (`--field Subject=book`) was not listed.
2. A name after `=`, a command after a pipe, and a quoted folder after `-C` were missed.
3. The guide and the release note said "one word" where the rule is "no `/` in the name".
4. Two parts of the pattern had no test.

Left, as the reviewer also says: forms no document uses (a command continued on the next line, two spaces, another prompt), and lines that start with a command and name the word later for another reason.

The corrections were tested by breaking each new part of the rule. They had no second review.
