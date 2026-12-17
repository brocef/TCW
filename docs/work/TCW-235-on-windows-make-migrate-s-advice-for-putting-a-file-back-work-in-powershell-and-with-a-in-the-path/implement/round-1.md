# Implement round 1

This work was done by hand on `fix/windows-442`, with TCW-236, TCW-237 and
TCW-238 (CLAUDE.md: TCW's own code is being changed).

## What was done

1. **The POSIX advice is pinned.** `test_off_windows_the_advice_is_unchanged`
   holds the exact command and advice text. I captured both from the code
   before any change, with `os.name` set to `posix` and `sys.executable` to
   `/usr/bin/python3`.
2. **Tests first, in `tests/migrate/test_stale_progress_advice.py`.**
   - **Shell tests.** A new helper, `typed_in(shell, line, cwd)`, types a line
     at `cmd.exe /d /q` or at `powershell.exe -NoProfile -Command -` through
     standard input, as a person pastes it.
     - `test_each_shell_passes_every_argument_unchanged`: 15 arguments × 2
       shells.
     - `test_command_prompt_passes_a_trailing_backslash_unchanged`.
     - `test_the_write_back_commands_write_the_file_exactly`: the six paths
       of criterion 1, each command run in its own shell. Each must write
       the bytes `one\ntwo\n`, and no other file.
   - **String and refusal tests.**
     - `test_command_prompt_quotes_every_argument` and
       `test_powershell_runs_every_argument_single_quoted`;
     - the two refusal tests.
   - **Tests rewritten.**
     - `test_the_advice_names_the_shell_its_command_is_quoted_for` now
       asserts both shells, and that "with '& ' before it" is absent.
     - `written_back` now types the Command Prompt command at `cmd`.

   37 went red before the change. In `cmd` only the `%USERNAME% x` argument
   failed, printed as `brian x`, which is the bug. Every `powershell` case
   failed, since `for_powershell` did not exist.
3. **`tcw/migrate/execute.py`**:
   - `_write_back` returns `[(where, command)]`. That is one pair on POSIX,
     unchanged, and two on Windows, built from a program whose strings are
     single-quoted Python literals.
   - `for_command_prompt` and `for_powershell` are as Design, with the
     changes below.
   - `_written` joins the pairs. `WRITTEN` takes `{run}`, and
     `COMMAND_PROMPT` is removed.
4. **Documentation**:
   - S-12: the gap is removed, and a requirement is added;
   - changelog: Fixed and Removed (`COMMAND_PROMPT`);
   - release note: Fixes.

**Mutation checks.** Each was reverted after it went red.

| Mutation | What went red, and why |
| --- | --- |
| `%` left inside the quotes | `%USERNAME% x` printed as `brian x`, and `docs/%USERNAME%/x.md` was written to the wrong folder |
| `\` before an added quote not doubled | 7 tests, the trailing-backslash ones included |
| `'` not doubled in `for_powershell` | 22 PowerShell tests |
| The Windows program JSON-quoted | 10 tests, every write-back in PowerShell included |

**By hand.** I printed the advice for `docs/%USERNAME%/it's 50% & more.md`,
cut each command out of it, and typed it at its shell. Each wrote
`one\ntwo\n` to exactly that path, and wrote nothing else.

## Tests

Run just now, on Windows 11, at 068af96e:
`pytest -n 10 -q -p no:cacheprovider` gave **10006 passed, 196 skipped, 0
failed**. All 76 tests in `test_stale_progress_advice.py` pass.

## What the plan or spec got wrong

- **`"^%"` is now `"%"`.** With the `^` removed, every round-trip test still
  passed, so the `^` was guarding nothing. What stops cmd expanding
  `%USERNAME%` is the quote closing before the `%`. The name cmd then finds
  between two `%` is `"USERNAME"`, quotes included, and no variable has that
  name. The docstring says this, and the mutation above checks it.
- **Criterion 2 is wrong for PowerShell on a trailing `\`.** Windows
  PowerShell 5.1 passes `'x y\'` as `x y"`, and drops `''` (probed:
  `['x y" a\\ ']`).
  - So `for_powershell` refuses an argument that ends in `\`, holds `"`, or
    is empty, as `for_command_prompt` refuses `"`.
  - None of the write-back's arguments is any of these: a `\` in the path is
    escaped inside the program.
  - The trailing-backslash round trip is tested for cmd only.
- **Non-ASCII arguments are not tested through standard input.** `été` came
  back as `Θt Θ`: the test pipes standard input in the ANSI code page, and
  cmd reads it in the OEM one. A person pasting at the prompt sends UTF-16,
  and `é` means nothing to either shell's quoting. So I dropped it from the
  arguments.
- **The advice's comma.** The first version closed the POSIX command with a
  comma too. The pin in step 1 caught it. Only the two-command form takes
  one now.
- **The plan said to reword "the requirement TCW-234 wrote"** in S-12.
  There was none, only the gap, so I added a requirement.

## Records changed

None: `capabilities.yaml` is empty.

## Rejections answered

None: this is round 1.

## Autonomous decisions

- **Drop the `^`** rather than keep it as a belt-and-braces measure. Its
  only effect is to put a `^` in a name no variable has, and a mutation
  showed it changes no result. No advisor consulted: a test settles it.
- **Refuse PowerShell's mangled arguments** rather than double a trailing
  `\`. Doubling would be wrong in PowerShell 7.3 and later, which pass
  arguments correctly. Not consulted: no real argument is affected either
  way.
