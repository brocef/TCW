# Spec — On Windows, the plugin never upgrades tcw-cli after its first install

## Capability changes

None. The plugin's existing capability, keeping the CLI at the plugin's
version at session start, now holds on Windows too.

## Reproduction

On Windows 11 with Git Bash, with `tcw` installed as a console script:

1. `head -c 2 "$(command -v tcw)"` prints `MZ`: the file is `tcw.exe`, a
   launcher.
2. `scripts/session_bootstrap.sh` reads its first line as a shebang.
   `tcw_interpreter` returns 1, and the script exits 0 without installing.
3. Every session then shows only `check_versions.sh`'s mismatch warning.
   This machine has `tcw` 4.3.0 while main is at 4.4.0.

The interpreter is named inside the launcher:
`grep -a -o '#![^[:cntrl:]]*' ~/.local/bin/tcw.exe` prints
`#!C:\Users\…\tcw-cli\Scripts\python.exe`.

## Problem

`tcw_interpreter` (`scripts/session_bootstrap.sh:31-44`) accepts only a
first line `#!/…/python*`. A launcher written by pip, pipx or uv holds its
`#!` line after the launcher binary, so its first line is binary data.

## Goals

1. When the `tcw` on PATH is a Windows launcher (its first bytes are
   `MZ`), the interpreter is the first `#!<drive>:…python….exe` line in
   it. The path may be quoted when it holds a space. It is converted with
   `cygpath -u`.
2. That interpreter then goes through the same pattern check and the same
   editable probe as on macOS and Linux.
3. Without such a line, or without `cygpath`, the `tcw` is left alone, as
   today.
4. On macOS and Linux nothing changes.

## Non-goals

- Installing pipx.
- Telling one installer's `tcw` from another's. macOS and Linux do not
  tell them apart either.

## Design

A branch at the top of `tcw_interpreter`:

- if `head -c 2` gives `MZ`, take the `#!` line with
  `LC_ALL=C grep -a -o -m 1`, strip `#!` and one leading `"`, and run
  `cygpath -u`;
- else, read the first line as today.

The `case` that follows is unchanged: `/c/…/python.exe` matches
`/*/python[0-9.]*`.

## Abstraction litmus test

No store operation: this is the plugin's install script.

## Use cases

- **S-12 (Operating system).** A new requirement: the plugin keeps the CLI
  at its version on Windows too.
- **UC-1 to UC-8.** The plugin behaves the same in each.

## Acceptance criteria

1. On Windows, with a launcher `tcw` whose `#!` names an interpreter that
   reports a plain install, the script runs `pipx install --force
   tcw-cli==<version>`.
2. The same with an editable install installs nothing.
3. Both hold when the interpreter's path holds a space (a quoted `#!`).
4. Every existing `test_session_bootstrap` test passes on Windows and on
   macOS.

## Risks

- A launcher format with no `#!` line (a future uv) falls back to "not
  ours": the same as today, never worse.
