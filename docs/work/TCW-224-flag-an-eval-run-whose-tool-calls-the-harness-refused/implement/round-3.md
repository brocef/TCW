# Implement round 3

This round answers review round 2, which rejected the change. As before, the
work was done by hand on Windows 11, in a worktree with its own virtual
environment, on `fix/TCW-224-windows`, at `abc57986`. The `tcw` built from
it did not drive the lifecycle.

## Review round 2's findings

1. **`_write_utf8` dropped each stream's error handler (medium).** It
   now calls `reconfigure(encoding="utf-8", errors=stream.errors)`. It
   also leaves a terminal alone: the fix exists for a pipe or a file, and a
   terminal already gets what its locale expects. That answers the
   reviewer's note that the change re-encoded a non-UTF-8 POSIX terminal.
   - New tests in `tests/test_output_encoding.py`:
     - `test_each_stream_keeps_its_error_handler` uses cp1252 streams with
       `surrogateescape` and `backslashreplace`. A lone surrogate written
       after the call comes out as `\udc80`.
     - `test_a_terminal_is_left_in_its_own_encoding`.
   - Mutation-checked: dropping `errors=` turns the first red, and
     dropping the terminal check turns the second red.
   - The reviewer's live case now gives `0 errors, 1 warning`, exit 0, as
     on `main`: a project with a `docs/work/bad\udc80name` folder, with
     `tcw validate` piped.
2. **Criterion 9 (records).** A note in the spec, after the one found at
   plan, records why `evals/run_evals.py` differs from `b701928d`:
   TCW-223's merge, and this branch's UTF-8 edits, made at the user's
   request. It also records how to judge the criterion now.
   `git diff origin/fix/TCW-223 -- evals/run_evals.py` replaces 10 lines,
   each only gaining `encoding="utf-8"` (checked).
3. **`docs/development/use-cases.md` S-12 (documentation).**
   - New requirements:
     - redirected output is in UTF-8, and a terminal is left alone;
     - git's and a hook's output is read as UTF-8;
     - a `generate` hook over its limit is ended with everything it
       started, by `taskkill /T` on Windows.
   - The known gaps now name:
     - a non-UTF-8 POSIX terminal;
     - `tcw project provision` failing on Windows (`os.O_DIRECTORY`);
     - TCW-207, with the scale of the Windows suite failures.
   - The old gap, "non-ASCII prints wrongly", is gone: the garbling the
     reviewer showed was Git Bash, whose terminal reaches `tcw` as a pipe.
4. **Wording (low).**
   - The changelog no longer says the stdout change is "on Windows" only,
     or that `PYTHONIOENCODING` behaves as before; it says what is
     overridden and when.
   - This round corrects round 2's claim that a title with `é` crashed
     `tcw`. Only characters outside cp1252, such as `→`, crashed it;
     `é` and `—` came out garbled in Git Bash.
   - `main` has 12 serve failures, not 13.
5. **No test of the whole-tree kill (low).** New test
   `test_a_grandchild_does_not_survive_the_kill_on_windows`, which runs on
   Windows only. A Python child starts a grandchild; after `_kill_group`,
   `tasklist` must stop listing the grandchild within 10 s.
   Mutation-checked: without `/T` it fails with
   `grandchild … outlived the kill of its parent`. `taskkill` is now
   called by its full path, under `%SystemRoot%\System32`.
6. **Three un-encoded writes in `evals/seed_fixture.py` (low).** Found
   this time with the AST, not by line, and fixed. No `read_text`,
   `write_text` or text-mode `open` in `evals/` lacks an encoding.
7. **Info points, taken up.**
   - **Git's output decoded in the locale.** All eight git calls in `tcw/`
     named no encoding (`tcw/store/fs.py` ×7, `tcw/store/project.py`,
     `tcw/provision.py`, `tcw/migrate/plan.py`, which also sends paths to
     git), so on Windows a checkout under `José → café` came back from
     `git_root` as `JosÃ© â†' cafÃ©`. Seen red in the new
     `tests/test_child_output_encoding.py`. They now name
     `encoding="utf-8"`, git's encoding, strict as they already were on
     macOS and Linux.
   - **A `pre`/`post` hook's output** (`tcw/work/hooks.py`) is read as
     UTF-8 with `errors="replace"`, as `generate` hooks already are.
     Output that is not valid UTF-8 used to stop `tcw` with a decoding
     error on every platform. Two new tests cover a UTF-8 `→` passed on
     whole, and `\xff` replaced rather than fatal. Both are red without
     the change.
   - **Test children that call `main()`**
     (`tests/work/test_cli_installed.py`, `tests/test_stdin_windows.py`)
     now call `_write_utf8()` first, as `run()` does.
   - **Not taken up:**
     - `os.O_DIRECTORY` in `fetch_project`. It needs Windows-specific
       handling of directory handles; recorded as an S-12 gap.
     - The serve handler's missing socket timeout, which is older than this
       change.

## Checks

- **Full suite, bare `pytest -n 10`**, Windows 11, Python 3.12:
  `669 failed, 9210 passed, 167 skipped`, no errors.
  - Its failure list is identical to round 2's.
  - Against `main` (`edba3ef0`): no test fails here that passes there,
    apart from the 79 in the two files `main` cannot load on Windows. 90 of
    `main`'s failures and errors pass here.
- **Touched files**, all passing except failures `main` has:
  - `tests/test_output_encoding.py` (6);
  - `tests/test_child_output_encoding.py` (4);
  - `tests/test_generate_hook.py`: 7 failures, as on `main`, from POSIX
    shell commands;
  - `tests/test_subprocess_stdin.py`;
  - `tests/work/test_cli_installed.py`: `test_paths`, as on `main`;
  - `tests/test_stdin_windows.py`.
- Prettier 3.10.2 `--check` on the changed Markdown.

## Documentation

- **Changelog entry, `## Fixed`:**
  - output encoding, reworded;
  - the hook kill, now with `taskkill` by full path;
  - new: git's output read as UTF-8;
  - new: a `pre`/`post` hook's output read as UTF-8.
- **Changelog entry, `## Internal`:** gains the tests' decoding.
- **Release note:** the four fixes a user sees.
- **`docs/development/use-cases.md` S-12:** as in finding 3.
- No other entry fires.
