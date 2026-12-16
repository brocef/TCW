## Fixes

- On Windows, `tcw` no longer stops with a `'charmap' codec can't encode`
  error when its output goes to a file or a pipe instead of the terminal.
  Commands whose output holds a character such as `→` or `é`, among them
  `tcw work stage prompt`, now print it whole.
- On Windows, a `generate` hook that runs past its time limit or prints more
  than its output limit is now stopped and reported as it is on macOS and
  Linux, instead of crashing `tcw`.
