---
verdict: accepted
judges: 1
---

# Review round 1 — Say which manifest entry settles one project ID found in two folders

**Who reviewed.** A separate read-only agent that did not write the code read `origin/main...c83c6abac` against the seven specs, ran the affected tests on Python 3.12 and 3.14, ran the new tests against the old code, and tried the commands in projects of its own. A second and a third one read the answers to the findings. It accepted this item. The session that wrote the code wrote this round.

## Acceptance criteria

1, 2. Met: `tests/test_manifest_cli.py`, where the test writes the entry the message names and runs the command again, and by hand with a clone and a linked worktree.

## Records

None changed.

## This repository's two rules

- **Bare `pytest`, as CI runs it:** `10448 passed, 199 skipped`, none failed, at `553dc3498`, on Python 3.14, the files split over four `pytest` commands run at the same time. After it only one message and its test changed, and two guides; the eight test files that use them passed on Python 3.12 and 3.14. CI ran the whole suite on what was merged, `4f7aac512`, on Python 3.11 and 3.14: passed (run 50431893447).
- **`documentation-sync`** was run over the whole difference. Its triggers fire for the changelog and the release note, and all are updated.

## Findings

- **Accepted, mended.** With `TCW_PROJECT_<ID>` in force the suggested entry would change nothing; the message names the variable. The second review found the same in the walk of the project graph, mended too.
- **Accepted, mended.** The third review found a case, with two variables set, where the message about the variable was untrue. It now says only what is always true.
- **Filed as TCW-257:** in a linked worktree that reads the main checkout's personal manifest, creating the file the message names hides the other entries. The older messages do the same.
