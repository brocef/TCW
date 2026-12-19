---
verdict: accepted
judges: 1
---

# Review round 1 — Make tcw migrate stop where TCW 4 refuses the place a migrated relative's manifest gives

**Who reviewed.** A read-only agent that wrote none of the code reviewed the four items of the batch together: two rounds for all four, a third for TCW-261 and the one line of TCW-239 still open, and two more for TCW-261. Its recommendation for TCW-227, TCW-239 and TCW-93 was to accept. Its last word on TCW-261 was not done, for one rare layout and three sentences, with no need for another full round once they were corrected with a test; they were. The session that wrote the code wrote this round.

## Acceptance criteria

1 to 5. Met: `tests/migrate/test_migrate_family_lookup.py`, which asks TCW 4 the same questions, and runs the whole command and then `tcw validate`.

## Records

None declared, and none changed.

## This repository's two rules

- **Bare `pytest`, as CI runs it:** The full suite on the merged commit 0cb8dd4f6, on macOS: 11,123 passed, 201 skipped, none failed, on Python 3.12.13 and on 3.14.6. CI on what was merged: run 50461238427 on commit 0cb8dd4f6 passed (Python 3.11 and 3.14, and the web build).
- **`documentation-sync`** was run over the whole difference, and each entry whose trigger fires is written.

## Findings

- **Accepted, from round 1.** Three runs stopped that TCW 4 has nothing against: a 3.x copy that the search finds, an entry for a project that nobody needs, an entry for the active project. Design 3 and 4 and criterion 5 were added for this.
- **Accepted.** A configuration that cannot be read, or of an unknown version, and a folder that cannot be listed, were not refused.
- **Accepted, from round 2.** The second of these was cured in the walk and not in the command. The tests run the command now.
- **Accepted.** Two lines for one cause, in two layouts.
- **Narrowed.** The parents of an upstream project are not checked, as before. The spec says so.
- **Accepted, from round 3.** A project that one relative misplaces and another places right was taken for absent, and references could be written wrongly without a word. The right placement counts now, whatever the order.
- **Not taken up.** When this run looks ahead at another project's own later run, a conflict there is not reported. That run reports it. The reviewer agreed.
- **Accepted, from round 4.** A wrong entry in the manifest of a project below stopped runs that asked for an ancestor. TCW 4 walks up before it reads any child, so such an entry is passed over.
- **Accepted.** Three documents said that a wrong entry always stops the run.
- **Accepted, from round 5.** The same, where the ancestor comes from an `extends` entry. Three sentences were still too wide. The reviewer saw no need for another full round after this fix, so none was held: the new test fails without the fix, and the full suite ran again.
- **Split off.** A reference to an ancestor that a nearer manifest misplaces does not resolve after the run. The base has the same defect: TCW-263.
