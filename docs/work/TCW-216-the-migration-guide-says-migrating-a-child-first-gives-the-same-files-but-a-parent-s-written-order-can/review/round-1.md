---
verdict: accepted
judges: 1
---

# Review round 1 — The migration guide says migrating a child first gives the same files, but a parent's written order can differ

**Who reviewed.** A read-only reviewer that did not write the text. It checked each text against the code, and tried 322 families of projects and the two installs. The session that wrote the code wrote this round.

## Acceptance criteria

1 and 2. Met: read in the guide, and compared with what three families were written as in both orders: the same with upstreams that pass nothing, different in two of three with upstreams that pass capabilities.

## Records

None declared, and none changed.

## This repository's two rules

- **Bare `pytest`, as CI runs it:** The full suite, on the merged code of all seventeen items that go out together: 10,643 passed, 201 skipped, none failed, on Python 3.14.6 and the same on 3.12.13. After the last corrections, the tests of every file they touch pass on both. CI on what was merged: run 50443549110 passed, for Python 3.11, Python 3.14 and the web app.
- **`documentation-sync`** was run over the whole difference. No other entry's trigger fires: nothing in the code changes, so there is no changelog entry and no release note.

## Findings

- **A separate fault in `tcw migrate`.** Migrating a child first could leave out a project it extends, without a word. Filed and mended as TCW-259.
- **Not followed up.** In 1 of 322 families, migrated parents first, `tcw validate` later gave a load-order warning that no D8 report had announced. TCW-210 to 213 are about such predictions.
