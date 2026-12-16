# Implement round 1

Done on branch `fix/TCW-215` in the worktree `TCW-wt-tests`, with TCW-214 and
TCW-96, in commit `31e56c93c`. The lifecycle was driven with the worktree's
own `tcw` (its virtual environment), which includes this change.

## What was done

1. **Plan step 1.** `tests/migrate/test_check_after_command.py` was written
   first. Against the old `check_after`,
   `test_check_after_leaves_no_command_open` failed with
   `AssertionError: check_after left a command open` / `assert {} is None`
   (the right reason); `test_check_after_keeps_a_command_open` passed, as it
   describes behavior the old code already had (it guards the fix from
   ending the caller's command). Then `tcw/migrate/execute.py`:
   `check_after` notes `outside = layered.command_state() is None`, ends and
   begins the command as before, runs the check (moved unchanged into
   `_check_after`), and in a `finally` ends the command when `outside`.
   Both tests pass.
2. **Plan step 2.** `tests/conftest.py` gains `_no_command_left_open`.
   Mutation check: with `tcw/migrate/execute.py` put back to `main`'s, the
   reproduction gave `85 passed, 7 errors`, the seven errors being exactly
   the seven stale-progress tests found when the defect was bisected at spec
   (`test_ac2_…`, `test_ac7_…`, `test_ac15_…`, both `test_ac16_…`,
   `test_a_converted_file_edited_after_its_input_was_deleted_is_written`,
   `test_the_phase_a_write_back_command_works_too`), each with the guard's
   message. The five lookup tests passed in that run, since the guard ends
   the leaked command.
3. **The sweep.** The plan's full-suite run with a temporary guard on the
   unchanged code was started, then stopped at about 4%: the only leak path
   in the old code had already been shown, and the final full run with the
   real guard is the same sweep. That run found no other test that leaves a
   command open.
4. **Documentation Sync.** `docs/changelogs/upcoming/TCW-215-….md`
   (Any-Code-Change). No other entry fires: no user-visible behavior,
   command, key, layout or guide content changes.

## Test results (run just now)

- `pytest -q -p no:cacheprovider tests/migrate/test_stale_progress_advice.py tests/test_project_lookup.py`:
  85 passed (criterion 1).
- `pytest -q -p no:cacheprovider tests/migrate/ tests/test_project_lookup.py`:
  528 passed (criterion 2).
- Full suite as CI runs it, from the worktree root with the worktree's
  `.venv/bin` first on `PATH`, at `31e56c93c`:
  `pytest -p no:cacheprovider -q -rfE` gave
  **9995 passed, 139 skipped in 1379.93s** (criterion 5).

## What the plan or spec got wrong

- The spec said CI stays green because a later in-process `main` call ends
  the leaked command. True in effect (the suite was green before), but not
  shown test by test; it no longer matters, since the guard ends any leak at
  the test that made it.
- Plan step 2's sweep with a temporary guard on the unchanged code was
  replaced by the final full run with the real guard, as above.

## Records changed

None (`capabilities.yaml`: all lists empty, as the spec says).

## Rejections answered

None; this is the first round.

## Note for the branch in flight on another machine

`tcw/migrate/execute.py` is changed here (`check_after`, around lines
520-545). TCW-235 changes the same file's put-back advice (`_write_back`,
around line 247): separate functions.
