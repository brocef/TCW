# Spec — A generate hook keeps running when tcw is stopped with SIGTERM

Written in an autonomous run with no person present. Every decision taken in
the requester's place is marked **Decision**, with its reason and the option
not taken, so it can be reversed. Code references are to `main` at
`e47ec0e0` (2026-12-01).

## Capability changes

None. `capabilities.yaml` declares empty lists.

No capability record promises what happens to a `generate:` script when `tcw`
is stopped: `run-a-lifecycle-stage` and `configure-the-work-lifecycle`
describe what a script receives and its output cap, and
`rely-on-one-output-contract` lists exit codes, where SIGTERM has no row
(a process killed by a signal has no exit code of its own; see Design 3).
TCW-139 made the same kind of fix for Ctrl-C without a capability change.
**Decision:** keep it that way. The alternative, a sentence in
`configure-the-work-lifecycle` saying a script is stopped with `tcw`, is
listed for the advisors.

## Reproduction

Run on `main` at `e47ec0e0` with a probe built on the suite's own helpers
(`tests/test_interrupt.py`: `_ready_hook`, `_new_item`, `_env`,
`_default_sigint`). A project whose `spec` stage has the prompt binding
`generate: printf %s $$ > <aside>; mv <aside> <ready>; exec sleep 60`; an item
made with `tcw work new Thing`; `python -m tcw.cli work stage prompt spec
<item>` started in its own process group; once `<ready>` exists, SIGTERM sent;
one second later, `os.kill(<hook pid>, 0)` asks whether the hook still runs.

```
to_group=False tcw rc=-15 stderr='' hook_alive_after_1s=True
to_group=True  tcw rc=-15 stderr='' hook_alive_after_1s=True
```

- SIGTERM to the `tcw` process alone: `tcw` is killed by SIGTERM (return code
  `-15`, which a shell shows as 143), prints nothing, and the hook is still
  running a second later.
- SIGTERM to `tcw`'s whole process group, as some supervisors do: the same.
  The hook runs in its own session, so the group signal never reaches it.

What should happen: the hook, and anything it started, is gone shortly after
`tcw` ends, as it is after Ctrl-C since TCW-139.

## Problem

1. **The hook is out of reach of any signal sent to `tcw`'s group.**
   `run_generate` (`tcw/work/generate.py:98`) starts the hook with
   `start_new_session=True` (`:107-111`), so that the output cap and the time
   limit can kill its whole process group (`_kill_group`, `:82-95`). The same
   choice means a signal sent to `tcw`'s process group does not reach it.
2. **Only an interrupt is turned into a kill.** The wait loop (`:148-165`) is
   wrapped in `except BaseException` (`:166-175`), which kills the hook's
   group, waits up to a second to collect it, and re-raises. That runs for
   Ctrl-C because Python turns SIGINT into `KeyboardInterrupt`. SIGTERM has no
   Python handler during a normal command: `tcw` installs none
   (`tcw/cli.py:488-546` handles only `KeyboardInterrupt` and
   `BrokenPipeError`), so the operating system's default action ends the
   process at once, no Python code runs, and the `except` is never reached.
3. **Where SIGTERM is handled today.** Only `tcw serve` installs a SIGTERM
   handler (`tcw/serve/server.py:448-452`), in the main thread, restoring the
   previous one when it stops; its handler raises `_Terminated`
   (`:464-471`), which `serve` turns into `stopped` and exit 0 (`:455`).
   `tcw serve` never runs a `generate` hook: the only caller of
   `run_generate` is `compose` (`tcw/work/resolve.py:378`), reached from
   `tcw work stage prompt` and `tcw work procedure` (`tcw/work/cli.py:671`,
   `:705`).

**The sweep for the same defect, repository-wide.** Searched `tcw/` for
`start_new_session`, `process_group`, `setsid`, `Popen`, `subprocess.run` and
`signal.signal`:

- `run_generate` is the only place that starts a process in its own session
  or group (`tcw/work/generate.py:111`); the only `Popen` is there too.
