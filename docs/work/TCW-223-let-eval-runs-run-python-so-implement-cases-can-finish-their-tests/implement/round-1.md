# Implement round 1

This item changes TCW's own code, so it was worked by hand in a git worktree
on branch `fix/TCW-223`, and the lifecycle was not driven through the `tcw`
CLI built from it. The code was written by a session on macOS, which paused at
the user's request before writing this round
(`implement/handoff-20261216T134344Z.md`). At the user's request a session on
Windows took the item over and wrote this round from that handoff, after
re-running the tests named below. That session wrote none of the code.

## What was done, step by step

Commits on `fix/TCW-223`, after `885a1322`:

1. `b3a7c816`: spec, and `capabilities.yaml` (empty lists: no product change).
2. `ca9c8903`: plan.
3. `8b5b1e44` (plan step 1): the per-run `settings.json` turns on Claude
   Code's Bash sandbox (`enabled`, `autoAllowBashIfSandboxed`,
   `allowUnsandboxedCommands: false`, `failIfUnavailable: true`) and adds no
   allow rules.
4. `f12b9681` (step 2): every `claude` command passes
   `--setting-sources project,local`, so the runner's own
   `~/.claude/settings.json` no longer loads.
5. `93e04179` (step 3): `check_isolation` reports a session whose `init`
   event shows the sandbox off (false, null or absent) or reports extra
   directories.
6. `56fb07ab` (step 4): the dry run prints a `sandbox:` line.
7. `9b9c6bdf` (step 5): the module docstring.
8. `e420eec0` (step 6): `AGENTS.md`, `CONTRIBUTING.md`, the changelog entry.
9. `71d0af0c`: the plan's "Where implement found this plan wrong"; the spec's
   quoted messages brought in line with the code.

Each acceptance criterion and the test that proves it, each seen red first
for the reason named:

1. `test_the_run_settings_turn_the_sandbox_on_and_allow_nothing_by_rule`, and
   the settings-file assertion added to
   `test_a_run_records_what_grading_reads_and_hides_personal_config`. Red on
   the missing `sandbox` key. Mutation-checked: `failIfUnavailable` set to
   false, and an added `permissions` key, each turn it red.
2. `test_every_command_leaves_out_the_runners_own_settings`. Red on the
   missing flag; mutation-checked with `user,project,local`.
3. `test_a_session_without_the_sandbox_is_an_isolation_problem`, 4 arms × 3
   values (`false`, `null`, absent). Red with an empty problem list.
   Mutation-checked by removing the check (12 red) and by weakening it to
   `is False` (the 8 `null` and absent cases red).
4. `test_extra_directories_are_an_isolation_problem` (4 arms) and
   `test_no_extra_directories_reported_absent_is_clean`. Mutation-checked by
   removing the check (4 red).
5. Every existing isolation test passes unchanged in what it asserts; `_init`
   now builds a clean session.
6. `test_the_dry_run_shows_the_sandbox_and_the_setting_sources`. Red on the
   missing `sandbox:` line.
7. Documentation, checked by reading: `AGENTS.md` and `CONTRIBUTING.md`,
   "Measuring the skill layer".
8. Paid verification: **not run.** The user decided on 2026-12-16 that it is
   left for a session on macOS, since Claude Code's sandbox does not run on
   Windows. The commands are in the plan's Verification section.

## Test results

- On macOS, whole suite as CI runs it, at `e420eec0`:
  `9946 passed, 118 skipped in 1150.77s`, exit 0 (from the handoff; not
  re-run by this session).
- On Windows, just now, at `9a5621b3`:
  `pytest -q -p no:cacheprovider tests/test_eval_runner.py tests/test_documentation_layout.py tests/test_eval_grading.py`
  gives `2 failed, 117 passed, 54 errors`. The same command on `main`
  (`b701928d`) gives `2 failed, 97 passed, 54 errors`, with the same two
  failures (`test_the_spawned_tcw_is_traced_to_its_source_tree`,
  `test_a_tcw_from_elsewhere_is_an_isolation_problem`) and the same 54 fixture
  errors (`tcw work advance ... exited 3`). They are Windows-only failures
  that exist on `main` (TCW-207), not caused by this change; every test this
  item added passes on Windows.
- `tcw validate`, just now: `0 errors, 0 warnings, 0 unresolved`.

## What the plan or spec got wrong

- The new checks went after the plugin checks in `check_isolation`, not
  before them as the plan said.
- The docstring bullet needed a paragraph of its own; the plan said a probe
  would settle it, and none did.
- The plan said to run `pnpm prettify`; it could not run in the worktree (no
  `node_modules`), so the main checkout's `prettier` was run on the touched
  files. It also realigned the stage table in `AGENTS.md`, which was already
  out of format on `main`.
- The spec's quoted problem messages were reworded to match the code
  (`71d0af0c`).
- The brief said four calls were refused in the A8 run; the stream holds six:
  three plain `python3` calls, one compound command, and two that used a
  shell variable. Whether the sandbox's auto-approval also lifts the
  shell-variable refusals is unknown until the paid run.

## Consequence the user decided on

Eval sessions no longer get the runner's effort level, environment variables,
hooks or model preferences, so eval numbers from before and after this change
are not strictly comparable. The user accepted this design on 2026-12-16.

## Records changed

None: `capabilities.yaml` declares no capability or taxonomy change (the eval
harness is contributor tooling).

## Rejections answered

None; this is the first round.
