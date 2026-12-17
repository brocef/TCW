# Spec — On Windows, stop a pre or post hook when work.hooks.timeout runs out, rather than waiting for it to finish

## Capability changes

None. `work.hooks.timeout` already says a hook that runs too long is
stopped; this makes it so on Windows.

## Reproduction

Verified on Windows 11 with Git for Windows, against `fix/windows-442`
(740a585b), calling `run_bindings` with a 2 s timeout:

- a `sleep 15` hook returned after 15.0 s, with "exceeded the 2s timeout";
- an `sh slow.sh` hook, whose script runs `sleep 15`, returned after 15.1 s.

On macOS and Linux both return after 2 s. A hook that never ends would hang
`tcw work advance` for good.

## Problem

`run_bindings` (`tcw/work/hooks.py`) runs each hook with
`subprocess.run(..., timeout=timeout)`. On `TimeoutExpired`, CPython's
`subprocess.run` calls `process.kill()`, which ends only the direct child,
the `sh` that `shell_args` starts. Then, on Windows only, it calls
`process.communicate()` to collect the output, which waits for the output
pipes to close. They close only when every process holding them has ended,
and the `sleep` that Git's `sh` started holds them. On POSIX it calls
`process.wait()` instead, which returns once the `sh` is dead.

Killing the tree with `taskkill /T` would not be enough: an MSYS program
started by Git's `sh` from a script has a parent id that names a process that
has exited (TCW-237's QA), so `taskkill /T` never reaches it.

## Goals

- On Windows, a `pre` or `post` hook that runs past `work.hooks.timeout` is
  ended at the limit, with everything it started, and the move fails with the
  timeout message.

## Non-goals

- macOS and Linux. Their path stays `subprocess.run` with the same arguments.
  A process a timed-out hook's script started can outlive it there, as now.
  That is a separate matter, not specific to Windows.
- The timeout's value, or how a failure is reported.

## Design

A new module, `tcw/process_tree.py`, shared with TCW-237's `generate:` fix:

- `contain(proc)`: on Windows, put the process in a new Job Object (via
  `ctypes`: `CreateJobObjectW`, `OpenProcess`, `AssignProcessToJobObject`).
  Every process it starts afterwards joins the job, whatever its parent id
  says. If Windows refuses, nothing is kept.
- `end(proc)`: end the job (`TerminateJobObject`), then `taskkill /F /T` for
  anything outside it, then `proc.kill()`.
- `release(proc)`: close the job's handle once the process is collected. The
  job has no kill-on-close limit, so a hook that leaves something running on
  purpose, and returns in time, is not affected.
- `run(args, *, timeout, **popen_args)`: off Windows, exactly
  `subprocess.run(args, capture_output=True, timeout=timeout, **popen_args)`.
  On Windows: `Popen` with both pipes, `contain`, `communicate(timeout)`. On a
  timeout it calls `end`, then collects what is left of the output for at most
  5 s, and re-raises `TimeoutExpired`. On any other exception (Ctrl-C) it
  calls `end` and re-raises. It always calls `release`.

`run_bindings` calls `process_tree.run` where it called `subprocess.run`, with
the same arguments, less `capture_output`.

A process the hook starts before `contain` returns is outside the job. Git's
`sh` takes far longer than that to start anything, and `end` still runs
`taskkill /T` for such a process.

## Abstraction litmus test

No store operation is added or changed. This is how the CLI runs a hook
command, which is the same whatever store a project uses.

## Use cases

- **S-12 (Windows):** the hooks requirement gains a line: a hook over its time
  limit is stopped at the limit on Windows too.
- **UC-1 to UC-5:** hooks run the same way in every setup; only a timed-out
  hook on Windows changes. No setup's requirements or gaps change.

## Acceptance criteria

1. A `sleep 30` hook with a 1 s timeout makes `run_bindings` return the timeout
   failure within 6 s, on every system
   (`test_a_hook_over_its_timeout_is_stopped_at_the_timeout`). On Windows it
   took 30 s before.
2. On Windows, a hook whose script starts an MSYS `sleep` and waits for it makes
   `run_bindings` return the timeout failure within 8 s of a 3 s timeout, and
   that `sleep` is no longer running
   (`test_a_hook_over_its_timeout_leaves_nothing_it_started_running`).
3. On Windows, a real `tcw work advance` with a hung `pre` hook and a 3 s
   timeout refuses the move with the timeout message within a few seconds of
   the limit.
4. Off Windows, `run_bindings` calls `subprocess.run` with the same arguments
   as before.
5. Changelog and release-note entries record the fix; S-12 is updated.

## Risks

- `ctypes` calls into `kernel32`. A failure in any of them leaves the process
  without a job, which is the behaviour of `taskkill /T` alone.
- A Job Object inside one `tcw` already runs in (a CI runner, a terminal) is a
  nested job, supported since Windows 8.

## Notes

Found during TCW-237's QA, for 4.4.2.
