## Changes

- On Windows, TCW's messages name files and folders with `/`, as they do on
  macOS and Linux, such as `created docs/work/2026-12-16-a-b/`. Before, they
  used `\`, so a message differed between systems and one that named the
  same file twice could show it both ways. `tcw work path` and
  `tcw project path`, whose output is meant for other programs, still print
  a Windows path.
