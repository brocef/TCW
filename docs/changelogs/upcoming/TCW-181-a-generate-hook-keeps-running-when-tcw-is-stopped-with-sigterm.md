## Fixed

- `tcw.work.generate.run_generate` catches SIGTERM while a `generate` hook
  runs: it kills the hook's process group, puts the previous SIGTERM handler
  back and sends SIGTERM to its own process again, so the `tcw` command still
  dies by SIGTERM (return code -15, status 143 in a shell, nothing printed),
  and a program calling it in-process gets its own handler run instead (if
  that handler returns, `run_generate` raises `GenerateError`). The handler
  is installed before `Popen` and only records a signal until the hook's
  process is in hand, so a SIGTERM while the hook starts is not lost. It is
  installed only in the main thread, and not when SIGTERM is ignored or its
  handler was set by C code. Before, a SIGTERM ended `tcw` at once and left
  the hook running with nothing enforcing its time limit.
- The kill of the hook's process group on Ctrl-C (TCW-139) now covers the
  joins of the output reader threads and the final collection of the hook,
  not only the wait loop. A Ctrl-C after the hook's shell had exited, while a
  process it started still held its output pipe open, used to leave that
  process running.

## Internal

- `tests/test_interrupt.py`: `_default_sigint` became `_default_signals`
  (resets SIGTERM as well as SIGINT in the child); `_interrupted` is now a
  call of the general `_signalled` (any signal, to the process or its group,
  with an optional extra condition to wait for); new helpers `_is_gone`,
  `_assert_gone` and `_kill_leftover`.
- New `tests/work/test_generate_sigterm.py`: in-process tests that send
  SIGTERM to the test process itself, each behind its own handler.
- Review fix: a SIGTERM arriving as `run_generate` puts the previous handler
  back is handed on to that handler, and the handler is restored, instead of
  being absorbed with `run_generate`'s own handler left installed for good.
  The kill region in `_run` now starts right after `Popen`, so a Ctrl-C while
  its buffers are made cannot lose the hook. A SIGTERM recorded before the
  hook could start is handed back and the "could not be started" error goes
  on.
- Adversarial review fix: `run_generate` builds its error before installing
  the handler, and `_SigtermCatch.install` marks itself installed before the
  swap, so a Ctrl-C during the swap cannot leave the handler in place.
