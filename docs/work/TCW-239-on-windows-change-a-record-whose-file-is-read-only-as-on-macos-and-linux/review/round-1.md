---
verdict: accepted
judges: 1
---

# Review round 1 — On Windows, change a record whose file is read-only, as on macOS and Linux

**Who reviewed.** A read-only agent that wrote none of the code reviewed the four items of the batch together: two rounds for all four, a third for TCW-261 and the one line of TCW-239 still open, and two more for TCW-261. Its recommendation for TCW-227, TCW-239 and TCW-93 was to accept. Its last word on TCW-261 was not done, for one rare layout and three sentences, with no need for another full round once they were corrected with a test; they were. The session that wrote the code wrote this round.

## Acceptance criteria

1 to 4 and 6. Met: `tests/test_removal.py`. 5. Not checked: no Windows machine took part. The test is there, and runs in the suite on every system.

## Records

None declared, and none changed.

## This repository's two rules

- **Bare `pytest`, as CI runs it:** The full suite on the merged commit 0cb8dd4f6, on macOS: 11,123 passed, 201 skipped, none failed, on Python 3.12.13 and on 3.14.6. CI on what was merged: run 50461238427 on commit 0cb8dd4f6 passed (Python 3.11 and 3.14, and the web build).
- **`documentation-sync`** was run over the whole difference, and each entry whose trigger fires is written.

## Findings

- **Accepted.** The stand-in for Windows refused `os.remove` and not `os.unlink`, so the old way of cleaning up passed.
- **Accepted.** The test for a link passed without the check it is for.
- **Accepted.** A Ctrl-C between making the file writable and moving over it left it writable. It is read-only again now, and so is a file whose deletion is interrupted (TCW-236).
