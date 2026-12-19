---
verdict: accepted
judges: 1
---

# Review round 1 — Check the version stamps of migrate's records when they are read back

**Who reviewed.** A read-only reviewer that did not write the code read both items and tried them on Python 3.14. It rejected both at first, for five findings, then checked the corrections and accepted both. The session that wrote the code wrote this round.

## Acceptance criteria

1 to 8. Met: `tests/migrate/test_migrate_record_versions.py`, with ten kinds of damaged record. 1, 2, 6 and 8 also by hand.

## Records

None changed, as the spec says.

## This repository's two rules

- **Bare `pytest`, as CI runs it:** The full suite, on the merged code of all seventeen items that go out together: 10,643 passed, 201 skipped, none failed, on Python 3.14.6 and the same on 3.12.13. After the last corrections, the tests of every file they touch pass on both. CI on what was merged: run 50443549110 passed, for Python 3.11, Python 3.14 and the web app.
- **`documentation-sync`** was run over the whole difference. Its triggers fire for the migration guide, the changelog and the release note, and all are updated.

## Findings

- **Accepted.** The record could still lose what it held: a section given twice kept only the last, a section of text was dropped, and a file with only comments was written over. A section of the wrong kind could also stop the run with an error of Python's own. Each is now B21. Any other value in the record is kept.
- **Accepted.** Beside B21, an override was also reported with B9, whose advice, to move the folder by hand, was wrong. It is left out while a source's record cannot be read.
- **Accepted.** A date that cannot exist gave an error that named no file. It is B21 now.
- **Accepted.** A parent's damaged record stopped a run that did not need it. It now stops a run only when an override, or a reference to one of that parent's capabilities, needs it. The spec says so.
- **Accepted.** Tests were missing for a run with no override, for the two forms of a move, and for a second blocker beside B21. All are there now.
- **Not changed.** Comments in a good record are lost when a run adds to it, as in every state file TCW writes. The spec says so. `tcw validate` says only to run `tcw migrate` again for a newer progress record, and that command then gives the right advice.
- **Not a defect.** The reviewer noted, as separate, that a short reference to a path its source moved is taken for the project's own. The record's moves are of overrides, and TCW 3 did not find a source's override by its short name either (`bare_owner_3x` in `tcw/migrate/legacy.py`), so the meaning is kept.
