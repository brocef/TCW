---
verdict: accepted
judges: 1
---

# Review round 1 — Make tcw validate usable as a gate: suppressible references and graded exit codes

**Who reviewed.** A read-only reviewer that did not write the code, in two rounds. It rejected the first and accepted the second. The session that wrote the code wrote this round.

## Acceptance criteria

1 to 8, 10 and 12. Met: `tests/test_known_missing_links.py`, `tests/test_validate_checks.py` and `tests/work/jira/test_jira_validate_remote.py`.
9. Met: each place that ends a check early was broken in turn, 12 in all, and a test fails for each.
11. Met: old and new were compared on 435 runs over example projects and damaged copies. The only difference is the message the criterion names.

## Records

New: `cli/mark-a-link-as-known-to-be-missing`. Changed: `cli/validate-a-project`. Both as declared.

## This repository's two rules

- **Bare `pytest`, as CI runs it:** The whole suite, split by file, on the merged code: 11,026 tests passed, none failed and 201 were skipped, on Python 3.12.13 and on 3.14.6. CI on what was merged: run 50453359493 passed, for Python 3.11, Python 3.14 and the web app.
- **`documentation-sync`** was run over the whole difference, and each entry whose trigger fires is written.

## Findings

- **Accepted, from round 1.** Checks that had not run whole said `pass`. The rule is now strict, and each case has a test.
- **Accepted.** A resource that is not text gave `links: pass`. It says `skip`.
- **Accepted.** With `--allow`, a skipped line did not say `allowed`. It does.
- **Accepted.** Early ends of the Jira checks had no test. Each has one.
