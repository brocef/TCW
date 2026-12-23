---
verdict: accepted
judges: 2
---

# Review round 2

Reviewed at `97c392c98` by a second separate, read-only agent that wrote none of the change and had not made the
first review. It found that the five points of round 1 are answered, and that nothing must change.

## Checks

- `python scripts/run_tests.py -j 8` at `97c392c98`: 11846 passed, 201 skipped in 287 s.
- `tcw validate`: 0 errors, 0 warnings, 0 unresolved.
- Documentation entries: every one that `tcw work docs` prints was judged against the whole change, by the rules of the
  `documentation-sync` skill. The guides, the configuration reference, the skills, the use cases, the release note and
  the changelog have what they need. `README.md`, `CONTRIBUTING.md`, `docs/guide/jira.md` and the examples need
  nothing.
- Not run: Windows, PowerShell, a real model.

## Findings

The reviewer broke 15 texts, and 6 went unnoticed. The texts are right, so this was not a reason to reject. The lead
session added tests for all of them in `tests/test_choice_wording.py` with this round, tried the breaks again, and each made
a test fail. That one test file is the only code changed after the whole suite ran. Its 23 tests pass.

`tcw work choice` prints control characters in a note as they are, as `tcw work show` already does for a title. That is
older than this change, and is left alone.

## Criteria

| #   | Result | Evidence                                                                                        |
| --- | ------ | ----------------------------------------------------------------------------------------------- |
| 1   | met    | all three choices run as text and as JSON, in both reviews                                      |
| 2   | met    | run with `inherit: true` first, last and absent, in both reviews                                |
| 3   | met    | 44 odd values, first review                                                                     |
| 4   | met    | the variable run by hand; the personal files and the parent by the author's tests, first review |
| 5   | met    | 34 names, a second repository, and Jira unreachable, first review                               |
| 6   | met    | run in both reviews                                                                             |
| 7   | met    | the texts read in both reviews, and the tests that hold them                                    |

Whether an agent follows the wording cannot be shown by a test. The QA plan has a person try it.

The records in `capabilities.yaml` exist and say what the code does.
