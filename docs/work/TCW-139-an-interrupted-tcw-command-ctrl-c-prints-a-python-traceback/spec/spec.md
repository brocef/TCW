# Spec — An interrupted tcw command (Ctrl-C) prints a Python traceback

Written in an autonomous run with no person present. Every decision taken in
the requester's place is marked **Decision**, with its reason, so it can be
reversed. Code references are to `main` at `83b64925` (2026-12-01).

**Revised at implementation, after the advisors' answers.** Two open questions
went to two read-only advisors (Codex and a second reviewer). Q1, Ctrl-C on
`tcw serve`: both agreed with this spec's lean, an interrupt like every other
command, so that part stands. Q2, how the process ends: this spec leaned to a
normal exit with status 130; the second advisor tested it and showed that a
bash loop carries on after a child that exits 130 normally but stops after a
child that dies of SIGINT, and that `tcw` already dies of SIGINT today, so a
normal exit would be a regression for scripts, `xargs` and `make`. Codex also
pointed out that this spec's claim that a loop "stops either way" was wrong.
The process now ends by SIGINT itself (Design 1), and the goals, acceptance
criteria and risks below say so.

## Capability changes

Changed, in `capabilities.yaml`:

- `tcw.capabilities/cli/rely-on-one-output-contract`: its table of exit codes
  gains a row, `130`, a command stopped by an interrupt (Ctrl-C), and its
  "standard error" paragraph says an interrupt ends with one line,
  `<command>: interrupted`.

No capability is added or removed. No taxonomy term changes.

## Reproduction

Run against this checkout (`python -m tcw.cli`, the same `main` the `tcw`
command runs) in a scratch project made with `tcw project new --id demo`. Each
run starts the command as a child process, waits until it is provably busy,
then sends it SIGINT, the signal a terminal sends on Ctrl-C.

**1. A command waiting on standard input** (`tcw work new Something` with a
pipe on standard input that stays open). Exit code `-2` (killed by SIGINT,
which a shell shows as 130); standard error:

```
Traceback (most recent call last):
  File "<frozen runpy>", line 203, in _run_module_as_main
  File "<frozen runpy>", line 88, in _run_code
  File "/Users/brian/Projects/TCW/tcw/cli.py", line 642, in <module>
    sys.exit(main())
             ~~~~^^
  File "/Users/brian/Projects/TCW/tcw/cli.py", line 489, in main
    code = _dispatch(args, command)
  File "/Users/brian/Projects/TCW/tcw/cli.py", line 608, in _dispatch
    return args.func(args)
           ~~~~~~~~~^^^^^^
  File "/Users/brian/Projects/TCW/tcw/work/cli.py", line 276, in _new
    request = read_piped_stdin()
  File "/Users/brian/Projects/TCW/tcw/stdin.py", line 107, in read_piped_stdin
    if not select.select([fd], [], [], wait)[0]:
           ~~~~~~~~~~~~~^^^^^^^^^^^^^^^^^^^^
KeyboardInterrupt
```

**2. `tcw work advance` while a `pre` hook runs** (the hook
`touch <ready>; sleep 60` bound to `work.stages.plan.pre`). Exit code `-2`; a
24-line traceback ending in `subprocess.py ... communicate` and
`KeyboardInterrupt`. Sent to the `tcw` process alone, the hook's `sleep 60`
kept running after `tcw` had exited; sent to the whole process group, as a
terminal does, it stopped.

**3. `tcw work stage prompt spec <item>` while a `generate` prompt binding
runs** (`touch <ready>; sleep 61` as `work.stages.spec.prompt: [{generate:
...}]`), with SIGINT sent to the whole process group, as a terminal does.
Exit code `-2`, a traceback ending in `time.sleep(delay)` and
`KeyboardInterrupt`, and afterwards both `/bin/sh -c touch ...; sleep 61` and
`sleep 61` were **still running**, orphaned.

**4. `tcw serve --no-open --port 0`**, SIGINT sent after the URL line was
read. Exit code `0`, standard output empty after the URL, standard error
`stopped`. No traceback: `tcw serve` already handles an interrupt while it
serves. It does not handle one that arrives before it starts serving (see
Problem).

