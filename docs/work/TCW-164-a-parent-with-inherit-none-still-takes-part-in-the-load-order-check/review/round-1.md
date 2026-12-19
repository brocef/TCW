---
verdict: accepted
judges: 1
---

# Review round 1 — Leave a parent that passes nothing out of a load-order conflict

**Who reviewed.** A read-only reviewer that did not write the code read the whole branch and tried the cases on Python 3.14 and, for closed folders, 3.12, and read the corrections its findings led to. Its last report accepts all four items. A second read-only reviewer read the two small corrections that came after it, to the folder check of TCW-258 and to a phrase of TCW-164's warning, and accepts both. The session that wrote the code wrote this round.

## Acceptance criteria

1 to 6. Met: `tests/test_load_order.py`; 1 also by hand through `tcw validate`.
7 and 8. Met: `tests/migrate/test_migrate_extends.py`. Every order the tests named before is unchanged. With the re-check of predictions switched off, the same three tests fail before and after the change.

## Records

`cli/read-ancestors-in-one-load-order`: what happens when no order keeps every list.

## This repository's two rules

- **Bare `pytest`, as CI runs it:** The full suite, on the merged code of all seventeen items that go out together: 10,643 passed, 201 skipped, none failed, on Python 3.14.6 and the same on 3.12.13. After the last corrections, the tests of every file they touch pass on both. CI on what was merged: run 50443549110 passed, for Python 3.11, Python 3.14 and the web app.
- **`documentation-sync`** was run over the whole difference. Its triggers fire for two guides, the changelog and the release note, and all are updated.

## Findings

- **Checked, no defect.** On 6,000 random graphs every project without a warning kept its order, and 919 lost the warning. In each of those, every list of parents that passes something was kept.
- **Accepted.** When a conflict remained, the warning could name one that only a link passing nothing takes part in, so that following it did not end the warning. It now names the conflict among the other links, and a suggested reorder is one that ends the warning. With a test. The reviewer compared 40,000 random families before and after: no load order changed, and all 4,783 suggestions end the warning.
- **Accepted.** The suggestion said that it keeps every other project's own order, which is not so for links that pass nothing. It says so now.
- **Accepted, from the second reviewer.** That new sentence was untrue for a project reached only through a parent that passes nothing on. It now speaks of the projects this one inherits from, and the guide shows this form.
- **Accepted, from the second reviewer.** Another order of the same list sometimes keeps every list, and the first one found was suggested. One that keeps them all now comes first, with a test. On 24,000 random families no load order changed, all 2,959 suggestions end the warning, and no sentence was untrue.
- **Accepted.** The test over random families had only links that pass everything. It now runs with links that pass nothing too.
- **Not changed.** In 2 of 460 random migrated families, D8 and the later warning differ in a new way, where the run never read a far project's links. That limit is older than this change.
