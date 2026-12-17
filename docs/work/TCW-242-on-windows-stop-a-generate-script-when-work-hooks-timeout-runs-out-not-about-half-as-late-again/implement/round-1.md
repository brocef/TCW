# Implement round 1

By hand on `fix/windows-442`, while TCW's own code is being changed.

## What was done

1. **Test first:** `test_the_timeout_is_measured_by_the_clock`
   (`tests/test_generate_hook.py`). It wraps `subprocess.Popen.wait` so that a
   wait under 0.5 s first sleeps 0.1 s, and runs `sleep 30` with a 1 s timeout.
   Before the fix it was red on Windows: "stopped 6.3s after a 1s timeout".
2. **Fix:** `_run` (`tcw/work/generate.py`) takes `started = time.monotonic()`
   before the wait loop and stops at `time.monotonic() - started >= timeout`.
   `waited` and `deadline` are gone, and the comment says why. The test now
   passes.
3. **By hand on Windows,** calling `_run` directly with a 3 s timeout: the kill
   started at 3.0 s, where it had started at 4.7 s.
   - Through the CLI the run still took 13.6 s. That came from TCW-237's QA
     finding (an MSYS `sleep` holding the pipes), not from the clock; after
     TCW-237 round 2 it takes 3.6 s.
4. **Docs:** a changelog entry and a release-note entry; S-12's `generate`
   requirement says the limit is measured by the clock.

## Tests

Run just now, on Windows 11, at 5d82b622: `pytest -n 10 -q -p no:cacheprovider` gave **10033 passed, 196 skipped, 0 failed**. The run before it, at 89022a69, failed `tests/test_subprocess_stdin.py` twice; TCW-243 round 1 says why and how that was fixed. Not run on macOS or Linux: the Mac session is paused. The POSIX paths changed only in `generate._run`'s clock (TCW-242), which its new test covers on every system.

## What the plan or spec got wrong

Nothing. The plan's hand check named only the direct call; the CLI check added
TCW-237's finding.

## Records changed

None.

## Rejections answered

None; this is the first round.

## Autonomous decisions

- **Filing and fixing on this branch.** Found during TCW-237's QA. Brian's
  standing instruction is to fix pre-existing issues when found, in any branch
  that will be merged soon. The fix is three lines in the file TCW-237 already
  changes.
- **The test's shape.** It slows the wait rather than measuring Windows'
  ticks, so it fails the old code on every system, and its outcome does not
  depend on the machine's timer.
