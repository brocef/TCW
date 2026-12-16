## Fixed

- `init` (`tcw/store/fs.py`) writes a store's `path` with `as_posix()`, so
  `tcw project new --work-path a/b` on Windows no longer commits `a\b`.
- `store_location_problem` (`tcw/config.py`) refuses a location that is
  absolute on any system: a leading `~`, `/` or `\`, or a drive
  (`PureWindowsPath(value).drive`). On Windows `/x` was taken as relative.
- `walk` (`tcw/object_folders.py`) passes over a symbolic link whose
  `is_dir()` raises `OSError` (on Windows, a target it cannot follow), as it
  passes over a dangling one.
- `_insteadof_rules_of_user` (`tcw/store/project.py`) reads the user's git
  config files from `HOME` when it is set, as git does, and from
  `Path.home()` otherwise.
- `_write_back` (`tcw/migrate/execute.py`) quotes its advice with
  `subprocess.list2cmdline` on Windows and `shlex.join` elsewhere (the same
  text as before there).
- `main` (`tcw/cli.py`) treats an `OSError(EINVAL)` on Windows as a reader
  gone when a write of no bytes to stdout fails with `ERROR_NO_DATA`
  (`_reader_gone`), as it treats `BrokenPipeError`.
- `TcwServer` (`tcw/serve/server.py`) sets `allow_reuse_address` only off
  Windows, where `SO_REUSEADDR` let two servers bind one port.
- `scripts/cut_version.py` names a skipped file with `/`, and
  `scripts/check_versions.sh` gives `tcw --version` three seconds by the
  clock rather than 30 rounds of `sleep 0.1`.
