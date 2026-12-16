---
verdict: accepted
judges: 1
---

# Review round 1

**Who reviewed.** A separate read-only reviewer agent (the `tcw:reviewer`
agent) that wrote none of the code, given the review stage's instructions to
load itself. It loaded them with the generic `tcw work stage prompt review`,
because the item-specific form needs Jira credentials, which this Windows
machine does not have, and read all 102 lines. The session that dispatched it
wrote this round from its report and ran the suite and `documentation-sync`
itself. Neither wrote the code; both worked on Windows 11.

The change reviewed is `git diff main...HEAD` at `2030954e` (main `b701928d`
merged in), plus `9048b507`, which only rewraps one line of the changelog
entry.

## Acceptance criteria

1. **Met.** `run_settings()` returns `enabledPlugins` and a `sandbox` key
   holding exactly the four settings, and no `permissions` key; `run_one`
   writes it. `test_the_run_settings_turn_the_sandbox_on_and_allow_nothing_by_rule`
   and the extended `test_a_run_records_what_grading_reads_and_hides_personal_config`
   pass, and went red when `failIfUnavailable` was set to false, when a
   `permissions` key was added, and when `run_one` wrote the old settings.
2. **Met.** `command()` always appends `--setting-sources project,local`, in
   every arm. `test_every_command_leaves_out_the_runners_own_settings` passes
   and went red with `user,project,local`.
3. **Met.** `check_isolation` reports a session whose `sandbox_enabled` is
   not `True` (false, null or absent). The 4 × 3 parametrized test passes; all
   12 went red with the check removed, and the 8 null/absent cases with it
   weakened to `is False`.
4. **Met.** A non-empty `additional_directories` is reported; absent counts
   as empty. Both tests pass; removing the check, or reporting only the first
   directory, turned the 4 cases red.
5. **Met.** The existing isolation tests changed only their input
   (`_init` now describes a clean session); their assertions are unchanged
   and pass.
6. **Met.** `python -m evals.run_evals --axis a --dry-run --out <scratch>`
   exited 0, printed the `sandbox:` line, and all 14 command lines carry the
   flag; nothing was seeded or spawned. The dry-run test passes and went red
   when the line or the flag was changed.
7. **Met.** `AGENTS.md` and `CONTRIBUTING.md` ("Measuring the skill layer")
   say Bash runs in the sandbox, the runner's own settings are not loaded,
   and the sandbox needs macOS or Linux with bubblewrap and socat. They do not
   name "Windows outside WSL" literally; the wording covers it.
8. **Not checkable here, and deferred by the user.** The paid verification
   (the sandbox probe and eval case A8) needs Claude Code's sandbox, which
   does not run on Windows. On 2026-12-16 the user decided it is left for a
   session on macOS, before the qa verdict. Why accepting it now is
   acceptable: criteria 1–7 prove the harness asks for the sandbox, refuses
   to count a session without it, and no longer loads the runner's settings;
   what criterion 8 adds is whether real Claude Code honours that. It stays
   open as QA scenarios 2 and 3. Two things only it can show:
   - whether a real `init` event carries `sandbox_enabled` and
     `additional_directories` under those names. If not, every run is listed
     as an isolation problem: safe, but grading would stop until fixed;
   - whether `autoAllowBashIfSandboxed` lifts the refused `python3`,
     compound-command and shell-variable calls.

## Records

`capabilities.yaml` declares no change (`new`, `changed`, `removed` empty),
which is right: nothing under `tcw/` changed and the harness is contributor
tooling. `tcw validate`: `0 errors, 0 warnings, 0 unresolved`.

## Before an accepted verdict

**The suite, as CI runs it.** Bare `pytest` from the worktree root (with
`-n 7` from pytest-xdist added for time, and
`--continue-on-collection-errors`, since two test files do not import on
Windows), at `2030954e`:
`609 failed, 9102 passed, 164 skipped, 84 errors in 584.09s`. The same run
on `main` (`b701928d`), same machine and flags:
`610 failed, 9080 passed, 164 skipped, 84 errors in 529.89s`. Every failing
or erroring test on this branch also fails or errors on `main`; the one
difference is `tests/serve/test_security.py::test_a_write_that_is_not_json_is_refused_and_creates_nothing`,
which failed on `main` and passed here. The suite is not Windows-clean on
`main` (TCW-207): the fixtures write files in the locale's encoding, and some
tests use POSIX-only calls. So the literal rule, a suite with no failure, is
not met on this machine; what is shown is that this change adds no failure.
The author's run on macOS at `e420eec0` was `9946 passed, 118 skipped`
(from the handoff; not repeated here). CI's run on `main` after the merge is
the first Linux run of the merged code.

**`documentation-sync`.** Invoked against `tcw work docs`. Any-Code-Change
fires and is answered by
`docs/changelogs/upcoming/TCW-223-let-eval-runs-run-python-so-implement-cases-can-finish-their-tests.md`
(`## Internal`); Contributor-Workflow-Change fires and is answered by
`CONTRIBUTING.md`. No other entry fires: nothing a TCW user installs or runs
changes, no Markdown file goes anywhere new, and no configuration key
changes. Prettier 3.10.2 `--check` passes on every changed Markdown file.

## Findings

1. Medium, deferred: criterion 8, above.
2. Low, fixed in `9048b507`: prettier had wrapped the inline code span
   `allowUnsandboxedCommands: false` across two lines in the changelog entry.
3. Low: the implement round says prettier realigned the stage table in
   `AGENTS.md`; after merging `main` (which formatted it in TCW-222) the
   branch's diff to `AGENTS.md` is only the new paragraph, so that claim no
   longer shows in the change.
4. Info: the new code is plain Python and the dry run works on Windows; a
   real run on Windows refuses to start, by design (`failIfUnavailable`).
