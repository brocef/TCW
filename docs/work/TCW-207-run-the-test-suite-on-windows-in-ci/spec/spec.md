# Spec — Run the test suite on Windows in CI

## Capability changes

Changed: `tcw.capabilities/cli/migrate-a-tcw-3-x-project-to-tcw-4`, for the one product fault the first run found.

## Problem

CI runs the suite on Linux only (`.github/workflows/test.yml`, `runs-on: ubuntu-latest`). TCW has users on Windows (GitHub issue #89). TCW-231 made the suite pass there on 2026-12-17, by hand. On 2026-12-22 a run at `338fc8a7e` on a Windows 11 computer gave 27 failures, 11,216 passes and 405 skips. All 27 come from tests written in the five days between, which nobody ran there. That is what the missing job costs.

The 27 have these causes:

1. **A test compares a path as Windows writes it, with `\`, with text that TCW writes with `/`** (or gives `migrate` such a path and expects `/`): `tests/migrate/test_migrate_family_lookup.py` (14), `tests/test_manifest_cousins.py` (6), `tests/test_broken_neighbour.py` (1).
2. **A home folder of nobody.** On Windows, `~no-such-user/x` becomes a folder beside the person's own, so it never fails to expand: `test_migrate_family_lookup.py` (3).
3. **A test writes a file with `write_text`**, which ends lines the Windows way, and compares bytes with `\n`: `tests/test_tree_move.py` (1), `tests/test_rewrite.py` (1).
4. **A test makes a folder read-only to stop a write**, which Windows does not do: `tests/test_cli_contract.py` (1).

Six of the first group also show a fault in TCW. A 3.x project's configuration written on Windows may give a related project's folder as `..\..\far\n`. `tcw migrate` copies that text into `.tcw/tcw-manifest.yaml`, which the project shares. On macOS and Linux a `\` is part of a name, so everyone there gets a manifest that places the project nowhere.

## Goals

- Every CI run, and so every release, runs the whole suite on Windows.
- The suite passes there.
- `tcw migrate` on Windows writes the shared manifest's folders with `/`.

## Non-goals

- Several Python versions on Windows. One shows what the system changes. A run on 3.14 by hand is part of this item's qa, because Windows path rules changed in 3.13.
- The web app's own tests on Windows.
- Paths in `.tcw/tcw-manifest.local.yaml`, which belongs to one computer.
- Other values that a 3.x configuration holds with `\`, which migrate keeps as written.

## Design

**D1. The job.** The `pytest` job's matrix gains `windows-latest` with Python 3.11, the oldest version TCW supports, and 3.14, the newest, and runs `scripts/run_tests.py` as the others do. The release workflow calls this file, so a Windows failure stops a release. (3.14 was added at implement: from 3.13, Python on Windows no longer calls `/x` an absolute path, and one version did not show it.)

**D2. A time limit.** Each job ends after 60 minutes, so that a test that hangs on Windows does not hold a release for GitHub's six hours. If the Windows job regularly takes more than about 20 minutes, it is split in two; the first runs decide. (They took 17 and 23 minutes, so it is split: `run_tests.py --share 1/2` and `2/2`.)

**D3. Line ends.** `.gitattributes` says that text files are checked out with `\n` on every system. Git for Windows, on GitHub's machines and by default on a person's, otherwise writes `\r\n`, and tests compare bytes. The rule serves contributors as well as CI. No tracked file has `\r\n`, so none changes.

**D4. The tests.** Causes 1 and 3: each test states what it means, `/` in TCW's own text, and writes its files with `\n`. Cause 2: skipped on Windows, with the reason. Cause 4: skipped on Windows, with the reason; `test_every_stop_of_a_rename_is_finished_by_running_again` in `tests/work/test_move.py` checks the same stop there.

**D5. `tcw migrate`.** A folder written into the shared manifest has `/` between its parts when migrate runs on Windows. Elsewhere it is kept as written, since a `\` can be part of a name there.

## Abstraction litmus test

No new operation.

## Use cases

- **S-12** (operating system): the case itself. Its list of known gaps loses the line that says CI does not run on Windows.
- **S-9** (upgrades) and **UC-4** (several repositories): D5. The project is migrated by one person on Windows, and used by others elsewhere.

The checklist: D5 changes what one command writes in the active project, and no format.

## Acceptance criteria

1. A CI run has a job for Windows. It runs as many tests as the Linux jobs, and it passes.
2. The suite passes on the Windows 11 computer, on Python 3.12 and on 3.14.
3. With a parent given as `..\..\far\n` in a 3.x configuration, `tcw migrate` on Windows writes `../../far/n`. The text is kept as it is on macOS and Linux.
4. `git ls-files --eol` shows no file whose content would change by D3.
5. `CONTRIBUTING.md` and S-12 say that CI runs the suite on Windows.

## Risks

- A test that fails now and then on Windows would hold up releases. `CONTRIBUTING.md` names one that did, and TCW-241 corrected it. A job can be run again by itself.
- GitHub's Windows machines have fewer processors than the computer used so far, so the job is the slowest one.
