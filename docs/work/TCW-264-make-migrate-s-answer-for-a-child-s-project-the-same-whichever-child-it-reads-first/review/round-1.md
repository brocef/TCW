---
verdict: accepted
judges: 1
---

# Review round 1 — Make migrate's answer for a child's project the same whichever child it reads first

**Who reviewed.** Two read-only agents that wrote none of the code, one after the other. Both rejected the item: the first with four findings to correct, the second with two that blocked and three that did not. The corrections after the second were not reviewed again. They were checked with every layout of that reviewer, in 65 runs of which none differs from what TCW 4 says, and with random families. The session that wrote the code wrote this round.

## Acceptance criteria

1 to 6. Met: `tests/migrate/test_migrate_family_lookup.py`, the 2,000 families, and the measurement. On 600 random families (3,518 runs), `tcw migrate` names the load order that `tcw validate` reports at the end in every run.

## Records

None declared, and none changed.

## This repository's two rules

- **The suite, as CI runs it:** 11,445 tests pass and 201 are skipped on Python 3.14 and on 3.12, on the four items merged together (TCW-193, TCW-205, TCW-137, TCW-264). CI on what was merged: green on commit f4e7a7c37 (run 50495862228: the suite on Python 3.11 and 3.14, and the web build).
- **`documentation-sync`** was run over the whole difference, and each entry whose trigger fires is written.

## Findings

First review, all accepted and corrected:

- The run stopped where its own new entry settles the question, when a manifest that is read first makes it write that entry.
- A result that no order decided before came to depend on the order, and could name another copy.
- An ancestor's question that a child's manifest answered was not compared again.
- The release note, the guide, the changelog and the spec claimed too much.

Second review, all accepted and corrected:

- The run stopped where only an `extends` names the project, though it then gets an entry of its own.
- The run stopped where a child was read before the manifest that answers the question in TCW 4. The project's own parents are asked first now.
- In one layout the order still decided, because two places followed different rules. Both follow one now, which changes a rule of TCW-261.
- The spec's Non-goals did not describe the results that still go through. They give the counts now.
- One test did not reach the code it was meant for. It uses another layout now.

Left as they are, and named in the spec: two copies of one project that TCW 4 reads both, a conflict that only the entry of this run makes, and a conflict above an upstream project that nothing needs.
