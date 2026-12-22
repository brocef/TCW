---
verdict: rejected
judges: 1
---

An independent, read-only reviewer read the whole change at `bb8934d0f`; this is
its assessment. Three text errors have to be corrected. Nothing else does.

1. `docs/guide/linking-and-validation.md` quotes the finding about an inheritance
   file from before TCW 2.5.0 without its first words, though the guide says each
   finding is quoted as printed.
2. `docs/capabilities/cli/declare-a-related-projects-home-repository` still says
   "connected project" once.
3. Seven links in `docs/development/documentation.md` go to the right section under
   its old title.

| Criterion | Result | Evidence |
| --- | --- | --- |
| 1 Headings | met | all ten guides compared with their outlines; each difference is in `combined.md` or the implement round |
| 2 Contents test | met | 13 changes to a copy of the guides, and five to the test's own logic, each failed it |
| 3 Ledgers | not met | error 2; everything else declared is right, the eight objects the gate could not compare included |
| 4 "Record" | met | only the verb, the names under Non-goals, quoted output and the migration's files are left |
| 5 The rule | met | `documentation.md` states it, and its links resolve |
| 6 Gate's name | met | a refused move prints `ledger gate:`. The old name is left once, in the 4.5.0 changelog line that announces the rename, which the criterion read literally forbids: a flaw in the criterion |
| 7 Wrong statements | met | the twelve lines of `combined.md` checked one by one |
| 8 No lost fact | not met | error 1; all 16 rows of the round's table are right |
| 9 Suite | met | 11,659 passed, 202 skipped at `397158047` |
