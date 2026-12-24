---
verdict: accepted
judges: 2
---

# Review round 2

A second reviewer, who did not write the code or the first review and changed nothing, checked implement round 2 at
`b81dc6950`, and read `0475edd26`, which changes documents only. They ran sessions of their own in simulated terminals with a
stand-in for the model, and ended with DONE. The lead session read the difference of the fixes.

## The points of round 1

All five are done, and so is one that came later: the text put in the prompt ends with a line break, so that a 1 pressed twice
does not change the last answer. The reviewer tried the new key of a cut field with `/reload-plugins`, `/clear`, `back` and
fast typing in 24 sessions, and no letter or kept text was lost. They broke 12 rules on purpose, and tests noticed 11.
No test notices two rules: that a cut field is not renewed when the keyboard has come back meanwhile, and that the button at the
top also stands there while no question is chosen. The code is right in both.

## Checks

- `python scripts/run_tests.py -j 4`: 11919 passed, 201 skipped, exit code 0. `python scripts/test_mod.py`: 1190 passed, exit
  code 0. `tcw validate`: 0 errors, 0 warnings. By the implementer on `0475edd26`.
- After that, small corrections: two sentences for users, one in the README, and a wider pattern in `tests/test_test_mod.py`. The three
  test files that they concern pass: 109 tests. On the merged code, both
  runs above passed again with the same numbers.
- `documentation-sync` was run. Public-API (README, release notes), Guide-Topic-Change and Any-Code-Change (changelog) fire, and all are answered. No
  other entry fires.

## Criteria

| Criterion      | Result | Evidence                                                                                                                   |
| -------------- | ------ | -------------------------------------------------------------------------------------------------------------------------- |
| 1 to 4, 6 to 9 | met    | The reviewer's sessions; the set-ups they left out are in implement round 1. "The only one left" in 7 by a test            |
| 5              | met    | Implement round 1 only                                                                                                     |
| 10             | partly | Met once a letter was typed in 2.1.358. Otherwise a permission question takes the keyboard: see below                     |
| 11 to 19       | met    | The reviewer's sessions; parts of 14 and 19 by tests; 16 by `claude plugin validate` and the difference                    |
| 20             | met    | Tests only                                                                                                                 |
| 21             | met    | Read, and a test                                                                                                           |

**Criterion 10 is accepted as it is.** While Claude works, a permission question can take the keyboard, and Enter or 1 then
answers it with "Yes". `/tcw-browse` and `/tcw-work-item` have the same fault. TCW-282 mends it for all views as its first
step, before the epic is offered for a test. Until then the guide warns of it.

The records in `capabilities.yaml` are there and say what the code does.

## Not tried

A real model, the desktop app, VS Code, Windows and Linux.
