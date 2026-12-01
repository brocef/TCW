## Fixes

- Typing something a command does not take, such as `tcw project info core`,
  now shows that command's own usage, which lists what it does accept,
  followed by `tcw project info: error: unrecognized arguments: core`.
  Before, it showed the list of every `tcw` command group and an error that
  started `tcw:`, as if the mistake were in the first word. The exit code is
  still 2.
- Options that belong to `tcw` itself, such as `-C <folder>`, still go
  straight after `tcw` and before the command: `tcw -C ../core work list`.
  Putting one after the command, as in `tcw work list -C ../core`, was
  already refused, and is now reported with that command's usage, which
  does not list `-C`.
