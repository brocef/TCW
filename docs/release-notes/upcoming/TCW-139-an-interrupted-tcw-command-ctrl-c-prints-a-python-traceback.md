## Fixes

- Pressing Ctrl-C during any `tcw` command now prints one line, such as
  `tcw work advance: interrupted`, instead of a Python traceback. The command
  still ends the way an interrupted program normally does, so your shell
  shows exit status 130 and a shell loop, `xargs` or `make` running `tcw`
  stops as before.
- A script that a stage runs to generate its prompt is now stopped too when
  you press Ctrl-C; before, it kept running after `tcw` had exited.

## Changes

- Ctrl-C on `tcw serve` now prints `tcw serve: interrupted` and ends as an
  interrupted command (status 130 in a shell), where it used to print
  `stopped` and exit 0. Stopping it with SIGTERM (`kill <pid>`, or a process
  manager) still prints `stopped` and exits 0.
