# Spec — A generate hook keeps running when tcw is stopped with SIGTERM

Written in an autonomous run with no person present. Every decision taken in
the requester's place is marked **Decision**, with its reason and the option
not taken, so it can be reversed. Code references are to `main` at
`e47ec0e0` (2026-12-01).

**Revised before implementation**, after two advisors (Codex and a second
agent) read this spec. Three changes, each marked *(revised)* below:

1. **A defect both advisors found on their own.** The existing
   `except BaseException` that kills the hook's process group covers only
   the wait loop (`tcw/work/generate.py:148-175`). The joins of the reader
   threads and the final `proc.wait` after it (`:177-184`) are outside it.
   A signal that arrives there, for example while the hook's shell has
   exited but a child it started still holds the output pipe open, raises
   past the kill, and the hook's children survive. The first version of
   this spec said the handler covers the joins, but covering them with the
   handler alone is not enough: the kill has to cover them too. The same
   gap exists for Ctrl-C today (TCW-139's code), and the same fix closes
   it. Design 1 and acceptance criterion 9 are new or changed for it.
2. **A wrong reason in Design 2.** It said a shell loop stops after a child
   killed by SIGTERM. That is true of SIGINT only: bash carries on after a
   child dies of SIGTERM (the second advisor tested it). The reasons to end
   by the signal are rewritten.
3. **A wrong claim about the start-up gap.** The first version said a
   SIGTERM in the moment between the hook starting and the handler being
   installed leaves the hook "running until its timeout". But the timeout is
   enforced by `tcw` itself; once `tcw` is dead nothing enforces it, so the
   hook runs for as long as it likes. The gap is now closed (Design 1,
   "Before the hook starts"; acceptance criterion 10), as the second advisor
   suggested, rather than left as a Non-goal.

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
3. Nothing else changes: Ctrl-C behaves as TCW-139 made it (except that a
   Ctrl-C while the reader threads are joined now kills the hook's group
   too, *(revised)*, Design 1); `tcw serve`'s
   SIGTERM (`stopped`, exit 0) is untouched; a program that calls
   `run_generate` or `tcw.cli.main` inside its own process keeps its own
   SIGTERM handling, including a SIGTERM it has chosen to ignore.
4. *(revised)* Goal 1 holds also for a SIGTERM that arrives while the hook
   is being started, and for a SIGTERM or Ctrl-C that arrives after the
   hook's shell has exited while a process it started still holds its
   output pipe open.

## Non-goals

- SIGTERM at any time other than while a `generate` hook runs. Every other
  command, and `tcw work stage prompt` before or after its hook, still dies at
  once, as today.
- SIGTERM sent to the `tcw` process alone while a `pre` or `post` hook runs.
  Those hooks share `tcw`'s process group, so killing their group would kill
  `tcw` itself; a SIGTERM sent to the group already reaches them.
- SIGHUP, SIGQUIT and other signals. SIGKILL cannot be caught by any
  program.
- Saying anything on standard error. See Design 3.
- Windows: process groups, `os.killpg` and SIGTERM here are the POSIX ones,
  which `run_generate` already relies on.

## Design

### 1. A SIGTERM handler that lives only while the hook does

In `run_generate`, just before `Popen`, a private helper installs a SIGTERM
handler, and a `finally` puts the previous handler back. The handler works in
two phases *(revised)*:

- **Before the hook starts** (while `Popen` runs), it only records that
  SIGTERM arrived. It must not raise there: Python runs a signal handler
  between two steps of Python code, and `Popen`'s Python code goes on after
  the child has been created, so an exception raised inside `Popen` would
  lose the only reference to a child that is already running, and nothing
  could kill it. Installing a Python handler before `Popen` is safe for the
  hook: a handler set by a program is reset to the default when the child
  starts a new program (`exec`), unlike a *blocked* signal, which the child
  would inherit and keep ignoring.
- **Once `Popen` has returned**, the helper is *armed*: if SIGTERM was
  recorded during `Popen`, it raises at once; from then on the handler
  raises when SIGTERM arrives.

The armed phase covers everything until the hook has been collected: the
start of the reader threads, the wait loop, the joins of the reader threads
and the final `proc.wait` (`tcw/work/generate.py:115-184`), because a hook
whose shell has exited can still have children holding its output pipes open
while the threads are joined.

The handler raises a private `_Terminated(BaseException)`. It derives from
`BaseException`, as `KeyboardInterrupt` does and as `tcw serve`'s own
`_Terminated` does, so that no `except Exception` between the raise and
`run_generate` swallows it.

**The kill must cover the same region *(revised)*.** Today the
`except BaseException` that kills the hook's group, waits up to a second to
collect it and re-raises (`:166-175`) wraps only the wait loop. The joins and
the final collection (`:177-184`) are outside it, so a signal that arrives
there, when the hook's shell has exited but a child it started still holds
its output pipe open and the joins wait up to five seconds each, raises past
the kill and leaves that child running. That gap exists for Ctrl-C today
(TCW-139's code) as well as for the new handler. The `except BaseException`
is widened to cover the whole armed region, from arming to the final
collection, and so closes the gap for both signals.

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
- *(revised)* If SIGTERM arrived while `Popen` ran and `Popen` then failed
  (there is no hook to kill), the previous handler is put back and SIGTERM
  re-sent in the same way; if that returns, the usual `could not be
  started` `GenerateError` is raised.

**Decision: re-send SIGTERM with the previous handler, not exit with 143.**
*(Reason revised.)* An exit with status 143 is a normal exit that a shell
happens to show as 143, and the programs that start `tcw` can tell it from a
death by SIGTERM, which is what `tcw` does today: a Python parent's
`subprocess` reports return code `-15` for a death by SIGTERM and `143` for a
normal exit with 143, and a supervisor reading the wait status sees "killed
by signal 15" in one case and "exited 143" in the other; bash prints its
`Terminated: 15` notice for a background job only in the first case.
Acceptance criterion 1 requires `-15`. (The first version of this spec gave
a shell loop as the reason, by analogy with TCW-139's revised Q2. That
reason is wrong for SIGTERM: bash stops a loop when a child dies of SIGINT,
not when it dies of SIGTERM.) Re-sending keeps today's outcome exactly, and
lets an in-process caller's own handler decide.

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
9. *(revised)* With the prompt binding `generate: sleep 60 & printf %s $! >
   <aside>; mv <aside> <ready>; printf %s $$ > <aside2>; mv <aside2>
   <shell>` (a shell that starts a child holding its output pipe and then
   exits), `tcw work stage prompt spec <item>` run as in 1, and the signal
   sent once both files exist and the shell's process is gone (collected by
   `tcw`, so `tcw` is past its wait loop and joining its reader threads):
   - SIGTERM, to `tcw` alone and to its group: return code `-15`, nothing
     on standard output, no `Traceback`, and the `sleep` (the number in
     `<ready>`) gone within 10 seconds;
   - SIGINT to its group, as a terminal's Ctrl-C: return code `-2`, the one
     line `tcw work stage prompt: interrupted`, and the `sleep` gone within
     10 seconds. (Today the `sleep` survives.)
10. *(revised)* In-process, with `subprocess.Popen` as `run_generate` sees
    it replaced by a wrapper that sends SIGTERM to the test's own process,
    and a test handler that records its call and returns: whether the
    signal is sent before the real `Popen` or after it returns (inside the
    wrapper, where Python runs the handler), `run_generate` raises
    `GenerateError` whose message contains `SIGTERM`, the hook started by
    the real `Popen` is gone, the test's handler was called once, and it is
    the installed handler afterwards. When the wrapper sends SIGTERM and
    then raises `OSError`, the test's handler is called once and
    `run_generate` raises the `could not be started` `GenerateError`.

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
- *(revised)* **A SIGTERM between `Popen` returning and arming.** None:
  the handler is installed before `Popen` and records the signal; arming
  raises for a recorded one. A SIGTERM after the final collection and
  before the previous handler is restored also raises `_Terminated`; the
  hook has already been collected then, and `tcw` ends by SIGTERM as
  before.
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
