## Fixes

- On Windows, `tcw` no longer stops with a `'charmap' codec can't encode`
  error when its output goes to a file or a pipe instead of the terminal.
  Characters such as `→`, `—` and `é` now come out whole there, and in Git
  Bash.
- On Windows, `tcw` now finds a repository under a folder whose name is not
  plain ASCII, such as a user folder `C:\Users\José`.
- A `pre` or `post` hook's output is now shown correctly on Windows when it
  is UTF-8. On any system, output that is not valid text no longer stops
  `tcw`.
- On Windows, a `generate` hook that runs past its time limit or prints more
  than its output limit is now stopped, with everything it started, and
  reported as it is on macOS and Linux, instead of crashing `tcw`.
