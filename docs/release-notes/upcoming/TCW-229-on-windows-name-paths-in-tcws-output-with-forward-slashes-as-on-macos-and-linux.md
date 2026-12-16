## Fixes

- On Windows, TCW's messages name files and folders with `/`, as they do on
  macOS and Linux, such as `created docs/work/2026-12-16-a-b/`. Before, they
  used `\`, so a message differed between systems and one that named the
  same file twice could show it both ways. A script that reads TCW's output
  on Windows will see:
  - `tcw validate`'s findings with `/`, and a file inside the project
    named relative to it, as on macOS and Linux, where it was named by its
    absolute path;
  - `/` in `tcw project info`'s `path:` and store lines, and in the place
    each `tcw serve` finding names;
  - `/` in message text inside `--json` output.

  Path fields in `--json`, `tcw work path` and `tcw project path`, which
  are meant for other programs, still give a Windows path, as does a value
  TCW writes into a configuration file. A value you wrote, such as a path
  in your configuration, is quoted as you wrote it.