- `pre`/`post` hooks (`tcw/work/hooks.py:78`) and git
  (`tcw/store/fs.py:183`, `tcw/store/project.py:203`,
  `tcw/migrate/plan.py:199`) run through `subprocess.run` in `tcw`'s own
  process group, so a SIGTERM sent to the group reaches them directly. A
  SIGTERM sent to the `tcw` process alone leaves a running `pre`/`post` hook
  behind, as it does today; that is the same limit TCW-139 accepted for
  SIGINT sent to the process alone, and it is a Non-goal here.
- `evals/` and `tests/` install no SIGTERM handler that `run_generate` would
  meet (`tests/serve/test_process.py` sends SIGTERM to a separate `tcw serve`
  process).

## Goals

1. When `tcw` receives SIGTERM while it waits on a `generate` hook, it kills
   the hook's process group (the hook and anything it started) before it
   ends, whether the signal was sent to `tcw` alone or to its process group.
2. `tcw` then ends exactly as it does today on SIGTERM: killed by SIGTERM, so
   a shell shows status 143 and a Python parent sees return code `-15`, and
   nothing is printed.
3. Nothing else changes: Ctrl-C behaves as TCW-139 made it; `tcw serve`'s
   SIGTERM (`stopped`, exit 0) is untouched; a program that calls
   `run_generate` or `tcw.cli.main` inside its own process keeps its own
   SIGTERM handling, including a SIGTERM it has chosen to ignore.

## Non-goals

- SIGTERM at any time other than while a `generate` hook runs. Every other
  command, and `tcw work stage prompt` before or after its hook, still dies at
  once, as today.
- SIGTERM sent to the `tcw` process alone while a `pre` or `post` hook runs.
  Those hooks share `tcw`'s process group, so killing their group would kill
  `tcw` itself; a SIGTERM sent to the group already reaches them.
- SIGHUP, SIGQUIT and other signals. SIGKILL cannot be caught by any
  program.
- The few milliseconds between the hook starting and the handler being
  installed (Design 1): a SIGTERM there still ends `tcw` at once and leaves
  the hook running until its timeout. Closing it would need the signal to be
  blocked while the hook starts, and a blocked signal is inherited by the
  hook, which would then ignore SIGTERM itself.
- Saying anything on standard error. See Design 3.
- Windows: process groups, `os.killpg` and SIGTERM here are the POSIX ones,
  which `run_generate` already relies on.

## Design

### 1. A SIGTERM handler that lives only while the hook does

In `run_generate`, immediately after `Popen` returns, a private helper
installs a SIGTERM handler, and a `finally` puts the previous handler back.
The handler covers everything from there until the hook has been collected:
the wait loop and the joins of the reader threads after it
(`tcw/work/generate.py:148-184`), because a hook whose shell has exited can
still have children holding its output pipes open while the threads are
joined.

The handler raises a private `_Terminated(BaseException)`. It derives from
`BaseException`, as `KeyboardInterrupt` does and as `tcw serve`'s own
`_Terminated` does, so that no `except Exception` between the raise and
`run_generate` swallows it. The existing `except BaseException` (`:166-175`)
then does what it already does for Ctrl-C: kills the hook's group, waits up
to a second to collect it, and re-raises.

The handler is installed only when both hold:

- the caller is the main thread (`threading.current_thread() is
  threading.main_thread()`, the test `tcw serve` uses at
  `tcw/serve/server.py:448`), because Python allows signal handlers to be set
  only there and `signal.signal` raises `ValueError` elsewhere; from any
  other thread `run_generate` behaves as today;
- the current handler is not `SIG_IGN` and not `None` (a handler set by C
  code, which Python cannot put back). A caller that chose to ignore
  SIGTERM keeps ignoring it, and the hook runs to its end.

A second SIGTERM that arrives while the first is being handled (while the
group is being killed) is absorbed by the handler, which raises only once:
the process is about to end by SIGTERM anyway, and a second raise could
escape `_kill_group` before the kill is sent.

**Decision: install the handler only around the hook, not process-wide in
`tcw.cli.run`.** Options considered:

- *Around the hook, restoring the previous handler (chosen).* It changes
  behavior only while a `generate` hook runs, which is all the request asks.
  It works the same whether `run_generate` is reached from the `tcw` command
  or from a program calling `main` in-process, and it never meets `tcw
  serve`'s handler, which is installed only while `tcw serve` serves.
