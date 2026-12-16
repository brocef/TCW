# Implement round 2

Answers review round 1 (`review/round-1.md`), by hand on `fix/windows-442`.

## What was done

1. **Finding 1, accepted.** I confirmed it in Windows PowerShell 5.1 itself, from a UTF-8 script. Each of `’ ‘ ‚ ‛`, left as it is in a single-quoted argument, ended the string with a parse error. Doubled, it came through as the one character.
   - `for_powershell` now doubles every character in `_SINGLE_QUOTES` (`'`, U+2018, U+2019, U+201A, U+201B).
   - New test: `test_powershell_passes_every_single_quote_unchanged`, over four arguments.
2. **Finding 3, accepted.** The Windows program's strings now come from `_python_text`. It writes `\` and `'` escaped, printable ASCII as it is, and everything else as `\xNN`, `\uNNNN` or `\UNNNNNNNN`, a lone surrogate included. The program is then printable ASCII with no `"`, and no code page or PowerShell quote character can change it.
   - New test: `test_the_program_s_strings_are_printable_ascii_and_read_back_exactly`, over nine values. Each literal must be printable ASCII with no `"`, and `ast.literal_eval` must give the value back.
   - `WRITE_BACK_PATHS` gains `docs/O’Brien été 😀/x.md`, written back by both shells.
3. **Finding 2: documented, not refused.**
   - The case: where delayed expansion is on, cmd expands `!name!` even inside quotes.
   - Why not escape it: `^!` would keep a `^` where delayed expansion is off, the default. The quote-splitting used for `%` turns `!"name"!` into nothing where it is on, since an undefined `!name!` expands to empty. So no quoting works both ways.
   - Why not refuse it: refusing `!` would break a path that works in every default setup.
   - The limit is in `for_command_prompt`'s docstring, and it is a new S-12 known gap: run the command with delayed expansion off, or in PowerShell.
4. **The test helper `typed_in`** now gives PowerShell the line in a UTF-8 script (with BOM), in a temporary folder outside the project, run with `-File`. Standard input carries only the console's code page, so `’` and `é` could not reach PowerShell that way. Its tokenizer reads a script as it reads a typed line. cmd still reads standard input, since a batch file reads `%` by other rules.
5. **Changelog:** the ASCII program and the five single-quote characters.

**Mutation checks.** Each was reverted after it went red.

| Mutation | What went red, and why |
| --- | --- |
| `_SINGLE_QUOTES = "'"` | The three curly-quote cases of the new PowerShell test |
| Non-ASCII let through in `_python_text` | 7 tests: six ASCII cases, and the end-to-end write-back of the `O’Brien` path in Command Prompt, whose code page cannot carry `’` |

During the second check, a test failure message holding a raw lone surrogate stopped pytest-xdist, which cannot send one between workers. The assertion's message is now `ascii(literal)`.

## Tests

Run just now, on Windows 11, at e2a1db47: `pytest -n 10 -q -p no:cacheprovider` gave **10022 passed, 196 skipped, 0 failed**. The Mac session's macOS run at c52207cc, the round before: 10014 passed, 188 skipped, 0 failed. All 90 tests in `test_stale_progress_advice.py` pass.

## What the plan or spec got wrong

- **The spec treated `'` as PowerShell's only single quote.** It has five.
- **The spec escaped only `\` and `'` in the program**, so a non-ASCII path depended on the console's code page and on PowerShell's quote characters.

## Records changed

None.

## Rejections answered

`review/round-1.md`: findings 1 and 3 are fixed, and finding 2 is documented, for the reason above.

## Autonomous decisions

- **Document `!` rather than refuse it.** Codex offered either. Refusing would break the default case to guard a non-default one. Decided by reading cmd's expansion rules; no advisor consulted.
