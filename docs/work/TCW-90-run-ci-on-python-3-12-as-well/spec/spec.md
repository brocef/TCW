# Spec — Run CI on Python 3.12 as well

## Capability changes

None. Nothing a user of TCW does changes.

## Problem

`requires-python` is `>=3.11`, and CI ran 3.11 and 3.14 only (`.github/workflows/test.yml`, the `matrix`). Python's argument parser words one message differently on 3.12 and 3.13 than on either of those: it leaves the choices of an "invalid choice" error without quotes. `tests/test_command_suggestions.py:139` records this. A change that rebuilt that message passed CI while it changed the text on the two versions in between.

## Goals

- Every CI run covers Python 3.12, as the maintainer decided at triage.

## Non-goals

- Python 3.13. The maintainer chose 3.12 alone.
- Windows, which is TCW-207. The two change the same few lines and are made in one branch.

## Design

The `ubuntu-latest` jobs of `test.yml` run 3.11, 3.12 and 3.14. The comment that says why 3.12 is left out is replaced by why it is there. The release workflow calls `test.yml`, so a release is held to it too.

## Abstraction litmus test

No new operation.

## Use cases

None: no setup in which TCW is used is touched. The change is to how this repository checks itself.

## Acceptance criteria

1. A CI run on the branch has a job for Python 3.12 on Linux, it runs the same number of tests as the 3.11 and 3.14 jobs, and it passes.
2. The workflow no longer says that 3.12 is omitted.

## Risks

- One more job for each run. The jobs run at the same time, and this repository is public, for which GitHub's standard machines are free, so a run takes no longer.
