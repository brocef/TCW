---
verdict: accepted
judges: 1
---

# Review round 1 — A stray broken file no longer stops the checks

**Who reviewed.** An independent read-only agent, which wrote none of the code, reviewed the eight items of the branch together, their combined difference included. The session that wrote the code checked each finding, corrected the code and wrote this round. Codex, in a read-only sandbox, then reviewed the corrections.

## Acceptance criteria

1 to 7. Met: `tests/test_validate_stray_yaml.py`, in both record layouts.

## Records

Each record that `capabilities.yaml` names is changed with the code, and says what the code does.

## This repository's two rules

- **The suite, as CI runs it**, on the final commit d06118638. macOS, Python 3.14.6: `11590 passed, 201 skipped`, none failed. A Windows 11 computer, Python 3.12.16: `11381 passed, 410 skipped`; and Python 3.14.10 on 4b2c801aa, which lacks only the second review's corrections: `11368 passed, 410 skipped`. CI run 51091033971 passed: Linux on 3.11, 3.12 and 3.14, `11576 passed, 215 skipped` each; Windows on 3.11 and 3.14, `5921 passed, 225 skipped` and `5456 passed, 189 skipped` for the two halves of each.
- **`documentation-sync`** was run over the whole difference. Each entry whose trigger fires is written.

## Findings

Three, all accepted and corrected: a record with a forbidden character was reported twice, once at the wrong file; a description that is not UTF-8 likewise (it was so before this change, and took one line); and the guide did not say that an inherited record stops the checks. Codex found no defect in the corrections.
