---
verdict: accepted
judges: 1
---

# Review round 1

**Who reviewed.** A separate read-only reviewer agent (the `tcw:reviewer`
agent) that wrote none of the code, given the review stage's instructions to
load itself. It used the generic `tcw work stage prompt review`, because the
item-specific form needs Jira credentials, which this Windows machine does
not have, and read all 102 lines. The session that dispatched it, which also
wrote none of the code, wrote this round from its report and ran the suite,
the live Windows checks and `documentation-sync` itself. Both worked on
Windows 11, at `e7cc26c8` (`main` `b701928d` merged in).

**How the criteria were checked without a Mac.** The new tests build a PATH
of symlinks and skip on Windows (10 skipped). The reviewer rebuilt each
setup the spec names with `#!/bin/sh` stubs in place of links (an
`xcode-select` that leaves a marker, a stand-in `python3` that leaves a
`dialog` marker, a real Python), ran the branch's
`scripts/stage_prompt_guard.sh` against each, under both `sh` and `dash`, and
got the same result from both.

## Acceptance criteria

1. **Met.** No developer directory: refused, no `dialog` marker
   (`stage_prompt_guard.sh`: a failing `xcode-select -p` skips the
   candidate). Test: `test_the_mac_stand_in_is_not_run_without_developer_tools`.
2. **Met.** A developer folder with no Python, and also one that does not
   exist: refused, no dialog. Test:
   `..._when_the_developer_folder_has_no_python` (an existing empty folder;
   the missing folder takes the same `[ -x ]` test, which the stub run
   confirmed).
3. **Met.** `tcw`'s own first-line Python is the stand-in: refused, no
   dialog; that path goes through the same folder check. Test:
   `test_tcws_own_python_is_not_run_when_it_is_the_mac_stand_in`.
4. **Met.** Developer tools present, in both folder shapes (Command Line
   Tools and the Xcode app): the stand-in is used and the call refused.
5. **Met.** A Python elsewhere on PATH first: used, and `xcode-select` is
   never run (the folder comparison returns first).
6. **Met.** An unrelated input exits at the unchanged `case` match before
   anything new runs. On Windows, 50 unrelated calls took 2.39 s real, the
   same as on `main` (2.37 s, measured during TCW-209).
7. **Met.** No developer tools and no other Python: allowed, empty output,
   no dialog. Test: `test_the_call_is_allowed_when_only_the_mac_stand_in_is_there`.
8. **Met.** The existing tests are unchanged and pass; with no
   `xcode-select` on PATH the new function returns at once. Live Claude Code
   2.1.348 sessions on Windows with the plugin loaded from this branch:
   - pyenv's `python3`: `echo hello` ran with no hook error;
     `tcw work stage prompt inbox | head -5` was refused with the guard's
     reason;
   - `python3` the Microsoft Store stand-in, `python` a real CPython 3.12:
     the same, refused;
   - no working Python at all: `echo hello` ran with no visible error, and
     the guard did nothing (fails open).

   Linux is checked by CI, where the symlink tests run.

`tests/test_stage_prompt_guard.py tests/test_plugin_manifests.py` on
Windows: `77 passed, 10 skipped`.

## Records

`capabilities.yaml` changes `tcw.capabilities/plugin/refuse-a-shortened-stage-prompt`;
its new sentence (the stand-in beside `xcode-select` is run only when the
active developer tools hold a Python, otherwise the next candidate is tried)
says what the code does. `tcw validate`: `0 errors, 0 warnings, 0 unresolved`.

## Before an accepted verdict

**The suite, as CI runs it.** Bare `pytest` from the worktree root (with
`-n 7` from pytest-xdist for time, and `--continue-on-collection-errors`,
since two test files do not import on Windows), at `e7cc26c8`:
`609 failed, 9083 passed, 172 skipped, 84 errors in 441.09s`. On `main`
(`b701928d`), same machine and flags:
`610 failed, 9080 passed, 164 skipped, 84 errors in 529.89s`. Every failing
or erroring test here also fails or errors on `main`; the one difference is
`tests/serve/test_security.py::test_a_write_that_is_not_json_is_refused_and_creates_nothing`,
which failed on `main` and passed here. The suite is not Windows-clean on
`main` (TCW-207), so the literal rule, no failure, is not met on this
machine; what is shown is that this change adds none. The author's macOS run
was `9935 passed, 118 skipped` (from the implement round; not repeated
here).

**`documentation-sync`.** Evaluated against `tcw work docs`. Fired and
answered: Any-Code-Change (the changelog entry, `## Fixed`); Public-API, for
the release note (plain language, `## Fixes`), since plugin users see the
change; Project-Setup-Change (`docs/development/use-cases.md`, an S-12 line).
Not fired: README, CONTRIBUTING, the guides, the Jira guide, skills,
configuration references, examples and the documentation layout; none
mentions the hook (`git grep` for its names found nothing). Prettier 3.10.2
`--check` passes on the changed Markdown files.

## Findings

1. Low: "costs one shell built-in" (the script's header comment, the spec,
   the changelog and the capability text) understates it. Each candidate
   now runs two command substitutions (`command -v "$cand"` and
   `command -v xcode-select`), each a forked subshell, which is slow under
   Git Bash. It happens only after the `stage prompt` match, so criterion 6
   holds; 10 matching calls took 15.2 s against `main`'s 14.4 s, within the
   noise of starting Python. A possible follow-up: look `xcode-select` up
   once before the loop and reword the claim.
2. Info: the spec's known gap stands as written: a link elsewhere on PATH to
   `/usr/bin/python3` is not recognised, because folders are compared, not
   link targets.
3. Info: the new function is POSIX (no `local`, no `[[ ]]`); `sh -n` passes
   and `dash` runs it the same.
4. Not confirmed here: the implement round's mutation table and its real-Mac
   timing, which need macOS or Linux.
