---
verdict: accepted
judges: 1
---

# Review round 1 — Migrate reads a migrated project's manifests where TCW 4 would skip them

**Who reviewed.** A read-only reviewer that did not write the code, in two rounds. It rejected the first and accepted the second. The session that wrote the code wrote this round.

## Acceptance criteria

1 to 5. Met: `tests/migrate/test_migrate_family_lookup.py`, each checked against TCW 4's own registry in the same layout.

## Records

None declared, and none changed.

## This repository's two rules

- **Bare `pytest`, as CI runs it:** The whole suite, split by file, on the merged code: 11,026 tests passed, none failed and 201 were skipped, on Python 3.12.13 and on 3.14.6. CI on what was merged: run 50453359493 passed, for Python 3.11, Python 3.14 and the web app.
- **`documentation-sync`** was run over the whole difference, and each entry whose trigger fires is written.

## Findings

- **Accepted; the reason for the rejection.** The active project's own entry was left out beside a damaged manifest of a relative that names no other project. Fixed, with a test that mends the file afterwards.
- **Accepted.** An entry for a TCW 3 clone was left out without a word when the personal manifest is damaged. The run stops with B3 and names the problem, and a test holds it.
- **Accepted.** The guide and the release note said that every damaged manifest stops the run, and the message said "correct the manifest" also where TCW has to be upgraded. Corrected.
- **Rejected.** A stop could be forgotten when the list of blockers is set back. The reviewer tried whole runs and lost none: each round records the stop again.
- **Separate.** Three more cases in which migrate places a project where TCW 4 refuses to: TCW-261.
