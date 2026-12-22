---
verdict: accepted
judges: 1
---

# Review round 1 — A branch for one run of tcw project provision

**Who reviewed.** Independent read-only agents, which wrote none of the code. The first reviewed the six items of the branch together, their combined difference included; three more reviewed this item alone. The session that wrote the code checked each finding, corrected the code and wrote this round. Codex gave no answer: its usage limit was reached.

## Acceptance criteria

1 to 11. Met: `tests/test_provision_branch.py`.

## Records

Each record that `capabilities.yaml` names is changed with the code, and says what the code does.

## This repository's two rules

- **The suite, as CI runs it**, on the final commit 42aba73d1. macOS, Python 3.12: 11703 passed, 201 skipped, none failed. A Windows 11 computer, on c6fe33af8, which lacks only the last review's two corrections: the four test files on provisioning pass on Python 3.12.16 and 3.14.10, and eight clones made by hand in PowerShell are clean, with either setting for line endings. CI run 51131568507 passed: Linux on 3.11, 3.12 and 3.14, `11689 passed, 215 skipped` each; Windows on 3.11 and 3.14, `5872 passed, 196 skipped` and `5618 passed, 218 skipped` for the two halves of each; and the web app.
- **`documentation-sync`** was run over the whole difference. Each entry whose trigger fires is written.

## Findings

Four reviews, the first three of which rejected the work. All findings were accepted and corrected, but for those named last.

1. The question to the repository obeyed the active repository's own settings, which could ask the wrong one or send it a token; a traceback when git cannot read the active repository; five small ones.
2. The question, now asked from an empty folder, missed the user's settings for a folder, and an address without `.git`; a tag of the branch's name gave a false refusal; three small ones.
3. A remote named in the user's settings for every repository hid the branch; a manifest's branch that is gone stopped the run; prompts were on during the switch; files of the branch not used were written first; three small ones.
4. Accepted. Two small ones, corrected with a test each: a git template that names another remote, and submodule settings.

Left as they are: the message for a repository with no commits is git's own; a user's setting that maps pull requests to branches is obeyed; and the clone has a local branch for the default branch too.
