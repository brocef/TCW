# Implement round 4

This round answers `review/round-3.md`, which rejected round 3 for one fault. The lead session made the change, on branch `tcw-282-choices`, commit `994a862ab`. Nothing is merged or pushed yet.

## The point of the review

**A question that another program shows was not held: mended.** Where the mode is known, `holdQuestions` in `hooks/mod/holding.ts` holds a call that has an `approver`, "person" or "host", where it had held only "person". Auto mode still needs `isForPerson` too, and where the mode is not known nothing changed. The spec (rule 5 and a dated note), the plan, the changelog and the comment in the code name "host" now. The guide needed no change.

## Test results

On `994a862ab`; the later commits add only rounds:

- `python scripts/test_mod.py`: validation passed, 1429 tests passed, exit code 0. Six tests are new. Five of them, "host" in four known modes and in auto mode with a rule, failed before the change. The sixth, "host" in auto mode when nothing has asked about the call, holds what was right already.
- `python scripts/run_tests.py -j 10`: 11927 passed, 201 skipped in 242 s, in 94 parts, 10 at a time, exit code 0.
- `tcw validate`: 0 errors, 0 warnings, exit code 0.
- Prettier on the changed files: no difference.

## Sessions

With a stand-in for the program that shows the question, one for the model, `/tcw-browse` with the keyboard, and scrolling every 0.3 seconds:

| Version | Mode      | What was seen                                  |
| ------- | --------- | ---------------------------------------------- |
| 2.1.358 | "default" | The question came 8.0 seconds after it was due |
| 2.1.333 | "default" | The same                                       |
| 2.1.358 | "dontAsk" | No question came                               |

## Not tried

The real VS Code and the desktop app, and whether their question takes the keyboard from the pane. For the rest, what round 3 lists.
