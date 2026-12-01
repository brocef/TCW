## Added

- `tcw.exit.INTERRUPTED = 130`, and its row in `tcw --help`'s exit codes
  (`tcw.cli_help.EXIT_CODES`).
- `tcw.cli.run`, the console entry point (`pyproject.toml` now has
  `tcw = "tcw.cli:run"`; `python -m tcw.cli` calls it too). It calls `main`
  and, when `main` ended because of an interrupt (the module flag
  `tcw.cli._interrupted`), flushes both streams, restores the default SIGINT
  handler and sends SIGINT to its own process, so the process dies of SIGINT
  as it did before. An editable install must be reinstalled to pick up the new
  entry point.

## Fixed

- `tcw.cli.main` catches `KeyboardInterrupt` around argument parsing and
  dispatch, prints `<command>: interrupted` (`tcw: interrupted` before the
  command line is read) on stderr, and returns 130, instead of letting Python
  print a traceback. It never ends the process itself, so in-process callers
  (the suite, the eval harness) get 130 back.
- `tcw.work.generate.run_generate` kills the hook's process group when
  interrupted while it waits; before, a `generate` hook, which runs in its own
  session, outlived the interrupt.

## Changed

- `tcw serve` tells SIGTERM from Ctrl-C. SIGTERM raises the private
  `tcw.serve.server._Terminated` (a `BaseException`) and still ends with
  `stopped` and exit 0; Ctrl-C is no longer caught in `serve`, leaves through
  its `ExitStack` (closing the socket) and ends like every other command. Both
  used to end with `stopped` and exit 0.

## Internal

- `tests/test_interrupt.py` and `tests/serve/test_process.py` start the
  `tcw` they interrupt with SIGINT reset to its default, so the real-signal
  tests hold when the suite itself runs with SIGINT ignored, as a background
  job of a non-interactive shell does; before, those tests waited 60 seconds
  and failed there.
- `scripts/remote_session_setup.sh` reinstalls when the installed console
  commands differ from the ones `pyproject.toml` declares, not only when
  this checkout is not installed; an editable install made before `tcw`
  moved to `tcw.cli:run` would otherwise keep running `main`.
- `tcw --help`: the 130 row's second line is indented under its text.
