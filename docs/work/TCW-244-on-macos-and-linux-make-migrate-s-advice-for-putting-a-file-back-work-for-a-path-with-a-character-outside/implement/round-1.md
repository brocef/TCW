# Implement round 1

By hand on `fix/TCW-244`, branched from main at 2f0ec8f0, while TCW's own code
is being changed.

## What was done

1. **Test first:** `test_the_posix_program_writes_the_file_exactly_on_any_system`
   in `tests/migrate/test_stale_progress_advice.py`, over the 7
   `WRITE_BACK_PATHS` paths.
   - It patches `execute.os.name` to `posix` only for the `_write_back` call,
     splits the printed command as a POSIX shell would (`shlex.split`), and
     runs it.
   - For a path inside the BMP it also checks that the program holds exactly
     `json.dumps(path)`.
   - Before the fix it was red on Windows for `docs/O’Brien été 😀/x.md`, with
     CI's `StopIteration`.
2. **Fix:** `_json_text` in `tcw/migrate/execute.py`, used for all three
   literals in the POSIX branch of `_write_back`.
   - It writes a character above U+FFFF as `\UXXXXXXXX`, and every other
     character as `json.dumps` writes it.
   - So for a value with no such character, the literal is exactly
     `json.dumps(value)`. That was checked for a plain path, for control
     characters with `"` and `\`, and for a lone surrogate.
   - `_write_back`'s own `import json` is gone, no longer used.
3. **Mutation check:** with `_json_text` returning `json.dumps(value)`, the 😀
   case was red again (1 failed, 6 passed). Restored, and confirmed absent from
   the commit.
4. **Docs:** a changelog entry and a release-note entry.

## Tests

- Run just now on Windows 11 at 37752714: `pytest -n 10 -q -p no:cacheprovider`
  gave **10044 passed, 196 skipped, 0 failed**. The migrate tests alone gave
  540 passed, the POSIX pin included.
- CI on Linux was dispatched on this branch (run 49952337448). Its result is
  recorded in the qa findings.

## What the plan or spec got wrong

- **The test's first assertion** looked for `json.dumps(path)` in the printed
  command. `shlex.join` re-quotes a program holding `'`, so the check now
  looks in the program after `shlex.split`.

## Records changed

None.

## Rejections answered

None; this is the first round.

## Autonomous decisions

- **The scope of the fix.** Use `_python_text` on POSIX too, or keep
  `json.dumps` and fix only characters outside the BMP. I chose the second, so
  that every path that worked before prints exactly as before. TCW-235 had
  pinned the POSIX text unchanged on purpose.
- **Fixed at once, on a branch of its own.** Main's CI was red. Brian's standing
  instruction is to fix pre-existing issues when found.
