## Fixed

- `tcw/cli.py`, on Windows: `run()` now reconfigures standard output and
  standard error to UTF-8 (`_write_utf8`) before running a command. When
  either was redirected to a file or a pipe, Python wrote it in the locale's
  code page (cp1252), so any command whose output held a character outside
  it, such as `tcw work stage prompt <stage>` (its `→`) or `tcw work show`
  of an item titled with one, stopped with a `'charmap' codec can't encode`
  error and wrote nothing. A stream already in UTF-8 is left alone, so
  `PYTHONIOENCODING` and UTF-8 mode behave as before. Tested by
  `tests/test_output_encoding.py`, which runs `tcw` under a cp1252 and an
  ASCII output encoding.
- `tcw/work/generate.py`, on Windows: a `generate` hook that ran past
  `work.hooks.timeout` or over `work.hooks.output_cap` crashed `tcw` with an
  `AttributeError` traceback, since `os.killpg` does not exist there. Where
  there are no process groups, `_kill_group` now ends the hook's process
  tree with `taskkill /F /T` and then kills the hook itself, so the timeout
  or cap is reported as on macOS and Linux.
- `tcw/serve/server.py`: a write refused before its body was read (its
  `Host` or `Origin`, or its content type) now has the body read and dropped
  before the refusal is sent (`_drop_unread_body`, bounded at twice
  `MAX_BODY_BYTES` like the 413). The server closed the socket with the body
  unread, or still arriving, which resets the connection; on Windows the
  client lost the refusal to `ConnectionAbortedError`, which made
  `tests/serve/test_security.py::test_a_write_that_is_not_json_is_refused_and_creates_nothing`
  fail now and then.

## Internal

- The eval grader (`evals/grade.py`) reports every tool call Claude Code
  refused in a run: `refused_calls(events)` reads each `permission_denied`
  system event with its tool, who made the call (`subagent` or
  `main session`), the refusal's text and the call's input. Each run's
  report and `grading.json` carry the list as `refused_calls`; the printed
  grade ends a run's summary line with ` REFUSED <n>` and lists each call
  under it. Refused calls never change a verdict or the exit status.
  Re-grading an existing run folder shows its refusals; the runner and
  `timing.json` are unchanged.
- The eval harness (`evals/grade.py`, `evals/seed_fixture.py`,
  `evals/run_evals.py`) reads and writes its files as UTF-8 rather than in
  the locale's encoding, so a fixture seeded on Windows no longer fails its
  own `tcw work advance` (`review has no usable verdict`). Tests that could
  not load or run on Windows were mended: `os.geteuid` is looked up only
  where it exists, the gitconfig in `test_eval_files_changed.py` names its
  ignore file with forward slashes, and three tests that need what Windows
  lacks (a carriage return in a file name, a `tcw` script naming its Python)
  skip there.
