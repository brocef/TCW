## Fixed

- `tcw/stdin.py`, on Windows: standard input is no longer polled with
  `select`, which there accepts only network sockets and raised at once on
  every pipe and file, so `tcw work new`, `tcw work comment`, `tcw taxonomy
  add` and `tcw capabilities add` dropped piped or redirected text behind a
  false "no piped input after Ns" warning (GitHub #89). On Windows a regular
  file is now read to its end; a pipe is polled with `PeekNamedPipe` through
  `ctypes` (explicit `argtypes`, `use_last_error=True`), keeping the gap bound
  and the three endings, where only `ERROR_BROKEN_PIPE` (109) is the end and
  `ERROR_PIPE_LISTENING` (536) is "nothing waiting yet"; a character device
  that is not a terminal, such as `NUL`, is not read; standard input is set to
  binary mode with `msvcrt.setmode` first. macOS and Linux keep the `select`
  loop for every kind of input. The Windows path is tested by simulation
  (`tests/stdin_windows_sim.py`, `tests/test_stdin_windows.py`); its tests
  against the real `PeekNamedPipe` run only on Windows.

## Changed

- `tcw/stdin.py`, on every platform: a failure to poll or read standard input
  now raises the new `StdinUnreadable` (a `ValueError`: exit 1, nothing
  created), naming the error and saying to run with `< /dev/null` when no
  text is meant, instead of warning "no piped input after Ns" and going on.
  If some bytes had already arrived, it raises `StdinTruncated` ("could not be
  read after N byte(s)"). The two tests that expected `""` for a closed or
  unpollable descriptor now expect `StdinUnreadable`.
