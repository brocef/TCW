---
verdict: accepted
judges: 1
---

# Review round 1 — Check the whole tracked tree, ledgers included, for removed skill names

**Who reviewed.** A read-only reviewer that did not write the tests. It broke a copy for each criterion, and compared the list with the names in git's history. The session that wrote the code wrote this round.

## Acceptance criteria

1 to 5. Met: `tests/test_removed_names.py`. Each rule was also broken once in a copy, and the test failed with the file and the line.
6. Met: read in the tests that had a reader of their own; the review found one more, which uses the shared one now.

## Records

None declared, and none changed.

## This repository's two rules

- **Bare `pytest`, as CI runs it:** The tests of every changed file: 697 passed. Those that scan the `tests/` folder: 1,025 passed. Both on Python 3.12.13 and 3.14.6. Only tests change, so the full suite is the one CI runs. CI on what was merged: run 50443549110 passed, for Python 3.11, Python 3.14 and the web app.
- **`documentation-sync`** was run over the whole difference. No entry's trigger fires: only tests change.

## Findings

- **Accepted; the reason for its rejection.** `tests/test_stage_skills.py` still read the front matter of two skills itself. It uses `tests/skill_files.py` now.
- **Accepted.** The check missed `../tcw-work/SKILL.md`, the form one skill uses to link to another, and a name straight after a `\n` written in a string. It finds both.
- **Accepted.** A comment said wrongly why two names are exempt.
- **Not followed.** `_name_` and a name in capitals are not found. Neither form is used for a skill or a command here.
- **Accepted, from a second reviewer.** A command straight after a written line break, as in `\n/tcw-work`, was still missed. It is found now, with a test.
- A second read-only reviewer read these corrections and accepts them.
