# Spec — On Windows, run hook and generate commands with sh, as on macOS and Linux, not cmd.exe

## Capability changes

None. The capability "a hook runs a command through the shell" is
unchanged; on Windows it now holds as documented.

## Reproduction

On Windows 11, from Git Bash, at `fix/windows-sweep` (`e2e36fd4`):

1. In a project, bind a `pre` hook for a stage:
   `printf 'half a prompt'; exit 3`.
2. Run `tcw work advance <item> --dry-run`.

**Seen:** the hook counts as passed (exit 0), because `cmd.exe` runs
`printf 'half a prompt'; exit 3` as one `printf` with odd arguments.
`$TCW_SLUG` in a hook stays the literal text `$TCW_SLUG`. From PowerShell,
`sh .tcw/hooks/commit-item-after-move.sh` (this repository's own hook) is
not found.

**Expected:** the hook fails with exit 3, as on macOS and Linux.

The triage of TCW-231 counted 23 failing tests with this cause, in
`test_generate_hook`, `test_personal_origins`, `test_work_write`,
`test_config_environment`, `test_advance`, `test_compose`,
`test_jira_tickets`, `test_full_identifiers` and `test_cli_items`.

## Problem

`tcw/work/hooks.py:79` runs a hook with `subprocess.run(binding.ref,
shell=True, …)`, and `tcw/work/generate.py:244` runs a `generate` command
with `Popen(command, shell=True, …)`. On Windows, `shell=True` means
`%COMSPEC% /c <command>`, which is `cmd.exe`. Nothing records choosing
that: the module's docstring says "through the shell so pipelines and `&&`
work", and the docs say "through the shell"
(`docs/guide/configuration.md:448`, `skills/configure/references/work.md:306,331`).
Every example they give is POSIX.

## Goals

1. On Windows, a hook or `generate` command runs as `<sh> -c <command>`,
   with the same environment, folder, input, limits and output handling as
   today.
2. The `sh` is found without searching the current folder:
   - first, the `sh.exe` in a folder on `PATH`;
   - else, the one in the Git for Windows install that holds the `git.exe`
     on `PATH` (`bin\sh.exe` or `usr\bin\sh.exe`, up to three folders above
     it).
   - Never `bash`: on Windows, `System32\bash.exe` is WSL's.
3. With no `sh` found, the command runs through `cmd.exe`, as today.
4. The docs say which shell runs a hook, on each system.

## Non-goals

- Translating a hook written for cmd.
- Making `TCW_*` paths MSYS-style. They stay native (`C:\…`), which
  MSYS's `sh` accepts.

## Design

1. `tcw/work/hooks.py` gets `shell_args(command) -> (args, shell)`.
   - Off Windows it returns `(command, True)`, exactly today's call.
   - On Windows it returns `([sh, "-c", command], False)` when an `sh` is
     found, and otherwise `(command, True)`.
   - A cached `_windows_sh()` finds the `sh` by walking `PATH`'s folders
     itself, as Goal 2 says.
2. `run_hooks` and `generate._run` call it.
   - `generate`'s process group and its `taskkill /T` stay as they are: the
     `sh` is the child that is killed, with its tree.
3. The docs, in `docs/guide/configuration.md` and
   `skills/configure/references/work.md`, say:
   - the shell is `/bin/sh` on macOS and Linux;
   - on Windows it is the `sh` that Git for Windows installs, and cmd only
     where there is none;
   - under that `sh`, `$PWD` reads `/c/…` while the `TCW_*` variables keep
     `C:\…`.

## Abstraction litmus test

No store operation is added or changed. How a command is started is a
private detail of the hook runner, under any store.

## Use cases

- **S-12 (Operating system).** A new requirement: a hook runs in the same
  shell language on all three systems. A known gap is added: a hook
  written for cmd changes meaning on Windows.
- **UC-1 to UC-8.** Hooks behave the same in each. Nothing else is
  touched.

## Acceptance criteria

1. On Windows, a `pre` hook `printf x; exit 3` fails the move with exit 3
   (a test in `tests/test_hooks_shell.py`).
2. On Windows, `echo "$TCW_SLUG"` in a hook prints the item's full
   identifier.
3. `shell_args` returns `(command, True)` off Windows, and returns
   `([sh, "-c", command], False)` on Windows when `sh` is found.
4. `_windows_sh` never returns a `bash`, and never a file from the current
   folder that is not on `PATH`. Tested with a planted `sh.exe` in the
   current folder.
5. With no `sh` and no Git found, `shell_args` falls back to
   `(command, True)`.
6. The 23 tests the triage named pass on Windows, and nothing fails on
   Windows that passed before.
7. Both docs name the shell.

## Risks

- A Windows user's hook written in cmd syntax, such as an unquoted
  `C:\…\python.exe x.py`, now fails. The release note says so, and how to
  write it for `sh`.
- Tests and fixtures that put an unquoted Windows path in a hook break.
  The triage found them (`test_cli_config.py:160`,
  `evals/seed_fixture.py:583`, `test_advance.py:392`, `test_move.py:324`)
  and quotes each with `shlex.quote(p.as_posix())`.
