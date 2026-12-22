---
verdict: accepted
judges: 1
---

# Review round 1 — Release tags other plugins can use, and a guide for their authors

**Who reviewed.** Independent read-only agents, which wrote none of the change. The session that wrote it checked each finding, made the corrections and wrote this round.

## Acceptance criteria

1 to 5. Met: `tests/test_cut_version.py`. Each of these tests was seen to fail with its part broken.

6. Met, by hand: with 4.6.0 newest, a plugin asking for `~4.5.0` got 4.5.0, and both loaded. The reviewer repeated it.

7. Met, by reading.

## Records

The new record says what the change does.

## This repository's two rules

- **The suite, as CI runs it**, on 6f36a3493; the one commit after it changes two sentences of the guide and one of the capability record. macOS, Python 3.14: `11585 passed, 201 skipped`, none failed. CI run 51152086197 passed: Linux on 3.11, 3.12 and 3.14, `11571 passed, 215 skipped` each; Windows on 3.11 and 3.14, `5763 passed, 280 skipped` and `5609 passed, 134 skipped` for the two halves of each; and the web app. A Windows 11 computer, on 501f2a26b, before the corrections: the four test files concerned pass on Python 3.12.16 and 3.14.10, and a cut made by hand in PowerShell makes both tags.
- **`documentation-sync`** was run over the whole difference. Each entry whose trigger fires is written.

## Findings

1. Rejected. The guide did not say that the command needs `pipx`, whose absence nothing reports; and the test of the pushed tags could not fail for the new tag. Four smaller ones: advice to push with `--tags`, how to check the second tag before folding, two Claude Code version limits, and leading zeros. All accepted and corrected.
2. Rejected. A sentence of the correction was false: the plugin does replace a `tcw` the user installed with `pipx`. Corrected in the guide and the record.
3. Accepted, no findings.
