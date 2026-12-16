# Implement round 4

This round answers review round 3, which was rejected. It was done by hand
on `fix/windows-sweep`, on top of 2e6f434b.

## Findings

1. **The override line.** `tcw/cli.py` now prints
   `path_text(override.locator)`. Round 3 had a false premise:
   `_resolve_override` (`tcw/store/project.py`) expands, joins and resolves
   the variable's value, so the line names a path TCW computed. Two tests
   that pinned the native form now expect `/`:
   `test_manifest_cli::test_ac14_the_variable_decides` and
   `test_project_overrides::test_validate_says_which_overrides_are_in_effect`.
2. **`tcw/provision.py`.**
   - `{asker}/.tcw/tcw-manifest.local.yaml` is now
     `{path_text(asker)}/.tcw/…`.
   - Both `'{owner}'` sites are `'{path_text(owner)}'`.
   - `test_project_provision` ac27's positive assertion expects
     `core.as_posix()`. Its "must not appear" assertions in ac27 and ac32
     now build the `/` spelling, so they can fail on Windows again.
3. **Simulated-Windows unit tests**, in `tests/test_path_text.py`. Each one
   sets `sys.platform = "win32"` and passes an input that holds `\`, so it
   runs on macOS and Linux CI too:
   - `shown`;
   - `StateFileProblem` (`tcw/errors.py`), and `Unreadable` in
     `tcw/work/fs_backend.py`, whose key stays as written;
   - the YAML parser's file name;
   - `NotAMapping`;
   - `Report` and `Blocker`;
   - `_config_message`'s prefix in `tcw/validate.py`.

   Mutation check: removing each conversion turns its test red (seven
   mutations, each with one test failed, run on Windows).

## Low findings folded in

- **`fs_backend.Unreadable`** no longer passes the whole `where`, which
  includes the key, through `path_text`. Only the path is converted.
- **Configuration text quoted as written stays native:** `declaration.path`
  in the store-fetch message, and the manifest's `subfolder` in the five
  messages of the fetched-project check (`tcw/store/fs.py`).
- **Text that is not a path is no longer wrapped:**
  - the key paths in `tcw/store/base.py`'s repository and documentation
    parsers, and its load-order warning's project id. That file now has
    no `path_text`, as before this item.
  - `tcw/migrate/legacy.py`'s 3.x repository parser;
  - `tcw/provision.py`'s already-built `where`;
  - `tcw/work/resolve.py`, which now converts `b.origin` rather than the
    whole parenthesis.
- **`Finding`, `Report` and `Blocker`** say in their docstrings that
  `where` is display text, converted when they are built.
- **Imports:** the unused one in `tcw/capabilities/cli.py` and
  `tcw/serve/records.py` is removed, and so is the repeated local one in
  `tcw/findings.py` and `tcw/cli.py`.
- **The release note** says what a script reading TCW's output on Windows
  will see:
  - `validate`'s findings with `/`, and relative inside the project;
  - `project info`'s path and store lines;
  - the place each `serve` finding names;
  - message text inside `--json`.

  It also says what stays native.
- **The changelog** says "about 220 call sites" (counted) and the same
  `--json` distinction.

## Tests

- Full suite (`.venv-pip`, `pytest -n 10`): `2 failed, 9942 passed, 196
  skipped`. The two were the override-line tests in finding 1, now
  updated; their two files then gave 54 passed, 1 skipped.
- `tests/test_path_text.py`: 14 passed.

## Autonomous decisions

- **`b.origin` is converted where it is formatted.** The review named
  `resolve.py:363` as a wrapper around text that is not a path. That text
  holds one path, the binding's origin file, so it is converted itself.
  No advisor was consulted: the code settles it.
