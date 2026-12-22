---
verdict: accepted
judges: 1
---

# Review round 1 — Warn about an unknown configuration key

**Who reviewed.** Independent read-only agents, which wrote none of the code. The first reviewed the six items of the branch together, their combined difference included; a second reviewed the corrections. The session that wrote the code checked each finding, corrected the code and wrote this round. Codex gave no answer: its usage limit was reached.

## Acceptance criteria

1 to 6. Met: `tests/test_unknown_config_keys.py`.

## Records

Each record that `capabilities.yaml` names is changed with the code, and says what the code does.

## This repository's two rules

- **The suite, as CI runs it**, on the final commit 42aba73d1. macOS, Python 3.12: 11703 passed, 201 skipped, none failed. A Windows 11 computer, Python 3.12.16 and 3.14.10: this item's test files pass. CI run 51131568507 passed: Linux on 3.11, 3.12 and 3.14, `11689 passed, 215 skipped` each; Windows on 3.11 and 3.14, `5872 passed, 196 skipped` and `5618 passed, 218 skipped` for the two halves of each; and the web app.
- **`documentation-sync`** was run over the whole difference. Each entry whose trigger fires is written.

## Findings

One important, accepted and corrected: `extends`, a key TCW removed, got its error and a false warning. The corrected code was accepted.
