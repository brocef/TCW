# Implement — round 1

The lifecycle was worked by hand: `tcw/` was being edited, so the `tcw` CLI
did not drive it (CLAUDE.md's exception). This run made no Jira change: the
ticket's move to `implement` (which the plan asks for before step 1) and the
QA plan comment are left to the session that merges this branch.

Before any code, the spec and plan were revised to the advisors' answers
(the notes at the top of each say what changed and why, and each changed
part is marked *(revised)*).

## What was done, by plan step

1. `tests/test_interrupt.py`: `_default_sigint` became `_default_signals`
   (resets SIGTERM as well as SIGINT in the child); `_interrupted` is a
   one-line call of the new `_signalled` (any signal, to `tcw` alone or to
   its group, with an optional `also_wait` condition); the wait for the
   hook to be gone and the clean-up moved into `_is_gone`, `_assert_gone`
   and `_kill_leftover`, which the existing Ctrl-C test now uses. New
   tests: `test_sigterm_kills_a_running_generate_hook` (to `tcw` alone, to
   its group; AC 1) and
   `test_a_signal_while_the_pipes_drain_kills_what_the_hook_started`
   (SIGTERM alone, SIGTERM to the group, Ctrl-C; AC 9). Before the change
   all five cases were red at `_assert_gone` with "the hook <pid> is still
   running", the return code and streams already matching; the Ctrl-C case
   shows the gap in TCW-139's code. The eight existing tests stayed green.
2. New `tests/work/test_generate_sigterm.py`, in-process, each test behind
   its own SIGTERM handler and the `restore_sigterm` fixture. Before the
   change: `test_a_callers_handler_that_returns_gets_a_generate_error` and
   both cases of `test_sigterm_while_the_hook_starts_is_not_lost` were red
   for the intended reason (the `GenerateError` said "exceeded the 5s
   timeout", not SIGTERM). Green before the change, as the plan expected,
   and guarded by the mutation checks below: the chaining test, the
   ignored-SIGTERM test, the other-thread test and
   `test_sigterm_then_a_failed_start`.
3. `tcw/work/generate.py`: `_Terminated(BaseException)`; `_SigtermCatch`
   (`install`, `arm`, `restore`), installed before `Popen`, recording only
   until `arm()` and raising once after; `_resend_sigterm`. `run_generate`
   now wraps the old body, moved into `_run`, in `try`/`finally: restore()`
   and turns `_Terminated` into a re-sent SIGTERM followed by
   `GenerateError("... was stopped because tcw received SIGTERM; nothing was
   used")`. In `_run`, the `except BaseException` that kills the group now
   covers everything from `arm()` to the final `proc.wait`, not the wait
   loop alone. A failed `Popen` after a recorded SIGTERM restores and
   re-sends before raising `could not be started`. The module docstring and
   the comment on the kill mention SIGTERM.
4. Documentation sync (entries from `tcw work docs`): the changelog and
   release-notes entry files; one sentence in `docs/guide/configuration.md`
   ("Each has limits"); one paragraph in
   `skills/configure/references/work.md` ("What a `generate:` binding
   gets"). Not fired: `README.md` (says nothing on how hooks end),
   `docs/guide/jira.md`, any `SKILL.md` (no CLI surface, field or exit
   code changed), `docs/use-cases.md` (no setup behaves differently).

## Mutation checks (each applied, run, undone)

- `_resend_sigterm` does nothing: the real-process SIGTERM tests fail
  (`tcw` exits 1 with the `GenerateError` line instead of dying by
  SIGTERM), and so do the in-process chaining and start-up tests.
- No `SIG_IGN` check: only `test_an_ignored_sigterm_stays_ignored` fails.
- No main-thread check: only `test_from_another_thread_it_runs_as_before`
  fails.
- No restore in `restore()`: the chaining, returning-handler and start-up
  tests fail, and the real-process tests too (the re-sent signal meets
  `tcw`'s own handler, which absorbs it).
- The handler raises before `arm()`: the `after` case of
  `test_sigterm_while_the_hook_starts_is_not_lost` fails with "the hook
  <pid> is still running" (the exception lost the running hook), which is
  the reason the two phases exist; the `before` case and the failed-start
  test fail too.
- The kill narrowed back to the wait loop, the joins outside it (the code
  as the first spec described it): all three cases of the pipe-draining
  test fail at `_assert_gone`.

## Test results (run in this session)

- `.venv/bin/pytest -q tests/test_interrupt.py tests/work/test_generate_sigterm.py
  tests/test_generate_hook.py tests/serve/test_process.py tests/test_cli_guide.py
  tests/work/test_compose.py`: 65 passed in 13.11s.
- The signal tests (`tests/work/test_generate_sigterm.py
  tests/test_interrupt.py tests/serve/test_process.py`) five times in a
  row: 32 passed each time (5.5-5.9s); once more under
  `bash -c '... & wait'` (SIGINT ignored, as a background job): 32 passed;
  and `tests/test_interrupt.py` under `bash -c 'trap "" TERM; ... & wait'`
  (SIGTERM ignored as well): 13 passed.
- Documentation tests (`test_doc_vocabulary`, `test_docs_describe_4_0`,
  `test_documentation_config`, `test_documented_cli_surface`,
  `test_upcoming_entries`, `test_skill_path_pointers`,
  `test_possessive_wording`): 906 passed, 5 skipped.
- `.venv/bin/python -m tcw.cli validate`: 0 errors, 0 warnings, 0
  unresolved.
- The whole suite was not run here; the main session runs it on the merged
  result.
- The spec's reproduction probe, after the change:

  ```
  to_group=False tcw rc=-15 stderr='' hook_alive_after_1s=False
  to_group=True tcw rc=-15 stderr='' hook_alive_after_1s=False
  ```

- By hand with the installed console command (`.venv/bin/tcw`), a project
  whose `spec` prompt is `generate: sleep 127`:
  `tcw work stage prompt spec <item> & ...; kill $!; wait $!; echo $?`
  printed `status=143`, and `pgrep -f 'sleep 127'` found nothing after.

## What the plan or spec got wrong

- The kill covered only the wait loop, so a signal during the joins
  escaped it (both advisors). Fixed by widening the region; tested for
  SIGTERM and for Ctrl-C, which had the same gap.
- Design 2's reason for ending by the signal (a shell loop stops) was wrong
  for SIGTERM. Rewritten: a parent sees -15 rather than 143, a supervisor
  sees a death by signal, bash prints its `Terminated: 15` notice, and AC 1
  requires -15.
- The start-up gap was said to leave the hook running "until its timeout";
  `tcw` enforces that timeout, so once `tcw` is dead nothing does. Closed
  instead of left as a Non-goal.
- The plan's helper `_catch_sigterm() -> previous | None` became a small
  class, because the two-phase handler needs state shared by the handler,
  `arm()` and `restore()`.
- The spec's Notes name `resources/qa-plan.md`, which is not in the item's
  folder on this branch; nothing here writes it.

## Records changed

None. `capabilities.yaml` declares no change; no taxonomy change.

## Rejections answered

None (first round).

## Autonomous decisions

- Q4, the handler's scope: Codex chose (a), around the hook only,
  restored in a `finally`; the second advisor chose (a) too. Chosen: (a),
  installed in `run_generate` only, never process-wide in `tcw.cli.run`.
- Q5, how `tcw` ends: both advisors chose (a), re-send SIGTERM to itself
  after restoring the previous handler; a caller's handler that returns
  gets a `GenerateError`, one that raises has its exception go on up.
  Chosen: (a). The reason was corrected as the second advisor showed:
  bash does not stop a loop when a child dies of SIGTERM (that is SIGINT
  only); the real reasons are what parents and supervisors see (-15, a
  death by signal, bash's `Terminated: 15`) and AC 1.
- Q6, what is printed: both advisors chose (a), nothing. Chosen.
- The joins defect: found by both advisors independently; fixed by
  widening the kill's `except BaseException` from the wait loop to
  everything between arming and the final `proc.wait`, which closes the
  same gap for Ctrl-C (TCW-139's code). New test with a hook whose shell
  exits while a `sleep` it started holds the pipe, signalled once `tcw` has
  collected the shell.
- The start-up gap: closed, as the second advisor suggested, rather than
  kept as a Non-goal, because it was small and testable in-process. The
  handler is installed before `Popen` and only records until `arm()`; a
  Python handler, unlike a blocked signal, is not inherited by the hook
  across `exec`, and not raising inside `Popen` keeps the handle on a hook
  that already exists. Tested with a wrapped `Popen` that sends SIGTERM
  before and after the real one.
- Mine: a SIGTERM that arrives while `Popen` fails (no hook to kill) is
  re-sent after the restore, and then the usual `could not be started`
  error is raised (`test_sigterm_then_a_failed_start`).
- Mine: once the kill has begun (a Ctrl-C or the first SIGTERM is being
  handled), a further SIGTERM is absorbed (`catch.raised = True` at the
  start of the `except`), so it cannot interrupt the kill before the
  `killpg` is sent.
- Mine: the in-process tests live in `tests/work/test_generate_sigterm.py`
  and reuse `_ready_hook`, `_assert_gone` and `_kill_leftover` from
  `tests/test_interrupt.py`, one helper per property, as
  `docs/lifecycle/implementation.md` asks.
