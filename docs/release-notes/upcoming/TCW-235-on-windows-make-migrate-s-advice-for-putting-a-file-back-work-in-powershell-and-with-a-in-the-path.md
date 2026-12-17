## Fixes

- On Windows, when `tcw migrate` asks you to put a file back by running a
  command, it now gives one for Command Prompt and one for PowerShell.
  Each works as printed, whatever the file's path holds. Before, the
  command failed in PowerShell, and in Command Prompt a path holding a
  `%name%` was written somewhere else.
