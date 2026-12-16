## Fixed

- On Windows, a hook or `generate` command runs as `<sh> -c <command>`
  (`shell_args` in `tcw/work/hooks.py`, used by `run_bindings` and
  `generate._run`), where it ran through `cmd.exe` because of
  `shell=True`.
  - The `sh` is found by walking `PATH`'s absolute folders, never the
    current folder, and reading a quoted entry without its quotes: first
    `sh.exe`, then the Git for Windows install that holds the `git.exe`
    found (`_git_install`): a folder that holds that `git.exe` in `cmd\`,
    `bin\` or `mingw64\bin\`, and also `cmd\git.exe` and an `sh.exe`. Its
    `bin\sh.exe`, else `usr\bin\sh.exe`. A `git.exe` anywhere else names
    no install. It is never a `bash`, which on Windows can be WSL's.
  - With neither found, `shell=True` as before. Off Windows, unchanged.
