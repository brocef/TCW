---
verdict: accepted
judges: 1
---

# Review round 1 — Report two manifests that place one project at different folders

**Who reviewed.** A read-only reviewer that did not write the code, in two rounds. It rejected the first and accepted the second. The session that wrote the code wrote this round.

## Acceptance criteria

1 to 5. Met: `tests/test_manifest_cousins.py`. The reviewer also compared old and new on 2600 generated layouts: each lookup gave the same folder or error.

## Records

Changed, as declared: `cli/validate-a-project`.

## This repository's two rules

- **Bare `pytest`, as CI runs it:** The whole suite, split by file, on the merged code: 11,026 tests passed, none failed and 201 were skipped, on Python 3.12.13 and on 3.14.6. CI on what was merged: run 50453359493 passed, for Python 3.11, Python 3.14 and the web app.
- **`documentation-sync`** was run over the whole difference, and each entry whose trigger fires is written.

## Findings

- **Accepted; the reason for the rejection.** Following the advice could turn the warning into the error "duplicate project id". The warning names the manifest every lookup of the family reads, and a test follows the advice for both folders.
- **Accepted.** With `TCW_NO_PERSONAL_CONFIG` the advice named a file that such a run does not read. It names the shared manifest then, also in the older message for a search that disagrees.
- **Accepted.** The guide gave the order in which projects are listed as the only thing that decides. Corrected.
