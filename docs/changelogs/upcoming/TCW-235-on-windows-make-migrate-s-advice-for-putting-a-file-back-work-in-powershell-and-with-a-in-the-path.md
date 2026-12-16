## Fixed

- On Windows, `tcw migrate`'s advice for putting back a file it wrote gives
  one command for Command Prompt and one for PowerShell, and each runs as
  printed whatever the path holds. Before, the one command, quoted for
  Command Prompt, failed in Windows PowerShell 5.1 for every path, since
  5.1 mangles an argument holding `"`; and cmd expanded a `%name%` in the
  path. The Windows program now quotes its strings as single-quoted Python
  literals of printable ASCII only (`_python_text`, which writes any other
  character as an escape), so it holds no `"` and nothing a code page can
  change; `for_command_prompt` puts every argument in
  `"…"`, writes each `%` outside the quotes, doubles a `\` before a quote
  it adds, and refuses an argument holding `"`; the new `for_powershell`
  runs it with `& ` and every argument in `'…'`, doubling each of the five
  characters PowerShell reads as a single quote (`'`, `‘`, `’`, `‚`, `‛`),
  and refuses an argument
  5.1 would change (holding `"`, ending in `\`, or empty). The macOS and
  Linux command and advice are unchanged (TCW-235).

## Removed

- `tcw.migrate.execute.COMMAND_PROMPT`, the advice to put `& ` before the
  Command Prompt command in PowerShell (TCW-235).
