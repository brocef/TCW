---
verdict: accepted
judges: 4
---

# Review round 4

**Who reviewed.** A separate read-only reviewer agent (`tcw:reviewer`),
which wrote none of the code, judging implement round 4 at `b00ad536`. It
read the generic `tcw work stage prompt review` (102 lines) with the repo's
review rules. The session that wrote the code wrote this record from its
report.

## Checks

- **Full suite, bare `pytest -n 8`**, Windows 11:
  `669 failed, 9215 passed, 167 skipped`.
  - Against round 4's own list, the only change is the static guard, now
    passing.
  - Against `main`, the only tests failing here and not there are the 79 in
    the two files `main` cannot load on Windows.
  - `tests/test_eval_grading.py` has no failures here; `main` has 53.
- **Touched files:** `35 passed`.
- **`tcw validate`:** clean.
- **Prettier:** passes on the 21 changed Markdown files.
- **Criterion 9:** each of the runner's 10 changed lines only gains
  `encoding="utf-8"`.
- **Mutations:**
  - `os.isatty` on Windows turns three tests red;
  - `_is_terminal` always false turns the console test red;
  - cp1252 input to `_ask_git` turns the round-trip test red.

## Round 3's findings

1. **M1, `NUL`: resolved.**
   - **Live:** Git Bash `> /dev/null`, cmd `> NUL` and PowerShell
     `> $null` all exit 0.
   - **`_is_terminal`, probed:**
     - false for `NUL`, `os.devnull`, a pipe, a file, a `StringIO`,
       `None`, a closed file and a bad descriptor;
     - true for `CONOUT$`.
   - **In a real console** started with `CREATE_NEW_CONSOLE`:
     - default stdio is already UTF-8;
     - with `PYTHONLEGACYWINDOWSSTDIO=1`, cp1252 is left alone, as
       designed.
   - **ctypes:** the `argtypes` are right, and they are set on a private
     `WinDLL`, not the shared one.
2. **L1, PowerShell: resolved.** Reproduced in PowerShell 5.1.26100: at code
   page 437 the output holds `ΓåÆ`, and after
   `[Console]::OutputEncoding = [Text.Encoding]::UTF8` it holds `→`.
3. **L2, the hook wording:** the release note is resolved. See finding 2 for
   the changelog.
4. **L3, S-12:** resolved.
5. **Strict git decoding: resolved.**
   - **`_ask_git`.** All three callers still get a `str`. A path that is not
     UTF-8 now raises `_GitFailed`, which they handle. Before, it raised an
     uncaught `UnicodeDecodeError` on POSIX and an `AttributeError` on
     Windows. Shown live with an index entry `caf\xe9.md`.
   - **`errors="replace"`** is on exactly the three diagnostic calls.
     - For `core.sshCommand` it is needed: with a bad byte in the user's
       value, strict decoding would set `GIT_SSH_COMMAND` and override the
       user's own command. Shown live.
     - The calls that carry paths stay strict.

## Acceptance criteria

1–7, 9 (as the spec's note frames it) and 10 are met. 8 was met on the Mac
in round 1.

## Findings (none blocking)

1. **Low.** The handling of output that is not UTF-8 is right but untested.
   Three mutants survive:
   - `_ask_git`'s stdout decoded with `replace`;
   - its stderr decoded strictly;
   - `errors="replace"` removed from `tcw/store/fs.py`.
2. **Low.** The changelog's hook bullet says the Windows output was
   "silently" dropped. On Python 3.12 the reader thread prints a
   `UnicodeDecodeError` traceback to stderr.
3. **Low.** The changelog's git bullet needs a wording fix:
   - after the inserted `_ask_git` sentence, "they" is unclear;
   - "a clone's or fetch's messages" should name the clone and checkout,
     since no `git fetch` is involved;
   - one line runs to about 120 characters.
4. **Info.**
   - The release note's "still show garbled" in PowerShell 5.1 holds only
     when PowerShell captures the output (a pipe, `>` or a variable).
     Written straight to the console it is right.
   - The terminal unit test now patches `_is_terminal`; the console test
     covers the check itself.
