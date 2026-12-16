## Fixed

- On Windows, a hook or `generate` command runs as `<sh> -c <command>`
  (`shell_args` in `tcw/work/hooks.py`, used by `run_bindings` and
  `generate._run`), where it ran through `cmd.exe` because of
  `shell=True`.
  - The `sh` is found by walking `PATH`'s absolute folders, never the
    current folder: first `sh.exe`, then the Git for Windows install that
    holds `git.exe` (`bin\sh.exe` or `usr\bin\sh.exe`, up to three folders
    up). It is never a `bash`, which on Windows can be WSL's.
  - With neither found, `shell=True` as before. Off Windows, unchanged.
