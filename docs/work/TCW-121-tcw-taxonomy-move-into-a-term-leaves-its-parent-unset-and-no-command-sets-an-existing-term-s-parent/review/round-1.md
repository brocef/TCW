---
verdict: accepted
judges: 1
---

# Review round 1 — Set the parent of an existing term with a command

**Who reviewed.** A read-only reviewer that did not write the code read the whole branch and tried the cases on Python 3.14 and, for closed folders, 3.12, and read the corrections its findings led to. Its last report accepts all four items. A second read-only reviewer read the two small corrections that came after it, to the folder check of TCW-258 and to a phrase of TCW-164's warning, and accepts both. The session that wrote the code wrote this round.

## Acceptance criteria

1 to 8. Met: `tests/test_tree_parents.py`.

## Records

`taxonomy/change-a-terms-parent` is new. `taxonomy/rename-or-move-a-term` says that a move changes no parent, and names the new one.

## This repository's two rules

- **Bare `pytest`, as CI runs it:** The full suite, on the merged code of all seventeen items that go out together: 10,643 passed, 201 skipped, none failed, on Python 3.14.6 and the same on 3.12.13. After the last corrections, the tests of every file they touch pass on both. CI on what was merged: run 50443549110 passed, for Python 3.11, Python 3.14 and the web app.
- **`documentation-sync`** was run over the whole difference. Its triggers fire for the guide, the taxonomy skill, the changelog and the release note, and all are updated.

## Findings

- **Accepted.** The capability record for labels and the guide said that only labels can be set. Both corrected.
- **Accepted.** The warning for a folder was lost when a parent project is not on this machine. Mended, with a test.
- **Not changed.** When the term that owns the folder has the nested term as its own parent, the command in the warning is refused as a loop; the other way out, moving the folder, works. Under `tcw -C` the command is printed without `-C`.
