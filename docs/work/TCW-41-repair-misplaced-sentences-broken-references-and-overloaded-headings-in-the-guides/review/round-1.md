---
verdict: accepted
judges: 1
---

# Review round 1 — Repair misplaced sentences, broken references and overloaded headings in the guides

**Who reviewed.** A read-only agent that wrote none of the code reviewed the four items of the batch together, in two rounds. The second round rejected TCW-263 for two small defects and accepted the others. Both were corrected with tests, and no third round was held. The session that wrote the code wrote this round.

## Acceptance criteria

1 to 3. Met: counted and compared with a script.

## Records

None declared, and none changed.

## This repository's two rules

- **The suite, as CI runs it:** The full suite on the merged commit 28ee56f97, on macOS: 11,236 passed, 201 skipped, none failed, on Python 3.12.13 and on 3.14.6. CI on what was merged: run 50472761448 on commit 28ee56f97 passed (Python 3.11 and 3.14, and the web build).
- **`documentation-sync`** was run over the whole difference, and each entry whose trigger fires is written.

## Findings

Round 2, the first that covered this item: nothing is lost, and the headings fit. `pnpm lint` had been left out of the web viewer guide and is back. Left: in `cli.md`, "A covered project that cannot be read" also holds a paragraph on a note that `tcw work show` prints. Moving it would be rewording, which the spec leaves out.
