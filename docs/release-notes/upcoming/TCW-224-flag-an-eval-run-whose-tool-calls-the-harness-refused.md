## Fixes

- On Windows, `tcw` no longer stops with a `'charmap' codec can't encode`
  error when its output goes to a file, a pipe or `NUL` instead of the
  terminal. Characters such as `→`, `—` and `é` now come out whole there,
  and in Git Bash. Windows PowerShell 5.1 reads a program's output it
  captures (in a pipe, a redirect or a variable) in the console's code page,
  so there they still show garbled unless you first run
  `[Console]::OutputEncoding = [Text.Encoding]::UTF8`.
- On Windows, `tcw` now finds a repository under a folder whose name is not
  plain ASCII, such as a user folder `C:\Users\José`.
- A `pre` or `post` hook's output is now shown correctly on Windows when it
  is UTF-8. Output that is not valid text is shown with the bad bytes
  replaced: before, it stopped `tcw` on macOS and Linux, and was dropped on
  Windows.
- On Windows, a `generate` hook that runs past its time limit or prints more
  than its output limit is now stopped, with everything it started, and
  reported as it is on macOS and Linux, instead of crashing `tcw`.
