# Implement round 1

Done by hand on `fix/TCW-232`, a branch off `fix/windows-sweep` at
756169fb, since its Windows test helpers (`msys_path`, `BASH` in
`tests/_gitbash.py`) are TCW-231's. TCW's own code is under change in the
sweep, so the lifecycle is worked by hand, per `CLAUDE.md`.

## What was done

1. **`tcw_interpreter`** (`scripts/session_bootstrap.sh`).
   - When the `tcw` on `PATH` starts with `MZ`, a Windows launcher, the
     interpreter is the first `#!"?<drive>:…python[w0-9.]*.exe` line inside
     it (`LC_ALL=C grep -a -o -m 1`), with `#!` and an opening quote
     stripped, then converted with `cygpath -u`.
   - With no such line, or no `cygpath`, it returns 1 as before.
   - Otherwise the first line is read as a shebang, as before.
   - The `case` after it is unchanged: `/c/…/python.exe` matches
     `/*/python[0-9.]*`.
2. **Test** `test_on_windows_the_launcher_names_the_interpreter_to_ask` in
   `tests/test_session_bootstrap.py`.
   - It runs on Windows only, and is parametrized over an editable or a
     plain install, in a folder named `bin` or `my bin` (a quoted `#!`).
   - Its launcher is a binary that starts with `MZ` and holds the `#!`
     line before a stand-in archive, as pip's, pipx's and uv's do.
3. **Docs:**
   - the setup skill's `references/install.md` says how to read a
     launcher's shebang;
   - S-12 has the new requirement;
   - the changelog and release-note entries.

## Tests

- `tests/test_session_bootstrap.py`: 34 passed on Windows.
- **Mutation, the `MZ` branch removed:** both plain cases go red (nothing
  installed); the editable cases pass, as they must.
- **Mutation, the quote not stripped:** the plain case in `my bin` goes red.
- **Hand check with this machine's real `tcw.exe`** (installed by uv):
  `tcw_interpreter` printed
  `/c/Users/…/AppData/Roaming/uv/tools/tcw-cli/Scripts/python.exe`,
  which exists.
  - pipx is not installed here, so the script then stops at its "no pipx"
    branch, silently, as on macOS and Linux.
- Off Windows the new branch is not reached unless the `tcw` file starts
  with `MZ`, which a script never does. The existing tests cover that path
  unchanged.

## Autonomous decisions

- **The grep pattern is anchored on a drive letter and `python…exe`.** It
  does not take the first `#!` in the file. A launcher's binary part can
  hold the bytes `#!` by chance; the pattern makes a false match need a
  whole Windows path to a Python. No advisor was consulted: the launcher
  format settles it.
- **No `cygpath` means "not ours".** Git Bash always has it. Another
  POSIX layer on Windows, without it, is treated as today.