## Problem

1. **No command handles an interrupt.** `main` (`tcw/cli.py:481-509`) catches
   only `BrokenPipeError`; `_dispatch` (`tcw/cli.py:594-639`) turns `TcwError`,
   `ValueError`, `MultipleMatch`, `yaml.YAMLError` and `OSError` into one line
   on standard error, but not `KeyboardInterrupt`, which is not an
   `Exception` at all and so escapes every handler. Python then prints its
   traceback and, since 3.8, ends the process by SIGINT. Argument parsing
   (`tcw/cli.py:483`) sits outside even the `try`. `tcw/exit.py` has no code
   for an interrupt.
2. **`tcw serve` treats Ctrl-C and SIGTERM as the same thing.** `serve`
   (`tcw/serve/server.py:431-456`) installs `_interrupt`
   (`tcw/serve/server.py:459-460`) for SIGTERM, which raises
   `KeyboardInterrupt`, and catches `KeyboardInterrupt` around
   `serve_forever` (`:453`), printing `stopped` and returning 0 for both. That
   was a deliberate choice of TCW-77 (commit `4f28b070`: "SIGTERM and Ctrl-C
   stop it with exit 0 and "stopped" on stderr"), and
   `tests/serve/test_process.py:115` (`test_stdout_is_the_url_alone_and_sigterm_exits_0`)
   pins it for SIGTERM. An interrupt during start-up, before `serve_forever`
   (unpacking the client, `packaged_client`, at `:434`, or `_cmd_serve`'s
   checks at `tcw/cli.py:418-429`), is not caught and prints a traceback.
3. **A `generate` hook outlives an interrupt.** `run_generate`
   (`tcw/work/generate.py:98`) starts the hook in a new session
   (`start_new_session=True`, `:111`), so a terminal's Ctrl-C, which goes to
   the terminal's foreground process group, never reaches it; and its wait
   loop (`:148-164`) kills the hook's process group only for the output cap
   or the time limit. An interrupt raised inside the loop leaves the hook,
   and anything it started, running (Reproduction 3).

**The sweep for the same defect.** Searched the whole of `tcw/` for
`KeyboardInterrupt`, `signal`, `subprocess` and `start_new_session`:

- `pre`/`post` hooks (`tcw/work/hooks.py:78`), git (`tcw/store/fs.py:183`,
  `tcw/store/project.py:203`, `tcw/migrate/plan.py:199`) run through
  `subprocess.run` in TCW's own process group, so a terminal's Ctrl-C reaches
  them directly, and `subprocess.run` kills its direct child when interrupted.
  Verified for a `pre` hook in Reproduction 2. Nothing to change.
- The file stores already clean up on any `BaseException`
  (`tcw/store/fs.py:977`, `tcw/work/fs_backend.py:371`,
  `tcw/object_folders.py:535`), so a write interrupted halfway leaves no
  temporary files (`tests/test_store_editor.py:556`). Nothing to change.
- `run_generate` is the only place that starts a process in its own session:
  item 3 above.

## Goals

1. Every `tcw` command stopped by Ctrl-C (SIGINT) prints exactly one line on
   standard error, `<command>: interrupted`, where `<command>` is the same
   prefix its error lines use (`tcw work advance`, `tcw serve`; `tcw` when the
   interrupt comes before the command line has been read), prints no
   traceback, and ends the process by SIGINT, as Python already does, so a
   shell reports exit status 130 and a script, `xargs` or `make` running it
   sees a command killed by Ctrl-C. Called inside another process (the test
   suite, the eval harness), `main` returns 130 instead and leaves the
   process alone.
2. `tcw serve` stopped by Ctrl-C closes its listening socket and removes the
   unpacked client (the work its `ExitStack` already does) and then behaves as
   in goal 1. Stopped by SIGTERM, it behaves as today: `stopped`, exit 0.
3. A `generate` hook running when `tcw` is interrupted is killed, with
   everything it started, before `tcw` exits.
4. Exit code 130 is documented wherever the exit codes are listed: `tcw
   --help`, `docs/guide/cli.md`, the capability record, and
   `skills/work/references/commands.md`.
5. A test sends a real SIGINT to a running `tcw` process and checks the line,
   the exit code and the absence of a traceback, and does not depend on
   timing.

## Non-goals

- Undoing what a command had done before the interrupt. The stores' own
  clean-up of a half-finished write is unchanged, and a multi-step operation
  stopped by Ctrl-C does not say how far it got (recorded as a known gap
  under S-8 in `docs/use-cases.md`).
- An interrupt that arrives while Python is still importing `tcw.cli`, before
  `main` runs. Nothing in TCW's code is running yet to catch it; the window
  is a fraction of a second.
- A second Ctrl-C pressed while the first is being handled (while
  `tcw serve` closes its socket, for example). It may still print a traceback.
- SIGINT sent to the `tcw` process alone, not to its process group (a program
  calling `kill -INT <pid>`). `tcw` still prints one line and ends by SIGINT, but a
  `pre` or `post` hook's own children are not killed for it, because those
  hooks share TCW's process group and killing that group would kill `tcw`. A
  terminal's Ctrl-C reaches them directly.
- SIGTERM, SIGHUP and other signals, for every command but `tcw serve`,
  which keeps its SIGTERM handling.
- Windows. Process groups and SIGINT here are the POSIX ones;
  `run_generate` already relies on `os.killpg`.

## Design

### 1. One handler, in `main`

`tcw/exit.py` gains `INTERRUPTED = 130`, with a comment: 128 plus the number
of SIGINT, the shell's convention for a command a signal stopped.

`main` (`tcw/cli.py:481`) catches `KeyboardInterrupt` around everything it
does, argument parsing included, prints `f"{command}: interrupted"` to
standard error, and returns `INTERRUPTED`. It must return rather than end the
process, because the test suite and the eval harness call `main` inside their
own process. `command` starts as `"tcw"` and
becomes `args._command` as soon as the command line has been read. The
existing `finally` that restores the current folder still runs, and
`_dispatch`'s `finally` still calls `layered.end_command()`. `SystemExit`
(from `--help` and usage errors) is untouched.

This is the one place every command passes through. No signal handler is
installed by `main`, so a caller that runs `main` inside its own process (the
test suite) keeps its own handlers.

**The process ends by SIGINT.** The console script changes from
`tcw = "tcw.cli:main"` (`pyproject.toml:15`) to `tcw = "tcw.cli:run"`, and
`python -m tcw.cli` (`tcw/cli.py:642`) calls `run` too. `run` calls `main`;
when `main` reports that it ended because of an interrupt (a flag `main`
sets, not the number 130 alone), `run` flushes standard output and standard
error, restores the default SIGINT handler and sends SIGINT to its own
process (`signal.signal(SIGINT, SIG_DFL); os.kill(os.getpid(), SIGINT)`),
which is what Python itself does after an unhandled `KeyboardInterrupt`.
Otherwise it exits with `main`'s code. A shell reports the death as status
130; a parent process in Python sees a return code of `-2`.

**Decision (revised, Q2): die by SIGINT, not a normal exit with 130.** A
shell running `tcw` in a loop stops the loop when a child dies of SIGINT and
carries on when the child exits 130 normally (tested by an advisor). `tcw`
already dies of SIGINT today, so a normal exit would change what loops,
`xargs` and `make` do on Ctrl-C. The first version of this spec chose a
normal exit and claimed an interactive loop stops either way; that claim was
wrong and is withdrawn.

**Decision: the line is `<command>: interrupted`, not the request's example
`tcw: interrupted`.** The request gives "interrupted" as an example; every
other one-line error already starts with the command's own words
(`tcw work advance: …`, the output contract in
`docs/capabilities/cli/rely-on-one-output-contract/description.md`), and the
same form keeps it greppable.

**Decision: nothing is printed to standard output.** Whatever the command
had already printed stays. Because a process killed by a signal does not
flush Python's buffers, `run` flushes standard output and standard error
before it sends itself SIGINT; a closed pipe at that point is ignored.

### 2. `tcw serve`: Ctrl-C and SIGTERM part ways

The SIGTERM handler raises a private `_Terminated(BaseException)` in place of
`KeyboardInterrupt`; `serve` catches `_Terminated` around `serve_forever`,
prints `stopped` and returns 0, exactly as today. `KeyboardInterrupt` is no
longer caught in `serve`: it leaves through the `with ExitStack()` block,
which closes the server (`httpd.server_close`, which also removes the
unpacked client through `TcwServer._stack`) and puts the old SIGTERM handler
back, and reaches `main`, which prints `tcw serve: interrupted`, and the
process ends by SIGINT like every other command. `_Terminated` derives from `BaseException` so that no `except Exception`
on the way out of `serve_forever` can swallow it.

**Decision (confirmed by both advisors, Q1): Ctrl-C on `tcw serve` now ends
as an interrupt (status 130 in a shell) with `tcw serve: interrupted`,
replacing `stopped` and exit 0.** This reverses half of TCW-77's choice. The
request names `tcw serve` explicitly among the commands that must end an
interrupt with exit 130, and it is the newer, explicit statement; one rule
for every command is simpler to document and to script against. SIGTERM, the
signal a process manager or `kill` sends to ask a server to stop, keeps
TCW-77's `stopped` and exit 0, so that a supervised server still ends
"successfully" and the existing SIGTERM test stands. If the requester prefers
Ctrl-C on `tcw serve` to keep exiting 0, the change is to catch
`KeyboardInterrupt` alongside `_Terminated` in `serve`; nothing else in this
design depends on it.

### 3. `run_generate` kills its hook on any interrupt

The wait loop in `run_generate` (`tcw/work/generate.py:148-164`) is wrapped
so that any `BaseException` raised while it waits kills the hook's process
group with the existing `_kill_group`, waits up to one second to collect the
killed hook (so no finished process is left behind for the system to clean
up), and is then raised again. The interrupt
still reaches `main` and becomes goal 1's line and exit code. The reader
threads are daemon threads and end with the process.

## Abstraction litmus test

No operation is added or changed. The change is to how the command-line
entry point, the local web server and the `generate` hook runner end when
interrupted; none of the twelve backend operations is touched, and nothing
reads or writes what a backend owns. It behaves identically with files and
with Jira: an interrupted Jira request simply never completes, as today.

## Use cases

Dimensions touched: how a command ends (exit codes) and partial failure.

- **UC-1 to UC-8**: not affected one by one. The handler is in `main`, which
  every command in every setup passes through; no store, project relation or
  scope is read differently.
- **S-2 Which agent harness**: the behavior lives in the `tcw` CLI, so Claude
  Code, Codex and Pi see the same line and exit code. No skill gains a
  requirement; `skills/work/references/commands.md` gains the 130 row.
- **S-3 Which backend keeps the work**: identical for files and Jira (see the
  litmus test).
- **S-6 Unattended and automated runs**: "exit codes are the interface for
  scripts: they must stay stable and mean one thing each." 130 is added with
  one meaning, "stopped by an interrupt"; no existing code changes meaning.
  The one changed outcome is Ctrl-C on `tcw serve` (0 to 130); a script that
  stops the server with SIGTERM sees no change.
- **S-8 Partial failure**: its requirement that a multi-step operation stopped
  partway says what was done is not met for an interrupt, before or after this
  change. Recorded under S-8's known gaps, as this change's Non-goals say.

Checklist run: no new setup found; S-8's gap is the only addition to
`docs/use-cases.md`.

## Acceptance criteria

1. With a `pre` hook on a stage that writes a file and then runs
   `exec sleep 60`, `tcw work advance <item>` started in its own process
   group and sent SIGINT to that group once the file exists: the process
   ends by SIGINT (a Python parent sees return code `-2`); standard output is empty; the last line of standard error is exactly
   `tcw work advance: interrupted`; standard error contains neither
   `Traceback` nor `KeyboardInterrupt`; the item is still at the stage it
   was at before the command.
2. `tcw serve --no-open --port 0`, sent SIGINT after it printed its URL:
   ends by SIGINT; standard output holds only the URL line; standard
   error is exactly `tcw serve: interrupted` followed by a newline. In
   process, `serve` whose `serve_forever` raises `KeyboardInterrupt` lets it
   out (it is not caught), prints nothing to standard error, and afterwards
   the port it listened on refuses a connection.
3. `tcw serve --no-open --port 0`, sent SIGTERM after it printed its URL:
   exits 0 with standard error exactly `stopped` (the existing test
   `test_stdout_is_the_url_alone_and_sigterm_exits_0`, unchanged).
4. With a `generate` prompt binding that writes its process number to a file
   and then runs `exec sleep 60`, `tcw work stage prompt <stage> <item>`
   started in its own process group and sent SIGINT to that group once the
   file is written: ends by SIGINT with `tcw work stage prompt: interrupted` as
   the last line of standard error, and within 10 seconds of `tcw` exiting no
   process with the written number exists.
5. In-process: `main([...])` with the command's work replaced by a function
   that raises `KeyboardInterrupt` returns 130, prints exactly
   `<command>: interrupted` to standard error, and leaves the current folder
   as it found it; with `build_parser` replaced by one that raises
   `KeyboardInterrupt`, `main` returns 130 and prints `tcw: interrupted`.
   `run`, with `main` replaced by one that reports an interrupt, sends SIGINT
   to its own process with the default handler restored; with `main`
   returning 130 without an interrupt, `run` exits 130 normally.
6. `tcw/exit.py` defines `INTERRUPTED = 130`; the exit-code tables in
   `docs/guide/cli.md`, `docs/capabilities/cli/rely-on-one-output-contract/description.md`
   and `skills/work/references/commands.md`, and the list at the end of
   `tcw --help`, each have a 130 row (`tests/test_cli_guide.py` fails until
   `docs/guide/cli.md` has it).
7. `docs/guide/web-viewer.md` says what Ctrl-C and SIGTERM each do to
   `tcw serve`.
8. The suite passes when run as CI runs it (bare `pytest`).

## Risks

- **The console command's entry point changes** (`tcw.cli:main` to
  `tcw.cli:run`). An editable install made before the change keeps calling
  `main` until it is reinstalled, and then a Ctrl-C ends with a normal exit
  130 rather than by SIGINT. A fresh install, which is what users get, has
  the new entry point.
