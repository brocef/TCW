## Fixed

- On Windows, a `pre` or `post` hook that runs past `work.hooks.timeout` is
  stopped at the limit, with everything it started (`run` in
  `tcw/process_tree.py`, used by `run_bindings`). `subprocess.run` killed only
  the hook's `sh` and then, on Windows only, waited for the output pipes to
  close, which they did only when what the hook started ended by itself: a
  hook that never ended hung the command for good. The macOS and Linux path
  is unchanged (TCW-243).
