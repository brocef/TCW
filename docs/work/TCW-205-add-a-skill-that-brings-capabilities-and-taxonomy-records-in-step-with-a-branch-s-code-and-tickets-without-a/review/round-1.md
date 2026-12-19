---
verdict: accepted
judges: 1
---

# Review round 1 — Add a skill that brings capabilities and taxonomy records in step with a branch's code and tickets, without a work item

**Who reviewed.** A read-only reviewer that did not write the code, with the spec, the plan and the differences. Its verdict was not to merge before four findings were corrected. The session that wrote the code wrote this round.

## Acceptance criteria

- 1. Met: the front matter, `agents/openai.yaml`, and `tests/test_sync_records_skill.py`. The reviewer searched for every list that names `extras-triage-issues` and found none missed.
- 2. Met: `tests/test_sync_records_skill.py` and the trials.
- 3. Met: the reviewer found no repeated rule, and `tests/test_one_owner_per_fact.py` passes.
- 4. Met by the trials in the QA findings.
- 5. Met: the suite above.

## Records

New: the capability `skills/extras-sync-records` and the Feature `extras-sync-records-skill`. `capabilities.yaml` declares both.

## This repository's two rules

- **The suite, as CI runs it:** 11,445 tests pass and 201 are skipped on Python 3.14 and on 3.12, on the four items merged together (TCW-193, TCW-205, TCW-137, TCW-264). CI on what was merged: green on commit f4e7a7c37 (run 50495862228: the suite on Python 3.11 and 3.14, and the web build).
- **`documentation-sync`** was run over the whole difference, and each entry whose trigger fires is written.

## Findings

All nine findings were accepted and corrected:

1. After the change has joined the other line its range is empty, and the skill would have said that nothing needs changing. It now says that nothing was compared, and asks for a range.
2. With a parent project missing, records can be neither added nor renamed. The skill now says so in the rows, and that `skip` in `tcw validate` is not a pass.
3. The wording instructions are read for each project that gets a record.
4. The situation S-13 stood under the wrong heading.
5. The group "a source is silent" had gone from the text. It is back, inside "Behind".
6. A test claimed more than it checked.
7. Two requirements of S-13 were not true as written.
8. The pointer in the `taxonomy` skill also sent an agent that adds one term to a person.
9. The evidence for criterion 4 is now in the records.

The corrections had no second review.
