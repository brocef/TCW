# Plan — A generate hook keeps running when tcw is stopped with SIGTERM

Follows [the spec](../spec/spec.md); "AC n" is its acceptance criterion n.
Written in an autonomous run; the decisions taken in the requester's place
are in the spec, each marked **Decision**.

This item changes TCW's own code, so from step 1 on the lifecycle is worked
by hand (this repository's `CLAUDE.md`: do not drive the lifecycle with the
`tcw` CLI while TCW's own code is being changed). Move the ticket to
`implement` before step 1, and do yourself what the move's checks would have
done.

Each step writes its tests first, runs them and sees them fail for the
reason given, then makes the change. Steps 1 and 2 write tests that are
meant to be red until step 3, so steps 1 to 3 are one unit: do not commit
between them. Run the suite as CI does, with bare `pytest`; it passes at the
end of step 3 and of step 4.

## Step 1 — the real-signal test, red

`tests/test_interrupt.py` changes (no other test file):

- Rename `_default_sigint` to `_default_signals` and make it reset both
  SIGINT and SIGTERM to `signal.SIG_DFL` in the child; keep its docstring's
  reason and add that the same holds for SIGTERM. Update its two users.
- Generalise `_interrupted(argv, cwd, tmp_path, ready)` into
  `_signalled(argv, cwd, tmp_path, ready, sig=signal.SIGINT, group=True)`:
  identical, except that it sends `sig`, with `os.killpg(child.pid, sig)`
  when `group` is true and `os.kill(child.pid, sig)` when it is false. Keep
  `_interrupted` as a one-line call of `_signalled` so the existing tests
  read unchanged.
- Move the "wait until the hook's process is gone" loop out of
  `test_a_real_interrupt_kills_a_running_generate_hook` into a helper
  `_assert_gone(pid, within=10)` (poll `os.kill(pid, 0)` every 50 ms until
  `ProcessLookupError`, failing with `the hook <pid> is still running`), and
  the `finally` that SIGKILLs a leftover hook into `_kill_leftover(ready)`.
  The existing test uses both and asserts what it asserted before.
- New test, parametrized over `group` in `[False, True]` with ids
  `to-tcw-alone` and `to-its-group`:
  `test_sigterm_kills_a_running_generate_hook(tmp_path, group)`. Project and
  item as in the existing generate test (`_ready_hook`,
  `make_project(... {"stages": {"spec": {"prompt": [{"generate": hook}]}}})`,
  `_new_item`). Run `["work", "stage", "prompt", "spec", item]` through
  `_signalled(..., sig=signal.SIGTERM, group=group)`. Assert: return code
  `-signal.SIGTERM`; standard output `""`; `"Traceback"` not in standard
  error; `_assert_gone(int(ready.read_text()))`. `_kill_leftover(ready)` in a
  `finally`. (AC 1)

Run it: both cases fail at `_assert_gone` with "is still running" (the return
code already matches today). If either fails for any other reason, fix the
test before going on. The existing tests still pass.

## Step 2 — the in-process tests, red

New file `tests/work/test_generate_sigterm.py`, skipped on Windows like
`tests/test_interrupt.py`. Helpers in the file:

- `_hook(tmp_path)`: the same ready-file command as `_ready_hook` (import it
  from `tests.test_interrupt`).
- `_call(command, tmp_path)`: `run_generate(command, tmp_path,
  dict(os.environ), "", timeout=60, output_cap=65536)`.
- `_send_when_ready(ready, then=None)`: starts a daemon thread that polls
  for `ready` every 50 ms (60-second limit), then sends
  `os.kill(os.getpid(), signal.SIGTERM)` and, if given, calls `then()`.
- A fixture `restore_sigterm` that records `signal.getsignal(SIGTERM)` and
  puts it back in its teardown, so a failing test can never leave pytest
  with a test handler, or with the default one when it had another.

Tests (each uses `restore_sigterm` and installs its own SIGTERM handler
before anything else, so a missing fix fails the test rather than killing
the run):

- `test_sigterm_chains_to_the_callers_handler_after_killing_the_hook`: the
  handler appends to a list and raises a local `class Stop(Exception)`.
  `pytest.raises(Stop)` around `_call`; the list has one entry;
  `_assert_gone(pid)`; `signal.getsignal(SIGTERM)` is the test's handler.
  This one **passes today**: the test's handler is the live one, raises
  `Stop` inside the wait loop, and the existing `except BaseException`
  kills the hook. It guards that the fix hands the signal on to the
  caller's handler and restores it, and is mutation-checked in step 3.
  (AC 2)
- `test_a_callers_handler_that_returns_gets_a_generate_error`: the handler
  only appends. Call with `timeout=5`.
  `pytest.raises(GenerateError, match="SIGTERM")`; one call; hook gone;
  handler restored. Red today: the test's handler swallows the signal, the
  hook runs on until the 5-second limit, and the `GenerateError` says
  "exceeded the 5s timeout", which does not match. (AC 3)
- `test_an_ignored_sigterm_stays_ignored`: set `SIG_IGN`; the hook is
  `printf %s $$ > <aside>; mv <aside> <ready>; while [ ! -e <go> ]; do sleep
  0.05; done; printf done`; `_send_when_ready(ready, then=lambda:
  go.touch())`. `_call` returns text `done`; `signal.getsignal(SIGTERM) is
  signal.SIG_IGN`. Passes today; it guards the `SIG_IGN` rule in step 3 and
  is mutation-checked there. (AC 4)
- `test_from_another_thread_it_runs_as_before`: run `_call("printf hi",
  tmp_path)` in a `threading.Thread`, capturing its result or exception;
  result text `hi`, no exception. Passes today; it guards the main-thread
  rule, mutation-checked in step 3. (AC 5)

Import `_assert_gone` from `tests.test_interrupt` (step 1).

## Step 3 — the change, in `tcw/work/generate.py`

1. Add, beside `_kill_group`:

   ```python
   class _Terminated(BaseException):
       """SIGTERM while a hook runs (TCW-181). A `BaseException`, like
       `KeyboardInterrupt`, so no `except Exception` on the way out of the
       wait swallows it."""
   ```

   and a helper `_catch_sigterm() -> object | None` that returns the
   previous handler when it installed one, `None` when it did not. It does
   not install when the caller is not the main thread, or when
   `signal.getsignal(signal.SIGTERM)` is `signal.SIG_IGN` or `None`. Its
   handler raises `_Terminated` the first time and does nothing after
   (a closure flag), per spec Design 1.
2. In `run_generate`, right after the `Popen` `try`/`except`:
   `previous = _catch_sigterm()`; wrap everything from the creation of the
   reader threads to the end of the `returncode` block (`:115-184` today) in
   `try: ... finally:` that restores `previous` with `signal.signal` when it
   is not `None`. The existing `except BaseException` around the loop stays
   as it is.
3. Around that `try`/`finally`, `except _Terminated:` (reached only after
   the inner `except BaseException` killed the group and the `finally`
   restored the handler): `os.kill(os.getpid(), signal.SIGTERM)`, then
   `raise GenerateError(f"`{command}` was stopped because tcw received
   SIGTERM; nothing was used")`. A comment says why: with the default
   handler the process ends inside `os.kill`, exactly as it would have
   without this handler; with a caller's own handler, that handler decides.
4. Update the comment on the existing `except BaseException` to say "an
   interrupt (Ctrl-C) or SIGTERM", and the module docstring's list of what
   goes wrong with one line on it.

Done when: steps 1 and 2's tests pass, and the whole suite passes.

**Mutation checks** (each, then undo it):

- Remove the `os.kill` in 3: the real-signal test fails on the return code
  (`tcw` would exit 1 with a `GenerateError` line instead of dying by
  SIGTERM); the chaining test fails (no `Stop`).
- Remove the `SIG_IGN` check: `test_an_ignored_sigterm_stays_ignored` fails
  (the hook is killed, a `GenerateError` instead of `done`).
- Remove the main-thread check: `test_from_another_thread_it_runs_as_before`
  fails with `ValueError`.
- Remove the `finally` restore: the chaining test fails on
  `signal.getsignal`.

## Step 4 — Documentation Sync

Run the `documentation-sync` skill. Entries from `tcw work docs` and whether
each fires:

- `docs/changelogs/upcoming/TCW-181-a-generate-hook-keeps-running-when-tcw-is-stopped-with-sigterm.md`
  — **Any-Code-Change, fires.** Under `## Fixed`: `run_generate` installs a
  SIGTERM handler while a `generate` hook runs (main thread only, not when
  SIGTERM is ignored), kills the hook's process group on SIGTERM, restores
  the previous handler and re-sends SIGTERM to its own process, so `tcw` still
  dies by SIGTERM; an in-process caller's own handler runs instead. Under
  `## Internal`: the signal-test helpers in `tests/test_interrupt.py`
  (`_signalled`, `_default_signals`, `_assert_gone`).
- `docs/release-notes/upcoming/TCW-181-a-generate-hook-keeps-running-when-tcw-is-stopped-with-sigterm.md`
  — **Public-API, fires** (user-facing behavior). Under `## Fixes`: "A script
  that a stage runs to generate its prompt is now stopped when `tcw` itself
  is stopped with SIGTERM (`kill <pid>`, or a harness or job runner timing it
  out); before, it kept running until its own time limit. `tcw` still ends
  the way it did."
- `docs/guide/<topic>.md` — **Guide-Topic-Change, fires** for
  `docs/guide/configuration.md`: in the "Each has limits" bullet, add "A
  `generate:` script, and anything it started, is also stopped when `tcw` is
  stopped by Ctrl-C or SIGTERM while waiting on it."
- `skills/configure/references/work.md` — the same sentence at the end of
  "What a `generate:` binding gets", because `docs/guide/configuration.md`
  sends readers there for the full rules. No configuration key changes, so
  the Configuration-Key-Change trigger itself does not fire; this is to keep
  the two in step.
- `README.md` — Public-API: does not fire in substance; the README says
  nothing about signals or how hooks end. No change.
- `docs/guide/jira.md` — Jira-Change: does not fire.
- `skills/<component>/SKILL.md` — Skill-Driven-Component: does not fire; no
  CLI surface, field, lifecycle rule or guardrail changes, and
  `skills/work/references/commands.md` lists exit codes, of which there is no
  new one.
- `docs/use-cases.md` — Project-Setup-Change: does not fire (spec, Use
  cases: no setup behaves differently, no gap closed or found).
- `capabilities.yaml` declares no change, so no capability record is edited.

Done when: `tests/test_cli_guide.py` and the documentation tests pass, and
`tcw validate` reports no new finding (run with the checkout's own `tcw`
after the code change, as review would).

## Verification beyond the tests

- Run the reproduction probe from the spec once more after step 3 and
  record its output in the implement round: both lines should read
  `rc=-15 ... hook_alive_after_1s=False`.
- By hand, in a terminal: a project with a `generate:` binding of `sleep
  120`, `tcw work stage prompt spec <item> & sleep 2; kill $!; wait $!; echo
  $?` prints 143, and `pgrep -f 'sleep 120'` finds nothing. The tests cannot
  check what an interactive shell reports.
- What cannot be verified: a SIGTERM in the milliseconds between `Popen`
  returning and the handler being installed (a spec Non-goal); no test is
  written for it, because one that hit the window would rely on timing.

## Traceability

| AC | Step |
| -- | ---- |
| 1  | 1, 3 |
| 2  | 2, 3 |
| 3  | 2, 3 |
| 4  | 2, 3 |
| 5  | 2, 3 |
| 6  | 1 (existing tests kept), 3 |
| 7  | 4 |
| 8  | every step |
