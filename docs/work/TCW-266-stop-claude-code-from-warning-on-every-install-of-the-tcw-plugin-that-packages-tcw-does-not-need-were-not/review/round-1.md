---
verdict: accepted
judges: 1
---

# Review round 1 — No warning about packages TCW does not need

**Who reviewed.** Independent read-only agents, which wrote none of the change. The session that wrote it checked each finding, made the corrections and wrote this round.

## Acceptance criteria

1. Met: `test_no_package_is_needed_to_run_tcw`.

2. Met: the two lockfiles differ in the one line that names the list.

3. Met: after a clean install, `check:build`, `prettify:check`, `lint` and 415 web tests pass, and the built app is unchanged.

4. Met, by hand: the message is there before the change and gone after it.

## Records

None is declared, which is right: installing works as before.

## This repository's two rules

- **The suite, as CI runs it**, on 6f36a3493; the one commit after it changes two sentences of the guide and one of the capability record. macOS, Python 3.14: `11585 passed, 201 skipped`, none failed. CI run 51152086197 passed: Linux on 3.11, 3.12 and 3.14, `11571 passed, 215 skipped` each; Windows on 3.11 and 3.14, `5763 passed, 280 skipped` and `5609 passed, 134 skipped` for the two halves of each; and the web app. A Windows 11 computer, on 501f2a26b, before the corrections: the four test files concerned pass on Python 3.12.16 and 3.14.10, and a cut made by hand in PowerShell makes both tags.
- **`documentation-sync`** was run over the whole difference. Each entry whose trigger fires is written.

## Findings

None.
