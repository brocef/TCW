## Fixes

- On Windows, text you pipe or redirect into `tcw work new`,
  `tcw work comment`, `tcw taxonomy add` and `tcw capabilities add` now
  reaches the command. Before, it was dropped with a misleading
  "no piped input" warning, and `tcw work comment` refused to run.
- If standard input cannot be read at all, a command now stops and says so,
  rather than going on without your text. Run it with `< /dev/null`
  (`< NUL` in Windows cmd; `$null | tcw …` in PowerShell) when you mean to
  send nothing.
