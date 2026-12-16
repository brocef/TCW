## Fixes

- On Windows, hooks and `generate` commands now run in `sh`, the one Git for
  Windows installs, as they do in `/bin/sh` on macOS and Linux. Before, they
  ran in cmd, so `$TCW_SLUG` stayed literal, `;` and `exit 3` did not work,
  and a failing hook could pass. A Windows hook written for cmd must now be
  written for `sh`: write a Windows path with `/` (`C:/tools/x.exe`), since
  `sh` reads `\` as an escape, and use `$VAR`, not `%VAR%`.
