# Spec — Test the suite the way CI runs it, and notice red CI runs, unpublished tags and a shadowing install

## Capability changes

None. This is about the project's own tests and its release script.

## Problem

Two parts of the request are left; its part 3 was taken out of scope on 2026-09-24.

1. CI runs `pytest`. A local `python -m pytest` also puts the current folder on the import path, so a test module that only imports that way passes locally and fails in CI. `pythonpath = ["."]` in `pyproject.toml` hides the difference today, and no test says that it must stay.
2. Nothing tells the person who cuts or pushes a release that CI is red on `main`, or that an earlier tag never reached PyPI. Both happened for two days in September: v2.0.3 and v2.1.0 were tagged and never published.

## Goals

- A commit that makes the suite importable only with the current folder on the path fails a test, however the suite is started.
- Cutting a release, and checking before a push, say whether CI is red on `main` and which recent tags are not on PyPI.

## Non-goals

- Blocking a release. The check informs the person, as the request says.
- A warning at session start, or a GitHub notification.
- Tests that start an installed `tcw` (part 3).

## Design

**D1. A test that collects the suite as CI does.** `tests/test_suite_collects.py` runs the `pytest` program of the running Python with `--collect-only -q` from the repository's root, with `PYTHONPATH` removed, and expects exit 0. It takes about six seconds. Collecting imports every test module and runs none, so the test does not start itself.

**D2. `python scripts/cut_version.py --check`** prints what it finds and changes nothing:

- the last finished run of `test.yml` on `main`, asked with `gh run list`: a line when it did not succeed, with its address;
- the newest ten version tags that `origin` has and that are not among the releases PyPI lists for the project named in `pyproject.toml`: one line that names them. A tag that is only on this machine was never sent to be published, so it is not named: otherwise the version just cut would always be. A tag made less than an hour ago may still be publishing, and the line says so for such a tag.
- When either cannot be asked (no `gh`, no network), a line says that it was not checked and why. Silence would read as "all is well".

It exits 0 in every case where it could run: it is a notice and not a gate.

**D3. Cutting runs the same check first**, prints the lines, and goes on. The last line of a cut names `--check` as what to run before the push.

**D4. The instructions.** `docs/development/releasing.md` and the Versioning section of `AGENTS.md` say to run `--check` when asked to push a release.

## Abstraction litmus test

Not concerned: no store and no `tcw` operation changes.

## Use cases

None of the setups in `docs/development/use-cases.md` is touched. The script is this repository's own.

## Acceptance criteria

1. With `pythonpath` taken out of `pyproject.toml`, the new test fails; with it, it passes.
2. With a failed last run on `main`, `--check` and a cut print a line with the run's address. With a successful one they print no such line. A run still going is passed over for the last finished one.
3. With a pushed tag that PyPI does not list, `--check` and a cut name it. One less than an hour old is said to be possibly still publishing.
4. Without `gh`, or without a network, each part says that it was not checked; the cut still succeeds.
5. `--check` changes no file, makes no commit and no tag.
6. The tests of the script use no network.

## Risks

- A slow network delays a cut. Each question has a limit of ten seconds.
