# Implement round 1

By hand on `fix/windows-442`, while TCW's own code is being changed.

## What was done

1. **Tests first** (`tests/test_hooks_shell.py`):
   - `test_a_hook_over_its_timeout_is_stopped_at_the_timeout` runs on every
     system. Before the fix it was red on Windows: "returned 30.0s after a 1s
     timeout".
   - `test_a_hook_over_its_timeout_leaves_nothing_it_started_running` runs on
     Windows. Before the fix it was red: "returned 30.1s after a 3s timeout".
2. **`tcw/process_tree.py`:** `contain`, `end`, `release` and `run`, as the
   spec says, shared with TCW-237 round 2.
3. **`run_bindings`** calls `process_tree.run` with the same arguments as
   before, less `capture_output`. Off Windows, `run` is exactly
   `subprocess.run(args, capture_output=True, timeout=timeout, **popen_args)`.
   Both tests pass.
4. **Mutation checks:** making `contain` a no-op, and leaving
   `TerminateJobObject` out of `end`, each turned the Windows test red
   ("returned 8.1s after a 3s timeout"). The first test stays green under
   both, since `taskkill /T` reaches a `sleep` that `sh` exec'd directly; it
   guards the move off `subprocess.run`, which it showed red before.
5. **By hand,** with the branch's `tcw.exe`: `tcw work advance` with a `pre`
   hook that starts `sleep 120` and waits, and `work.hooks.timeout: 3`.
   - It refused with exit 3 after 3.4 s: "spec pre hook `sh hang.sh` exceeded
     the 3s timeout".
   - The hook's `sleep` was no longer running.
6. **Docs:** a changelog entry and a release-note entry; a new S-12 line.

## Tests

Run just now, on Windows 11, at 5d82b622: `pytest -n 10 -q -p no:cacheprovider` gave **10033 passed, 196 skipped, 0 failed**. The run before it, at 89022a69, failed `tests/test_subprocess_stdin.py` twice; TCW-243 round 1 says why and how that was fixed. Not run on macOS or Linux: the Mac session is paused. The POSIX paths changed only in `generate._run`'s clock (TCW-242), which its new test covers on every system.

## What the plan or spec got wrong

Nothing.

## Records changed

None.

## Rejections answered

None; this is the first round.

## Autonomous decisions

- **Windows only.** On macOS and Linux a timed-out hook already returns at the
  limit, though what a script started can outlive it there. Changing that
  would put the hook in its own session, which changes how Ctrl-C reaches it.
  That is not a Windows bug, so the POSIX path is left exactly as it was.
- **No kill-on-close limit on the job.** With one, a hook that starts a
  long-lived program on purpose and returns in time would have that program
  ended when `tcw` closed the handle. On macOS and Linux such a program
  survives.
