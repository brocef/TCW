---
verdict: accepted
judges: 1
---

# Review round 1 — Keep the comments on a 3.x project's related projects

**Who reviewed.** A read-only agent that wrote none of the code reviewed the four items of the batch together, in two rounds. Its last report left one lookup of TCW-163 and one sentence of TCW-221 to correct; both were, the first with a test. No third round was held. The session that wrote the code wrote this round.

## Acceptance criteria

1 to 6. Met: `tests/test_config_edit.py` and `tests/migrate/test_migrate_manifests.py`.

## Records

None declared, and none changed.

## This repository's two rules

- **Bare `pytest`, as CI runs it:** The full suite on the merged commit 309fc2fec, on macOS: 11,194 passed, 201 skipped, none failed, on Python 3.12.13 and on 3.14.6. CI on what was merged: run 50467868662 on commit 309fc2fec passed (Python 3.11 and 3.14, and the web build).
- **`documentation-sync`** was run over the whole difference, and each entry whose trigger fires is written.

## Findings

Round 1, six findings, all accepted: a comment with a second `#` was written twice; an indented comment of the block above was taken; a comment at the end of an entry's block went to the next project; a project under two relations got both comments twice; comments were lost without a word where `parents:` did not change; a file that main converts was refused. Round 2: the comment of a child that an `extends` turns into a parent was dropped. Accepted, fixed with a test. No third round was held: the reviewer called it one lookup.
