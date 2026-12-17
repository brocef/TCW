# Spec — On Windows, stop a generate: script when work.hooks.timeout runs out, not about half as late again

## Capability changes

None. `work.hooks.timeout` already says what it should; this makes `generate:`
scripts keep to it on Windows.

## Reproduction

Verified on Windows 11 against `fix/windows-442` (740a585b):

1. Call `tcw.work.generate._run("sleep 60", <folder>, os.environ, "", 3, 65536, <catch>)`,
   with `_kill_group` wrapped to record when it is called.
2. The kill starts **4.7 s** after the call, not 3 s.
3. Fifty `proc.wait(timeout=0.02)` calls on a sleeping child take **30.9 ms**
   each on average, not 20.

Through the CLI, a `generate: sh slow.sh` binding with `work.hooks.timeout: 3`
failed with "exceeded the 3s timeout" 15.8 s after `tcw work stage prompt spec`
started, against 3.1 s for a script that ends at once. Most of that was
measured while the full suite loaded the machine with ten workers, and load
makes each wait longer still.

## Problem

`_run` (`tcw/work/generate.py`, the wait loop after `writer.start()`) counts
time by steps, not by the clock:

```python
deadline = timeout
step = 0.02
waited = 0.0
while True:
    ...
    if waited >= deadline:
        killed_for = "timeout"
    ...
    try:
        proc.wait(timeout=step)
    except subprocess.TimeoutExpired:
        waited += step
```

Each pass adds `step` to `waited`, however long the pass took. On Windows,
`proc.wait(timeout=0.02)` waits at least one timer tick past its request (the
default tick is 15.6 ms), so one pass takes about 31 ms, and the
timeout is reached about 1.55 times late: the default 300 s becomes about
7.75 minutes. Time spent outside the wait (the other checks, a busy machine) is
never counted either, on any system. On macOS and Linux the wait lasts about
20 ms, so there the drift is small.

`pre` and `post` hooks are not affected: `tcw/work/hooks.py` passes
`timeout=timeout` to `subprocess.run`, which measures by the clock.

## Goals

- A `generate:` script that runs past `work.hooks.timeout` is stopped when that
  much time has passed by the clock, on every system, give or take one step.

## Non-goals

- The time the kill and the joins after it take (`_kill_group`, then up to 5 s
  per reader thread). Those come after the timeout, as now.
- Changing the step, the output cap, or how the kill works.
- `pre` and `post` hooks, which already measure by the clock.

## Design

Measure against `time.monotonic()`: take `started = time.monotonic()` before the
loop, and treat the timeout as reached when `time.monotonic() - started >=
timeout`. The loop otherwise stays as it is: it still waits `step` at a time, so
a script that exits is noticed at once, and the cap is still checked every pass.
`waited` and `deadline` go.

## Abstraction litmus test

No new operation, and no store operation changes. This is the
`generate:` runner's own timing, which is the same whatever store a project
uses.

## Use cases

- **S-12 (Windows):** a `generate:` script's timeout now means the same as on
  macOS and Linux. S-12's hooks requirement is extended to say the timeout is
  measured by the clock.
- **UC-1 to UC-5:** `generate:` runs the same way in every setup. Only the
  moment a hung script is stopped changes, and only on Windows by much. No
  setup's requirements or gaps change.

## Acceptance criteria

1. With each wait made slower than it asks for (a test wraps
   `subprocess.Popen.wait` to sleep 0.1 s before each short wait), a
   `generate:` command that never ends is stopped, with the timeout error,
   within 2 s of a 1 s timeout. Before the change it takes about 6 s. The test
   runs on every system.
2. The existing generate tests pass unchanged, the timeout, cap and grandchild
   tests included.
3. On Windows, a real `tcw work stage prompt` whose `generate:` script sleeps
   past a 3 s timeout fails with the timeout error; with `_run` called directly,
   the kill starts within 0.5 s of the timeout.
4. A changelog entry records the fix. The guide needs no change: it already
   says what now holds.

## Risks

- A clock-based deadline is the standard form, and `time.monotonic()` does not
  jump with wall-clock changes. Low risk.

## Notes

Found during TCW-237's QA, for 4.4.2.
