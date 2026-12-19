# Spec — Run the test suite in minutes

## Capability changes

None. This is for contributors.

## Problem

Bare `pytest` runs the files one after another: 26 minutes when the request was written, with 4,471 tests. There are 11,395 now. CI took about 22 minutes a leg on 2026-12-19. A run that long is put off or forgotten.

## Evidence

- The suite, split by file over seven processes, passed on Python 3.12 and 3.14 in every one of this week's runs, two such runs at a time, in 4 to 6 minutes. So no test file disturbs another. The request's worry, tests that change the working directory and the environment, concerns tests in one process.
- Windows contributors already use `pytest-xdist`, a plugin that splits a run (`CONTRIBUTING.md`). The dev extras leave it out.

## Goals

One command that runs the whole suite in a few minutes, and CI uses the same one.

## Non-goals

- Making single tests faster.
- Another test framework. Every test is run by `pytest`, as before.
- Windows in CI (TCW-90).

## Design

1. `scripts/run_tests.py` starts the `pytest` command on groups of test files, at most eight at a time, the largest files first. A file is never split.
2. Each process has a temporary folder of its own.
3. One more process only collects the tests. The run fails unless as many tests report a result as were collected, so the split cannot lose a file.
4. The output of a failing process is printed whole, and its temporary folder is kept.
5. CI runs the script instead of `pytest`. The review stage's instructions say the same.

## Decisions

- **A script, not `pytest-xdist`.** The plugin would be one line in CI and splits single files too. It is one more package for every contributor and for CI, and adding one is Brian's decision. If he prefers it, the script can go.
- **Eight at a time at most.** More gains little, since the longest file alone takes over a minute, and it takes the machine away from everything else.

## Abstraction litmus test

No operation of TCW is touched.

## Use cases

None of `docs/development/use-cases.md`: this concerns work on this repository only.

## Acceptance criteria

1. The script runs every test of the suite and reports the same counts as bare `pytest`.
2. It takes a few minutes on a developer machine.
3. A failing test, a file that cannot be imported, and a test that reports no result each make it exit with 1 and say why.
4. CI runs it on both Pythons and passes, in clearly less time than before.
5. Bare `pytest` still works.

## Risks

- A test that depends on one in another file would now fail, or pass, by chance. None was found in the split runs.
- The last line of pytest's output is read for the counts. Another wording in a later version would make the run fail, not pass.
