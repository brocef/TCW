# Implement round 1 — Run the test suite on Windows in CI

## What was done

On the branch `auto/fixes`, together with the other items of the run.

- The workflow runs the suite on Windows with Python 3.11 and 3.14, in two halves each, and every job ends after 60 minutes.
- `scripts/run_tests.py --share K/N` runs one of N equal shares. A test holds that every file is in exactly one, and another that the workflow names every share.
- `tcw migrate` on Windows writes `/` in the shared manifest, and refuses a store path such as `/x` with B6 on every Python version.
- The 27 tests that failed on Windows are corrected, each for its reason, and two more that only GitHub's machine failed.
- `.gitattributes` gives text files the same line ends on every system.

## Test result

`python scripts/run_tests.py` on the final commit d06118638, on macOS with Python 3.14.6: 11590 passed, 201 skipped, none failed. Before the change to `tcw migrate`, its tests failed on Windows with the `\` still there. The results on Windows and in CI are in the review round.

## What the plan or the spec got wrong

The plan had one Windows job, on 3.11. The Windows computer's run on 3.14 showed that Python itself changed in 3.13, so both ends are run. The first runs took 17 and 23 minutes, so each is split, as the spec allowed. GitHub's machine has an older setuptools, which cannot build a wheel alone; the test extras now ask for 70.1.

After the review and the merge, one Windows job on `main` failed (run 51094833251), and showed two more faults, both corrected:

- `scripts/run_tests.py` stopped with an error of its own when a failure's output held a character that the console cannot show, so the log did not name the test. It prints such a character escaped now, and a test holds that.
- The failing test is, from the evidence left in the log, `test_a_hanging_cli_is_abandoned_silently` in `tests/test_check_versions.py`. The Windows computer worked that out from the position in the runner's error; it did not see the test fail by itself in four runs. The test allows 5 seconds for something that takes up to 4.5 on Windows. It allows 15 there now, and so does the test beside it. On macOS and Linux nothing changes.

## Records

`cli/migrate-a-tcw-3-x-project-to-tcw-4`.

## Rejections answered

None.

## Autonomous decisions

- Moved out of request on Brian's choice of 2026-12-22 for this run, "CI plus small fixes".
- Run Windows on each push to `main`? Both advisors (Codex, and a Plan subagent; both read-only) agreed with the leaning: yes. The repository is public, so the runs are free.
- Adding the second Windows version was decided without them, from the failure it would have shown.
