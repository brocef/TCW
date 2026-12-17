## Fixed

- A `generate` command's time limit is measured by the clock
  (`time.monotonic()` in `_run`, `tcw/work/generate.py`). It was counted in
  20 ms steps, each added whatever the wait took, and on Windows, whose timer
  ticks every 15.6 ms, each step took about 31 ms: a command was stopped
  about 1.55 times late, 4.7 s for a 3 s limit (TCW-242).
