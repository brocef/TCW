# Spec — Fix the Windows bugs that the test suite's Windows run exposed

## Capability changes

None. Each fix makes an existing capability behave on Windows as it is
documented to behave, and as it behaves on macOS and Linux.

## Reproduction

Each was run on Windows 11, from Git Bash, at `e2e36fd4`, by the TCW-231
triage, and confirmed again in a scratch copy:

1. `tcw project new work --work-path planning/work` writes
   `path: planning\work` into `.tcw/tcw-config.yaml`.
2. A store configured as `path: /tmp/x` is accepted. Later commands say
   `work.path is not a directory: C:/tmp/x`, not the refusal that an
   absolute path gets on macOS and Linux.
3. In a taxonomy holding a symbolic link whose target was written with `/`
   (`os.symlink("../b", …)`), `tcw taxonomy list` stops:
   `[WinError 123] The filename, directory name, or volume label syntax is
   incorrect: '…\alpha\link'`, exit 1.
4. With `HOME` set apart from `USERPROFILE`, an `insteadOf` rule in
   `$HOME/.gitconfig` is used by git but not by TCW's matching of a
   repository to its checkout.
5. `tcw migrate`'s advice when a write-back step is pending prints
   `'C:\…\python.exe' -c '…'`. In cmd that gives "The filename, directory
   name, or volume label syntax is incorrect.", and PowerShell rejects it
   as a parse error.
6. `tcw work stage prompt implement | head -c 10` prints a traceback ending
   `OSError: [Errno 22] Invalid argument`, and exits 120. For a long output
   it prints `tcw work stage prompt: [Errno 22] Invalid argument`.
7. A second `tcw serve --port N` on a port in use starts, instead of
   refusing.
