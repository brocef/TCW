## Improvements

- On Windows without Git for Windows, or with its `sh` where TCW cannot
  find it, TCW now prints a warning when it runs your hooks in cmd.exe
  instead of `sh`. A hook written for `sh` can behave differently in cmd,
  and before, nothing said so.

## Fixes

- On Windows, a `generate:` script that runs past `work.hooks.timeout` is
  ended with every program it started. Before, a program the script ran
  through `sh`, such as `sleep`, kept running after the timeout.
