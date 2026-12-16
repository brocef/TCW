# Implement round 4

This round answers review round 3, which rejected the change. As before, the
work was done by hand on Windows 11, in a worktree with its own virtual
environment, on `fix/TCW-224-windows`.

## Review round 3's findings

1. **M1 (medium): output sent to `NUL` crashed on Windows.**
   - **The cause.** Round 3 left a terminal alone by asking `isatty()`, and
     on Windows that is true for every character device, `NUL` included.
   - **The fix.** `_is_terminal(stream)` in `tcw/cli.py`:
     - on Windows, a stream is a terminal only if its handle is a console
       (`GetConsoleMode` accepts it);
     - elsewhere it uses `os.isatty`.
   - **New tests** in `tests/test_output_encoding.py`:
     - `test_output_sent_to_the_null_device_does_not_stop_the_command`:
       `tcw work show` of a title with `→`, with stdout sent to
       `os.devnull` and `PYTHONIOENCODING=cp1252`;
     - `test_the_null_device_is_not_a_terminal`;
     - `test_a_windows_console_is_a_terminal` (Windows only): a child
       started with `CREATE_NEW_CONSOLE` finds its own stdout a terminal
       and `NUL` not one.
   - **Seen red first.** The first two failed with round 3's check, and the
     first for the right reason:
     `'charmap' codec can't encode character '\u2192'`.
   - **Mutation-checked.** Using `os.isatty` on Windows too turns all three
     red.
   - The test that a terminal is left in its own encoding now marks its
     stream as a terminal through `_is_terminal`.
2. **L1 (low): PowerShell 5.1.**
   - **Checked here.** With `[Console]::OutputEncoding` at code page 437,
     `tcw work stage prompt implement | Out-String` holds `ΓåÆ` and no `→`.
     Set to UTF-8, it holds `→`.
   - **Documented.** The release note tells PowerShell users to set it, and
     S-12 lists it as a known gap.
3. **L2 (low): the hook wording.** The changelog and the release note now say:
   - before, on Windows, output the code page could not decode was dropped;
   - on macOS and Linux, output that was not UTF-8 stopped `tcw`.
4. **L3 (low): S-12.**
   - It now says output to a pipe, a file or the null device is UTF-8.
   - It says that a terminal on Windows means a console.
5. **Wording.** Round 3 said "all eight git calls" and then listed ten. Ten
   was right.
6. **Info: strict git decoding.**
   - **`_ask_git` in `tcw/migrate/plan.py`.**
     - It sends paths encoded as UTF-8 and decodes git's bytes itself:
       stdout strictly, stderr with replacement.
     - Under `text=True` on Windows, a decoding failure is swallowed in
       `subprocess`'s reader thread and leaves the output `None`. That made
       the failure path raise `AttributeError`.
     - A path that is not UTF-8 is now refused by name. The message names
       no tool, as `tests/test_static_guards.py` requires.
     - New tests in `tests/test_child_output_encoding.py`:
       - a `→`/`é` path is sent to `git check-ignore` and read back whole;
         it goes red when the paths are encoded as cp1252;
       - git's own reason is named on failure.
   - **Git calls whose output is only shown are decoded with
     `errors="replace"`:**
     - `core.sshCommand`;
     - the clone in `_clone_into`;
     - the clone in `fetch_project`.
   - The path-carrying calls stay strict.

## Checks

- **Full suite, bare `pytest -n 10`**, Windows 11:
  `670 failed, 9214 passed, 167 skipped`. Against round 3, one test changed
  state: the static guard named above, now fixed. The files it touches then
  passed: `26 passed`.
  - Against `main` (`edba3ef0`), no test fails here that passes there, apart
    from the 79 in the two files `main` cannot load on Windows.
- `tcw validate`: `0 errors, 0 warnings, 0 unresolved`. Prettier passes on
  the changed Markdown.

## Documentation

- **Changelog entry:**
  - `_is_terminal`;
  - the replaced bytes in diagnostic git output;
  - `_ask_git`;
  - the hook wording.
- **Release note:** `NUL`, and PowerShell 5.1's setting.
- **S-12:** as in L1 and L3.
- No other entry fires.

## Afterwards

During this round, the user asked that every remaining Windows-specific bug
be fixed, all to ship together in 4.4.1. That work is not part of this item;
it goes under items of its own.