8. In the contributor scripts:
   - `scripts/cut_version.py` names a skipped file with `\`;
   - `scripts/check_versions.sh` gives `tcw --version` 30 rounds of
     `sleep 0.1`, which take many seconds on Windows;
   - the migration guide's `PRIMARY=…` snippet yields `C:/…`, which its
     comparison with `pwd -P`'s `/c/…` never matches.

## Problem

| #   | Where                                     | Why                                                                                                     |
| --- | ----------------------------------------- | ------------------------------------------------------------------------------------------------------- |
| 1   | `tcw/store/fs.py:680`                     | `SetScalar(c, "path", str(location))`: `str` of a `WindowsPath` uses `\`.                               |
| 2   | `tcw/config.py:515`                       | `Path(value).is_absolute()` is false on Windows for `/x`, which has no drive.                           |
| 3   | `tcw/object_folders.py:316`               | `entry.is_dir()` on a link Windows cannot follow raises `OSError`, which nothing catches.               |
| 4   | `tcw/store/project.py:595`                | `Path.home()` reads `USERPROFILE` on Windows; git reads `HOME`.                                         |
| 5   | `tcw/migrate/execute.py:247`              | `shlex.quote` is POSIX quoting.                                                                         |
| 6   | `tcw/cli.py:521,750`                      | Only `BrokenPipeError` counts as a reader gone. Windows raises `OSError(EINVAL)` for a write to a closed pipe. |
| 7   | `tcw/serve/server.py:267`                 | `ThreadingHTTPServer` sets `allow_reuse_address`, and on Windows `SO_REUSEADDR` lets two sockets bind one port. |
| 8   | `scripts/cut_version.py:154`, `scripts/check_versions.sh:48`, `docs/upgrading/migration-guide-2.8-to-3.0.0.md:804` | as above. |

## Goals

1. `tcw project new` writes each store `path` with `/`.
2. A store path that is absolute on any system (`~…`, `/…`, `\…`, or one
   with a drive letter) is refused on every system, with today's refusal.
3. A symbolic link Windows cannot follow is passed over, as a dangling
   link is today.
4. `HOME` decides where the user's git config files are read, as it does
   for git. With `HOME` unset, `Path.home()` decides, as today.
5. On Windows, migrate's write-back advice is quoted for cmd
   (`subprocess.list2cmdline`). Elsewhere it is unchanged.
6. On Windows, a write to a pipe whose reader has gone is handled as
   `BrokenPipeError` is: quietly, with the same exit. An EINVAL is taken as
   a reader gone only when a write of no bytes to stdout fails with
   `ERROR_NO_DATA` (232).
7. On Windows, `tcw serve` does not set `SO_REUSEADDR`, so a port in use
   is refused.
8. The scripts and the guide's snippet give the same result on Windows as
   elsewhere.

## Non-goals

- PowerShell quoting for the write-back advice. cmd's quoting runs in
  cmd, and in PowerShell after `&`. A known gap is recorded.
- Removing a read-only file from a tree store on Windows
  (`FsTreeStore._rm`). It was noticed, but nothing fails from it; a known
  gap is recorded.

## Design

The fixes are the ones the triage verified, each in place.

1. `location.as_posix()` (`location` is a `Path`).
2. `value.startswith(("~", "/", "\\")) or PureWindowsPath(value).drive or
Path(value).is_absolute()`.
3. `try: if entry.is_dir() or not entry.is_file(): continue / except
OSError: continue`.
4. `home = Path(os.environ["HOME"]) if os.environ.get("HOME") else
Path.home()`.
5. `argv = [sys.executable, "-c", program]`; `list2cmdline(argv)` on `nt`,
   `shlex.join(argv)` elsewhere, which is the same text as today.
6. `_reader_gone(error)` in `tcw/cli.py`, used where `BrokenPipeError` is
   caught today.
7. `TcwServer.allow_reuse_address = sys.platform != "win32"`.
8. As in the triage patch: `relative_to(root).as_posix()`; a deadline of
   `SECONDS + 3` in place of 30 rounds; `cd … && pwd -P` around the
   worktree path.

## Abstraction litmus test

No store operation is added or changed. Goal 1 changes the text TCW writes
in the configuration file, which any store reads as a value; `/` is the
form every system accepts. Goal 2 is configuration validation, before any
store. The rest are adapter details: the filesystem walk, the git config
lookup, the CLI's output handling, the server's socket and contributor
scripts.

## Use cases

- **S-12 (Operating system).**
  - New requirements: a path TCW writes in a shared file uses `/`; a
    closed pipe is quiet on Windows too.
  - New known gaps: the write-back advice in PowerShell, and `_rm` of a
    read-only file.
- **UC-1 to UC-8.** A project made on Windows now reads the same on macOS
  and Linux (Goal 1). That matters most where several machines share a
  repository: UC-2, UC-3 and UC-4. No other case is touched.

## Acceptance criteria

1. `tcw project new work --work-path planning/work` writes
   `path: planning/work` on every system (`test_config_edit_writers`,
   `test_store_provisioning::init_scaffolds…`).
2. `path: /tmp/x`, `path: \x` and `path: C:/x` are each refused, with the
   existing message, on every system (`test_store_addresses::ac24` and a
   new parametrized test).
3. On Windows, a link with a `/` target does not stop `tcw taxonomy list`
   (`test_store_bounds::…symlinked_entry`).
4. With `HOME` apart from `USERPROFILE`, a rule in `$HOME/.gitconfig` is
   used (`test_worktree_remote_forms::insteadof…[home]`).
5. On Windows, the write-back advice runs in cmd and restores the file,
   including for a path with an apostrophe and a space
   (`test_stale_progress_advice`). Off Windows the text is unchanged.
6. On Windows, `tcw work stage prompt implement | head -c 10` prints only
   the ten bytes and exits as on macOS (`test_cli_handler`, 3 tests).
7. On Windows, a second server on the same port is refused
   (`test_process::…port_in_use`).
8. `test_cut_version`, `test_check_versions` and `test_migration_guide`
   pass on Windows.
9. Nothing fails on Windows that passed before, and nothing changes on
   macOS and Linux except AC2's new refusals.

## Risks

- AC2 refuses, on macOS and Linux, a store path that starts with `\` or
  holds a drive letter. Such a path was never portable, and a project
  sharing its configuration across systems could not use it. The release
  note says so.
- `_reader_gone` calls `WriteFile` through `ctypes`. It runs only on
  Windows, only after an EINVAL, and any failure to ask answers "not
  gone", which is today's behaviour.
