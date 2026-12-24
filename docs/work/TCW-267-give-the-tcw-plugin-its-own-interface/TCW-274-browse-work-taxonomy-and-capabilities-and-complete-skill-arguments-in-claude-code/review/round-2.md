---
verdict: accepted
judges: 3
---

# Review round 2

A second separate reviewer checked implement round 2, at `cc943db44`, and only what changed since the rejection. All six points
of review round 1 are settled, and nothing had to change before the merge. The lead session agrees. It then corrected two of
the reviewer's smaller points itself, in implement round 3. Those two corrections have tests, and were not reviewed by anyone
else.

## Checks

- On `3eccb5e1e`, with the feature branch merged in: `python scripts/run_tests.py -j 4` 11905 passed, 201 skipped, exit code 0;
  `python scripts/test_mod.py` 1015 passed, exit code 0; `tcw validate` 0 errors, 0 warnings.
- The reviewer broke the answers to points 1, 2, 3 and 5 on purpose in a copy, and tests failed each time. Their sessions in
  simulated terminals were in 2.1.357 and 2.1.299, at 160x50 and 80x24, with a stand-in for the model.
- Typing in the field or in the prompt while a list changes: the letters stay where they are typed.
- Documentation entries: Guide-Topic-Change, Public-API and Any-Code-Change apply. The guide, the README, the release notes
  and the changelog say what the code does. No other entry applies to rounds 2 and 3.

## Criteria

All 16 are met. The evidence for each is in review round 1. Finding 1 there, on criterion 2, is corrected and was seen in
sessions in both versions.

`plugin/turn-the-interface-off` is declared as changed, and TCW could not compare it. The reviewer read it: it names the
suggestions now.

## Not tried

VS Code, the desktop app, Windows and a real model.
