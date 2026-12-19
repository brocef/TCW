---
verdict: accepted
judges: 1
---

# Review round 1 — Make the documentation layout checks catch the cases they currently miss

**Who reviewed.** A read-only reviewer that did not write the code, in two rounds. It accepted this item in both. The session that wrote the code wrote this round.

## Acceptance criteria

1 to 4. Met: `tests/test_documentation_layout.py` and `tests/test_repo_lifecycle.py`.

## Records

None declared, and none changed.

## This repository's two rules

- **Bare `pytest`, as CI runs it:** The whole suite, split by file, on the merged code: 11,026 tests passed, none failed and 201 were skipped, on Python 3.12.13 and on 3.14.6. CI on what was merged: run 50453359493 passed, for Python 3.11, Python 3.14 and the web app.
- **`documentation-sync`** was run over the whole difference, and each entry whose trigger fires is written.

## Findings

- **Accepted.** A row without `|` at its start is a row in Markdown, and was neither read nor reported.
- **Accepted.** Only the bound files were written out, not the commands. Both are.
