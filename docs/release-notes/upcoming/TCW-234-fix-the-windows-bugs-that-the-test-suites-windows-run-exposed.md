## Fixes

- On Windows, `tcw project new --work-path a/b` (and `--taxonomy-path`,
  `--capabilities-path`) writes `a/b` into `.tcw/tcw-config.yaml`, which
  macOS and Linux read as the same folder. Before, it wrote `a\b`.
- A store `path` that is absolute on any system, such as `/x` on Windows
  or `C:/x` on macOS and Linux, is now refused with the usual advice to use
  a relative path or a local manifest entry. Before, Windows took `/x` for
  `C:\x`.
- On Windows, a symbolic link that cannot be followed no longer stops
  `tcw taxonomy list` or `tcw capabilities list`; it is passed over.
- When `HOME` and `USERPROFILE` differ on Windows, TCW reads the same
  `.gitconfig` as git, so its `insteadOf` rules apply.
- On Windows, the command `tcw migrate` prints for putting back a file it
  wrote now runs in cmd (and in PowerShell after `&`).
- On Windows, `tcw … | head` no longer prints `[Errno 22] Invalid argument`
  or a traceback when `head` stops reading.
- On Windows, a second `tcw serve` on a port in use is refused, as on macOS
  and Linux.