- *Process-wide in `run`.* Every command would then run Python code on
  SIGTERM (`finally` blocks, store clean-up) before ending. That may be
  worth having, but it changes every command's behavior on SIGTERM, has to
  be squared with `tcw serve`'s handler, and does nothing for an in-process
  caller of `main`. It is larger than this bug.

### 2. Ending: hand the signal back to whoever had it

After the hook's group is killed, `run_generate` catches its own
`_Terminated`, puts the previous handler back (the `finally` of Design 1,
already run by then), and sends SIGTERM to its own process
(`os.kill(os.getpid(), signal.SIGTERM)`):

- With the default handler, which is what the `tcw` command has, the process
  ends there, killed by SIGTERM: exactly the outcome it has today, a moment
  later and without the hook.
- With a Python handler that an in-process caller installed, Python runs it
  inside `os.kill` (checked on Python 3.14: a handler that raises makes
  `os.kill` raise), so the caller's own SIGTERM handling happens as it would
  have without this change. If that handler raises, its exception goes on up
  from `run_generate`. If it returns, `run_generate` raises
  `GenerateError("`<command>` was stopped because tcw received SIGTERM;
  nothing was used")`, the same "nothing was used" every other stopped hook
  reports, since its caller chose to carry on.

**Decision: re-send SIGTERM with the previous handler, not exit with 143.**
An exit with status 143 is a normal exit that a shell happens to show as
143; a supervisor or a shell loop can tell it from a death by SIGTERM, which
is what `tcw` does today. TCW-139 learned this for SIGINT (its spec's revised
Q2: a shell loop treats a normal exit 130 differently from a death by
SIGINT). Re-sending keeps today's outcome exactly, and lets an in-process
caller's own handler decide.

**Decision: do it in `run_generate`, not by passing an exception up to
`main` and `run`.** TCW-139 sends the interrupt up to `main` because `main`
prints a line for it. With nothing to print (Design 3), going up the stack
only runs `finally` blocks of a process that is about to die, and would need
`main` and `run` to learn a second signal. Kept local, the change is one
function.

### 3. Nothing is printed

**Decision: print nothing on standard error, and flush nothing.** Today a
SIGTERM ends every `tcw` command silently, and `tcw serve` prints `stopped`
only because it treats SIGTERM as its normal way to stop. Something that sends
SIGTERM is usually a supervisor or a timeout, not a person reading the
terminal. A line such as `tcw work stage prompt: terminated` would mean
passing the signal up to `main` (Design 2) for that alone. Not flushing
standard output keeps today's behavior and avoids a flush that could block on
a pipe nobody reads any more. `tcw work stage prompt` prints its prompt only
after every binding has resolved (`tcw/work/cli.py:671-686`), so nothing of
the prompt is lost that was not already lost today.

### 4. Documentation

`docs/guide/configuration.md`, the "Each has limits" bullet, and
`skills/configure/references/work.md`, "What a `generate:` binding gets", each
gain one sentence: a `generate:` script is stopped, with anything it
started, when `tcw` is stopped by Ctrl-C or SIGTERM while it waits on the
script. A changelog and a release-notes entry say the same.

## Abstraction litmus test

No operation is added or changed. The change is to how the `generate` hook
runner ends when its process receives SIGTERM; none of the twelve backend
operations is touched, and nothing reads or writes what a backend owns. A
`generate` hook runs the same way for files and for Jira.

## Use cases

Dimension touched: how a command ends when stopped from outside.

- **UC-1 to UC-8**: not affected one by one. `run_generate` runs the same
  way in every setup; no store, project relation or scope is read
  differently.
- **S-2 Which agent harness**: an agent harness that times out a command
  with SIGTERM is the case the request names. The behavior is in the `tcw`
  CLI, so Claude Code, Codex and Pi get it alike. No skill changes.
- **S-3 Which backend keeps the work**: identical for files and Jira.
- **S-6 Unattended and automated runs**: a scheduled job or harness that
  stops `tcw` with SIGTERM no longer leaves a script running. The outcome it
  sees (death by SIGTERM, 143 in a shell, nothing printed) is unchanged, so
  the exit-code requirement holds.
