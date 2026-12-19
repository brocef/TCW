---
verdict: accepted
judges: 1
---

# Review round 1 — Keep a project that extends names when tcw migrate cannot read a project far above it

**Who reviewed.** A read-only reviewer that did not write the code. It first read the change, then tried three families of its own in copies of the code before and after. The session that wrote the code wrote this round.

## Acceptance criteria

1 and 2. Met: `tests/migrate/test_migrate_unread_upstream.py`, in both orders; 1 for both stores, 2 for the taxonomy.
3 and 4. Met: the other tests of `tcw migrate` pass unchanged.

## Records

None declared, and none changed.

## This repository's two rules

- **Bare `pytest`, as CI runs it:** All tests of `tcw migrate`: all pass on Python 3.12.13 and 3.14.6. On the code before, 5 of the 7 new tests fail, each for the missing parent. The full suite is the one CI runs. CI on what was merged: run 50443549110 passed, for Python 3.11, Python 3.14 and the web app.
- **`documentation-sync`** was run over the whole difference. Its triggers fire for the changelog and the release note, and both are written.

## Findings

- **Accepted; the reason for its first rejection.** The release note, the changelog and the spec said that only a project migrated before its parents lost the link. With an `upstream` entry of its own it happens in either order. Corrected, with a test.
- **Accepted.** A new test used `w`, a project ID that TCW reserves, and failed for that. Renamed; on the code before it fails for the missing parent.
- **Accepted.** A link that is not needed can let another project win, so it does not "add nothing". The spec, the guide and the comment in the code say so now. The link is still written: without it, something inherited is lost and no message says so.
- **Recorded in the spec.** Predicting the links of a related project that extends one not on this machine now stops the run (B5), as it did already where every project was read.
- **Separate.** A loop through a project the run does not read can be missed. That belongs to TCW-211.
