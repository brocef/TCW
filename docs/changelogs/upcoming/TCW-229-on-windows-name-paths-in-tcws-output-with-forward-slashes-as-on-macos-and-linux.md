## Changed

- On Windows, a path in text written for a person — a message, a finding,
  `tcw project info`, `tcw project config --origin`, `tcw migrate`'s report
  — is written with `/` between its parts, as on macOS and Linux, where it
  was written with `\`.
  - The new `path_text` (`tcw/output.py`) does it. Off Windows it returns
    the path unchanged, since there a `\` is part of a name. `shown`, which
    every `wrote`/`created` line goes through, now uses it.
  - `Finding.__post_init__` passes `where` through it, so every finding,
    `tcw serve`'s included, is written the same way. So do `Report` and
    `Blocker` in `tcw/migrate/model.py`, and the file name a YAML error
    gives (`tcw/store/yaml_source.py`).
  - About 220 call sites that put a path in an f-string now pass it
    through `path_text`.
  - A value a program reads is left native: `tcw work path`,
    `tcw project path`, the path fields of `--json` output (message text
    inside it carries `/`), and a path written into a configuration file.
    So is an identifier, a slug, a URL, and a value quoted as the user
    wrote it, such as a `path`, `subfolder` or `repository.checkout` from a
    configuration file, or a `tcw -C` argument.
- `_located` (`tcw/cli.py`) tests a finding's `where` with `os.path.isabs`,
  not a leading `/`, so on Windows a finding inside the project is shown
  relative to it, as on macOS and Linux.
- Where TCW strips a path it formatted from a message it is about to print
  again (`_located`, `_config_message` in `tcw/validate.py`, the store's
  configuration problem in `tcw/store/fs.py`, `check_after` in
  `tcw/migrate/execute.py`), it now accepts either spelling.
