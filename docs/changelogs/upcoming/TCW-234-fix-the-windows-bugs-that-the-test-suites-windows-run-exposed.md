## Fixed

- `init` (`tcw/store/fs.py`) writes a store's `path` with `as_posix()`, so
  `tcw project new --work-path a/b` on Windows no longer commits `a\b`.
- `store_location_problem` (`tcw/config.py`) refuses a location that is
  absolute on any system: a leading `~`, `/` or `\`, or a drive (an ASCII
  letter and a colon). On Windows `/x` was taken as relative.
- `walk` (`tcw/object_folders.py`) passes over a symbolic link whose
  `is_dir()` raises `OSError` (on Windows, a target written with `/`; on
  every system, a loop), as it passes over a dangling one.
- `_insteadof_rules_of_user` (`tcw/store/project.py`) reads the user's git
  config files from `HOME` when it is set, as git does, and from
  `Path.home()` otherwise.
- `_write_back` (`tcw/migrate/execute.py`) quotes its advice for Command
  Prompt on Windows (`for_command_prompt`: `subprocess.list2cmdline`, then
  `^` before each `&`, `|`, `<`, `>` or `^` that cmd sees outside its
  quotes) and with `shlex.join` elsewhere (the same text as before there).
  The advice names the shell: Command Prompt on Windows, with `&` before it
  in PowerShell, where it told Windows to copy the text by hand.
- `main` (`tcw/cli.py`) treats an `OSError(EINVAL)` on Windows as a reader
  gone when a write of no bytes to stdout fails with `ERROR_NO_DATA`
  (`_reader_gone`), as it treats `BrokenPipeError`.
- `TcwServer` (`tcw/serve/server.py`) sets `allow_reuse_address` only off
  Windows, where `SO_REUSEADDR` let two servers bind one port.
- `scripts/cut_version.py` names a skipped file with `/`, and
  `scripts/check_versions.sh` gives `tcw --version` at least three seconds
  by the clock (`SECONDS + 4`, since `SECONDS` counts whole seconds) rather
  than 30 rounds of `sleep 0.1`.
