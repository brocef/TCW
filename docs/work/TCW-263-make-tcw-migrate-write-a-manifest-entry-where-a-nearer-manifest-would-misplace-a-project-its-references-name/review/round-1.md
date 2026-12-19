---
verdict: accepted
judges: 1
---

# Review round 1 — Write a manifest entry for a project that only the references name

**Who reviewed.** A read-only agent that wrote none of the code reviewed the four items of the batch together, in two rounds. The second round rejected TCW-263 for two small defects and accepted the others. Both were corrected with tests, and no third round was held. The session that wrote the code wrote this round.

## Acceptance criteria

1 to 6. Met: `tests/migrate/test_migrate_family_lookup.py`.

## Records

None declared, and none changed.

## This repository's two rules

- **The suite, as CI runs it:** The full suite on the merged commit 28ee56f97, on macOS: 11,236 passed, 201 skipped, none failed, on Python 3.12.13 and on 3.14.6. CI on what was merged: run 50472761448 on commit 28ee56f97 passed (Python 3.11 and 3.14, and the web build).
- **`documentation-sync`** was run over the whole difference, and each entry whose trigger fires is written.

## Findings

Round 1, seven findings. Accepted and fixed: a wrong path in a linked worktree, which made a right run wrong; two layouts in which the new entry stopped a run; two in which the entry was missing; two tests that proved nothing; and statements that promised too much. Kept on purpose: the error for a project that is still 3.x. Round 2, two findings, both accepted and fixed with tests: the manifest parser's own check could still stop the run, and in a set of worktrees kept beside each other a short path became this person's own folder. Left: where the folder is TCW 3's own clone, the run no longer warns that cleaning tools may empty that cache. The line names the folder.
