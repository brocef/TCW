# Plan — On Windows, make migrate's advice for putting a file back work in PowerShell, and with a % in the path

All changes are in `tcw/migrate/execute.py` and
`tests/migrate/test_stale_progress_advice.py`. Each step leaves the suite
passing.

## Steps

1. **Pin the POSIX command, before any change.**
   - **Adds** `test_off_windows_the_command_is_unchanged`. With `os.name`
     patched to `posix` and `sys.executable` to `/usr/bin/python3`,
     `_write_back("docs/a b.md", "C", ".tcw/r.yaml")` equals the exact
     string today's code gives. The string is captured by running today's
     code, and written into the test.
   - **Done when:** it passes on today's code (criterion 4).
2. **Shell round-trip tests, red first.**
   - **Adds** `test_command_prompt_passes_every_argument_unchanged` and
     `test_powershell_passes_every_argument_unchanged`, both Windows-only.
     Each is parametrized over the arguments in spec criterion 2, including
     `C:\a\%x%\` and a trailing `\`. The argv is
     `[sys.executable, "-c", "<print the args between markers>", arg]`; the
     line is fed to `cmd.exe /d /q` or to `powershell.exe -NoProfile -Command -`
     on standard input, and the printed arguments must equal `[arg]`.
   - **Adds** `test_command_prompt_refuses_a_double_quote`.
   - **Done when:** they fail (`for_powershell` does not exist, and today's
     `for_command_prompt` loses `%USERNAME%`).
3. **The quoting functions.**
   - **Changes** `for_command_prompt` to spec Design 2.
   - **Adds** `for_powershell` (Design 3).
   - **Replaces** `test_command_prompt_sees_its_operators_escaped_outside_its_quotes`,
     whose table describes the old caret quoting, with a table for the new
     one (every argument in `"…"`, `%` as `"^%"`, `\` before an added `"`
     doubled).
   - **Done when:** step 2's tests and the new table pass.
4. **The program and the advice.**
   - **Changes** `_write_back(path, phase, record)` to return the commands
     for this system:
     - on POSIX, the same string as today;
     - on Windows, a pair `(cmd, powershell)` built from one program whose
       strings are single-quoted literals (Design 1).
   - **Changes** `_written`: `WRITTEN`'s `{shell}, `{command}`` becomes
     `{run}` (Design 4). `COMMAND_PROMPT` is removed; `POSIX_SHELL` keeps
     its text.
   - **Changes** `test_the_write_back_command_survives_an_apostrophe_and_a_space`.
     It becomes `test_the_write_back_commands_write_the_file_exactly`,
     parametrized over the paths in criterion 1. On Windows it runs the cmd
     command in `cmd.exe` and the PowerShell command in `powershell.exe`,
     each in a fresh folder, and asserts the bytes are `b"one\ntwo\n"` and
     that no other file was written. Off Windows it runs the one command,
     as today.
   - **Changes** `test_the_advice_names_the_shell_its_command_is_quoted_for`
     on Windows to assert that "in Command Prompt, `" and "in PowerShell,
     `& " appear, and that "with '& ' before it" is absent.
   - **Done when:** step 1's pin still passes, and every test in the file
     passes on Windows.
5. **Mutation checks**, noted in the round:
   - write `%` raw in `for_command_prompt`: the `%USERNAME%` cases go red;
   - leave `'` undoubled in `for_powershell`: the apostrophe case goes red;
   - JSON-quote the Windows program: every PowerShell case goes red.
6. **The whole suite** on Windows has 0 failures.

## Documentation Sync

- `docs/development/use-cases.md` **[Project-Setup-Change]**: in S-12,
  remove the gap on migrate's advice. Reword the requirement TCW-234 wrote,
  so that it says one command per Windows shell, each run as printed.
- `docs/changelogs/upcoming/<folder>.md` **[Any-Code-Change]**: Fixed.
- `docs/release-notes/upcoming/<folder>.md` **[Public-API]**: on Windows,
  migrate's command for putting a file back is given for Command Prompt and
  for PowerShell, and works in both, whatever the path holds.
- No guide describes the advice's command (searched `docs/guide` and
  `skills` for "Command Prompt", "PowerShell" and "writes it back": no
  match), so no guide or skill entry fires.

## Verification

- Run by hand, on Windows: print the advice for a real stopped migration
  (`stop_at` as the tests use it), copy each command out of the message,
  and run it in its shell.
