# Spec — On Windows, warn when hooks run in cmd because no sh was found, and test that a generate timeout ends what sh started

## Capability changes

None. No capability record describes which shell runs a hook. The
behavior is documented in `docs/guide/configuration.md` and the
`configure` skill's `references/work.md`, which this change updates.

## Problem

1. **The fallback to cmd is silent.**
   - `shell_args` (`tcw/work/hooks.py:82-89`) returns
     `([sh, "-c", command], False)` when `_windows_sh` (`hooks.py:61-79`)
     finds an `sh`. When it finds none, it returns `(command, True)`, which
     hands the command to cmd.exe, and says nothing.
   - Both callers use it: hooks (`run_bindings`, `hooks.py:146`) and
     `generate` (`_run`, `tcw/work/generate.py:242-243`).
   - A hook written for `sh` then means something else: `$TCW_SLUG` stays
     literal, and `;`, `'…'` and `exit N` do not mean what they mean in
     `sh`. A `pre` hook meant to fail can exit 0 and let the move through.
     TCW-233's request showed `printf 'x'; exit 3` exiting 0 under cmd.
   - The person sees only the hook misbehave, never why.
2. **The timeout kill through `sh` is untested on Windows.**
   - When a `generate` command goes over its time, `_kill_group`
     (`generate.py:84-109`) ends the process tree with `taskkill /F /T` on
     Windows.
   - The test that a grandchild started through the shell is gone afterwards,
     `test_a_grandchild_does_not_survive_the_timeout`
     (`tests/test_generate_hook.py:108-134`), is skipped on Windows. It probes
     with `os.kill(pid, 0)`, which terminates a process there, and `$$` under
     `sh` is an MSYS pid.
   - `test_a_grandchild_does_not_survive_the_kill_on_windows`
     (`test_generate_hook.py:185-213`) calls `_kill_group` on a Python child
     it started itself, not through `run_generate` and not through `sh.exe`.
   - A probe at spec time (run on this machine) shows the kill does work: a
     `generate` command run through `sh` started a Python that wrote its
     Windows pid and slept. After the 2-second timeout, `tasklist` no longer
     listed that pid. So this half adds a guard, not a fix.

## Goals

1. On Windows, when no `sh` is found, TCW prints a warning to standard error
   the first time a command falls back to cmd in a process. The warning says
   no `sh` was found, that cmd reads a command written for `sh` differently,
   and how to give TCW an `sh`.
2. The warning appears at most once per process, so `tcw serve` and a
   command running several hooks print it once.
3. A Windows test runs a `generate` command through `run_generate` and
   `sh.exe` whose child outlives the timeout. It asserts that the child, by
   its Windows pid, is gone once the timeout has ended the command.

## Non-goals

- Refusing to run a hook when there is no `sh`. That would break anyone
  whose hooks are written for cmd.
- A setting to turn the warning off. Such a user sees one line per command,
  and installing an `sh` removes it. A setting can be added if someone asks
  for one.
- Changing how the `sh` is found (TCW-233).
- macOS and Linux: there `shell_args` never falls back.

## Design

1. A new `_warn_no_sh()` in `tcw/work/hooks.py`, cached with
   `functools.lru_cache` like `_windows_sh`, so it runs once per process. It
   writes one line to standard error:

   `warning: no sh was found on PATH or beside git.exe, so hooks and generate commands run in cmd.exe, which reads a command written for sh differently; install Git for Windows, or put its sh on PATH`
2. `shell_args` calls it on Windows when `_windows_sh()` returns `None`,
   just before returning `(command, True)`.
3. Its cache is cleared wherever `_windows_sh`'s is, in tests.
4. The new test, in `tests/test_generate_hook.py`, runs only on Windows
   with an `sh` found (it is skipped without one, saying so). The command,
   run through `run_generate` with a 2-second timeout, is
   `"<python>" -c "<write os.getpid() to a marker; sleep 60>" & sleep 30`.
   The test asserts that `GenerateError` names the timeout and that the
   marker names a pid. It then polls `tasklist` for up to 10 seconds until
   the pid is gone, and fails if it is not. Afterwards, `taskkill` is run on
   the pid so that a failing run cleans up.

## Abstraction litmus test

No new operation. Which shell runs a command is a detail of the code that
runs hooks, the same for both backends.

## Use cases

- **S-12 Operating system:** the requirement on hooks running in `sh` gains
  "and a warning says so when cmd runs them". The `generate` timeout
  requirement names its Windows test.
- **S-6 Unattended runs:** the warning goes to standard error, where an
  unattended run's log keeps it; nothing waits for a person.
- **UC-1 to UC-8:** unaffected.

The checklist:

1. Where it looks: unchanged.
2. Whose things: none.
3. Across projects: no.
4. Backends: both run hooks through `shell_args`; the same for files and
   Jira.
5. Who: a line on standard error, for anyone.
6. Harness: the CLI prints it, so every harness sees it.
7. Halfway: no change.
8. A single project: nothing, except a Windows machine with no `sh`.
9. Older or newer TCW: no formats change.
10. Tests: the warning with a simulated Windows `PATH`, and the kill on
    real Windows with a real `sh.exe`.

## Acceptance criteria

1. With `sys.platform` set to `win32` and a `PATH` holding no `sh` and no
   `git`, two calls to `shell_args` print the warning exactly once to
   standard error, and both return `(command, True)`.
2. With an `sh` on `PATH`, `shell_args` prints nothing.
3. Off Windows, `shell_args` prints nothing.
4. On Windows with an `sh`, the new kill test passes. It goes red when
   `_kill_group`'s `taskkill` call is removed.
5. The configuration guide and the configure skill's `work.md` say that a
   warning is printed when cmd runs a hook.

## Risks

- **Noise for a deliberate cmd user:** one line per command. This is
  accepted, see Non-goals.
- **A flaky timing test:** the poll waits up to 10 seconds, as the existing
  Windows kill test does, rather than for a fixed time.
