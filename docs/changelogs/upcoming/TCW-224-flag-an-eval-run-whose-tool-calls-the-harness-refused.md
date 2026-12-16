## Fixed

- `tcw/cli.py`: `run()` now reconfigures standard output and standard error
  to UTF-8 (`_write_utf8`) when they go to a pipe or a file, keeping each
  stream's error handler. On Windows such a stream was in the system's code
  page (cp1252), so a command whose output held a character outside it,
  such as `tcw work stage prompt <stage>` (its `→`), stopped with a
  `'charmap' codec can't encode` error and wrote nothing, and Git Bash, whose
  terminal reaches `tcw` as a pipe, showed `—` and `é` garbled. The same
  holds anywhere a redirected stream is not UTF-8, including a
  `PYTHONIOENCODING` naming another encoding, which is now overridden for a
  pipe or a file. A terminal, and a stream already in UTF-8, are left alone;
  on Windows a terminal is a console (`_is_terminal`, by `GetConsoleMode`),
  since `isatty()` is true there for the null device as well, which must be
  changed too. Tested by `tests/test_output_encoding.py`.
- `tcw/work/generate.py`, on Windows: a `generate` hook that ran past
  `work.hooks.timeout` or over `work.hooks.output_cap` crashed `tcw` with an
  `AttributeError` traceback, since `os.killpg` does not exist there. Where
  there are no process groups, `_kill_group` now ends the hook's process
  tree with `taskkill /F /T` (by its full path) and then kills the hook
  itself, so the timeout or cap is reported as on macOS and Linux.
- `tcw/store/fs.py`, `tcw/store/project.py`, `tcw/provision.py`,
  `tcw/migrate/plan.py`: git's output is read, and paths sent to it are
  written, as UTF-8. On Windows both were in the system's code page, so
  `git rev-parse --show-toplevel` under a folder whose name is not ASCII
  (such as `C:\Users\José`) gave back a folder that does not exist. Output
  that is only shown or tested for a value (a clone's and checkout's
  messages, `core.sshCommand`) has a byte that is not UTF-8 replaced, so a
  user's own `core.sshCommand` saved in a code page is still found and
  kept. `_ask_git` in `tcw/migrate/plan.py` decodes git's bytes itself: a
  path that is not UTF-8 is refused by name, where before it raised a
  decoding error on macOS and Linux and left the answer `None` on Windows.
  Tested by `tests/test_child_output_encoding.py`.
- `tcw/work/hooks.py`: a `pre` or `post` hook's output is read as UTF-8,
  with any byte that is not valid UTF-8 replaced, before it is passed on to
  standard error. On Windows a hook's UTF-8 output was garbled, and output
  the code page could not decode was dropped, with a decoding traceback
  from `subprocess`'s reader thread; on macOS and Linux,
  output that was not valid UTF-8 stopped `tcw` with a decoding error.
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
- Every subprocess call in `tests/` and `evals/` that reads text names
  `encoding="utf-8"` (112 calls), so a test reads `tcw`'s output as `tcw`
  writes it; test children that call `tcw.cli.main` directly call
  `_write_utf8` first, as `run()` does.
