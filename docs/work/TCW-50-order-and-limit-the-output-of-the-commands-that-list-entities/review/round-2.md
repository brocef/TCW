---
verdict: accepted
judges: 2
---

# Review round 2 — Say how many rows there are as `gh` does it

**Who reviewed.** An independent read-only agent, which wrote none of the code. Codex was asked first and gave no answer, having reached its usage limit. The session that wrote the code checked each finding, corrected it and wrote this round. No further review of the corrections was held.

## Acceptance criteria

1 to 8. Met: `tests/test_list_options.py`, one test of it in a real terminal, `tests/work/test_order.py` and `tests/work/jira/test_jira_read.py`.

## Records

Each record that `capabilities.yaml` names says what the code does.

## This repository's two rules

- **The suite, as CI runs it**, on e7e750bbe: `11608 passed, 201 skipped` on macOS. CI run 51112440291 passed: Linux on Python 3.11, 3.12 and 3.14, and Windows on 3.11 and 3.14.
- **`documentation-sync`** was run over the change: the guides, the records, the changelog and the release note are brought into line.

## Findings

Five, all accepted and corrected: a sample in the guide that the suite runs through a pipe, where the line is never printed; an empty `--assignee` that was not named as a filter; a total called "unfinished" that also counts items at no known stage, which the guide now says; two statements about `tcw work tickets list` that were false; and filters that no test covered.