- **S-8 Partial failure**: `tcw work stage prompt` changes nothing on disk or
  in a backend, so there is no half-finished state to report.

Checklist: 1 (where it looks), 2 (whose things), 3 (across projects), 9
(file formats) do not apply: nothing is located, read or written. 4: passes,
above. 5: no person is assumed. 6: nothing is carried by a harness feature.
7: nothing is half-done. 8: a UC-1 project pays nothing; installing and
restoring a handler costs microseconds. 10: the tests send a real SIGTERM to
a real `tcw` process. No new setup found, so `docs/use-cases.md` is
unchanged.

## Acceptance criteria

1. With the prompt binding `generate: printf %s $$ > <aside>; mv <aside>
   <ready>; exec sleep 60` on the `spec` stage, `python -m tcw.cli work stage
   prompt spec <item>` started in its own process group with SIGINT and
   SIGTERM both reset to their defaults in the child, and SIGTERM sent once
   `<ready>` exists: `tcw` ends with return code `-signal.SIGTERM`, standard
   output is empty, standard error contains no `Traceback`, and within 10
   seconds of `tcw` ending no process with the number written to `<ready>`
   exists. This holds both when SIGTERM is sent to the `tcw` process alone
   and when it is sent to its process group. (Today: the hook is still
   running; see Reproduction.)
2. In-process, in the main thread, with a SIGTERM handler installed by the
   test that records its call and raises a test exception: `run_generate`
   running the same hook, and SIGTERM sent to the test's own process once
   `<ready>` exists, raises the test's exception; the hook's process is gone
   within 10 seconds; the test's handler was called exactly once; and
   afterwards `signal.getsignal(signal.SIGTERM)` is the test's handler.
3. As 2, but the test's handler records its call and returns: `run_generate`
   raises `GenerateError` whose message contains `SIGTERM`; the hook is gone;
   the handler is restored.
4. With SIGTERM set to `SIG_IGN` by the test, `run_generate` running a hook
   that writes `<ready>` and then waits for a `<go>` file the test creates
   after sending itself SIGTERM: `run_generate` returns the hook's output,
   and afterwards `signal.getsignal(signal.SIGTERM)` is still `SIG_IGN`.
5. `run_generate` called from a thread other than the main thread, with the
   hook `printf hi`, returns `hi` and raises nothing.
6. Unchanged and still passing: `test_a_real_interrupt_kills_a_running_generate_hook`
   and the other tests in `tests/test_interrupt.py` (Ctrl-C), and
   `tests/serve/test_process.py::test_stdout_is_the_url_alone_and_sigterm_exits_0`
   (`tcw serve`'s SIGTERM).
7. `docs/guide/configuration.md` and `skills/configure/references/work.md`
   each say a `generate:` script is stopped, with what it started, when
   `tcw` is stopped by Ctrl-C or SIGTERM;
   `docs/changelogs/upcoming/<folder>.md` and
   `docs/release-notes/upcoming/<folder>.md` exist for this item.
8. The suite passes when run as CI runs it (bare `pytest`).

## Risks

- **Signal tests can be slow or hang under load.** As in TCW-139, the tests
  wait for an event (the `<ready>` file), never a fixed time, with generous
  deadlines, and kill whatever they started in a `finally`. The child resets
  SIGINT and SIGTERM to their defaults, because a suite started as a
  background job may run with them ignored and a child inherits that
  (TCW-139's review fix).
- **An in-process test that sends SIGTERM to the test process.** If the
  handler were not installed, or the test's own handler not in place, the
  signal would end the whole pytest run. Each such test installs its own
  handler first and restores the original in a `finally`, so a failure is a
  failed test, not a dead run.
- **Restoring a handler that is not a Python function.** `signal.getsignal`
  returns `None` for a handler installed by C code, and `signal.signal`
  refuses `None`. When the previous handler is `None`, `run_generate` does
  not install its own (treated like `SIG_IGN`: leave it alone).
- **A hook that ignores SIGKILL**: impossible; SIGKILL cannot be ignored. A
  hook stuck in an uninterruptible system call can outlive the one-second
  wait; the process ends anyway, as with Ctrl-C today.

## Notes

The QA plan is in `resources/qa-plan.md`; the session that posts comments
posts it unchanged.
