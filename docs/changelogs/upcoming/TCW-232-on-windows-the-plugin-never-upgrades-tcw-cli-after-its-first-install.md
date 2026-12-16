## Fixed

- `tcw_interpreter` (`scripts/session_bootstrap.sh`) reads a Windows
  launcher's interpreter: when the `tcw` on PATH starts with `MZ`, the first
  `#!<drive>:…python….exe` line inside it, unquoted and converted with
  `cygpath -u`. It read the launcher's binary first line as a shebang, so on
  Windows the bootstrap never upgraded `tcw-cli`.