- **The suite swallows a Ctrl-C.** A person pressing Ctrl-C while a test runs
  `main` in-process gets a 130 from `main` instead of pytest stopping at
  once; the test fails and pytest moves on. A second Ctrl-C stops pytest.
  Accepted: only the test suite calls `main` in-process.
- **Signal tests can be slow or hang under load.** The tests wait for an
  event (a file written by the hook, the URL line), never a fixed sleep, with
  generous deadlines, and always kill the child process group in a `finally`.
- **A SIGTERM handler raising inside `serve_forever`.** Unchanged in kind:
  the current handler already raises from inside it; only the class differs.

## Notes

### QA plan (to be posted with `tcw work comment`)

The run that wrote this spec could not post comments; the session that
commits and moves the item posts this text, unchanged, as the QA plan.

```
QA plan

One product change: an interrupted command ends with one line and, in a shell, exit status 130.

Environment: a terminal on macOS or Linux, any TCW project (files or Jira),
with this version of tcw installed.

1. A command interrupted while it waits. Run
   `sleep 30 | TCW_STDIN_TIMEOUT=60 tcw work new "QA check"` (a pipe that
   stays open, and tcw told to wait up to a minute for it) and press Ctrl-C.
   Expected: one line, `tcw work new: interrupted`, no Python traceback,
   `echo "${PIPESTATUS[1]}"` prints 130, and no item "QA check" was made.
2. A move interrupted while a hook runs. Bind a `pre` hook `sleep 30` to a
   stage, run `tcw work advance <item>` into it and press Ctrl-C. Expected:
   `tcw work advance: interrupted`, exit 130, no traceback, the item has not
   moved, and `ps` shows no `sleep 30` left behind.
3. The web viewer. Run `tcw serve`, wait for the URL, press Ctrl-C. Expected:
   `tcw serve: interrupted`, exit 130, and the page in the browser stops
   loading. Run it again and stop it with `kill <pid>` from another terminal.
   Expected: `stopped`, exit 0.
4. `tcw --help` lists 130 among the exit codes.

Not tested: an interrupt in the first fraction of a second, while tcw is still
starting up; pressing Ctrl-C twice; Windows.
```
