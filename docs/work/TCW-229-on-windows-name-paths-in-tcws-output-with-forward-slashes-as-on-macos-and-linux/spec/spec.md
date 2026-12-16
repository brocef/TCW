# Spec — On Windows, name paths in TCW's messages with forward slashes

## Capability changes

None. No capability record names a path separator.

## Reproduction

On Windows 11, `fix/windows-sweep` at 4507ffd8, in a new project:

- `tcw work new "A b"` prints `created docs\work\2026-12-16-a-b/`: one path
  with both separators.
- A `.tcw/tcw-config.local.yaml` that sets `id:` makes `tcw validate` print
  `.tcw\tcw-config.local.yaml: id: a shared key; …`, where macOS prints
  `.tcw/tcw-config.local.yaml: …`.
- A retired `docs/taxonomy/config.yaml` gives the finding
  `docs\taxonomy\config.yaml: … (parents: in .tcw/tcw-config.yaml)`, which
  names two paths in one message, one with each separator.

Of the 643 Windows suite failures not caused by TCW-230, 351 show a backslash
path in their assertion message.

## Problem

TCW turns a `Path` into text in three ways:

- `shown()` (`tcw/output.py:22`) and `shown_in()` (`tcw/config.py:148`),
  which every `wrote`, `removed` and `created` line and most messages use;
- the code that builds a finding's `where` (`Finding`, `tcw/findings.py:14`),
  in more than 100 places, through `_rel` (`tcw/validate.py:116`),
  `FilesystemStore._where` (`tcw/store/fs.py:1781`), `str(path)` and others;
- an f-string that formats a `Path` directly inside a message.

All three use `str(path)`, and on Windows `str` of a `WindowsPath` uses `\`.
TCW's own text, such as `.tcw/tcw-config.yaml` in an advice line, is written
with `/`. So on Windows one message mixes both, and the same command's message
differs by platform.

## Goals

1. On Windows, every path in **text written for a person** uses `/`. That
   text is:
   - narration on standard error, errors and warnings;
   - findings, including the ones `tcw validate` prints on standard output
     and the ones `tcw serve` sends to its page;
   - reports written for reading, such as `tcw project info` and
     `tcw config show --origin`.
2. On Windows, a finding names a file inside the project relative to it, as
   on macOS and Linux. Today an absolute `where` is never made relative
   there, because the test for an absolute path is
   `where.startswith("/")` (`tcw/cli.py:349`).
3. Nothing changes on macOS and Linux. A backslash there is an ordinary
   character in a file name, so nothing there is rewritten.

## Non-goals

- **A value for a program:** a standard-output line that is only a path,
  such as `tcw work path` (`tcw/work/cli.py:463-475`) and `tcw project path`
  (`tcw/project_cli.py:48`), and paths inside `--json` output. These stay
  native on Windows, because Windows programs do not all accept `/`: cmd
  reads `C:/Users` as a switch (`dir C:/Users` fails with "Invalid
  switch"), and Explorer mishandles it. They are absolute, so they differ by
  platform whatever the separator.
- Text a user wrote that holds a backslash: a title, a document, a
  configuration value quoted in a message.
- Test portability (TCW-231) and provisioning (TCW-230).

## Design

1. **One conversion.** Add `path_text(path) -> str` to `tcw/output.py`,
   which imports nothing from `tcw`, so anything can use it.
   - On Windows it returns `os.fspath(path).replace("\\", "/")`; elsewhere
     `os.fspath(path)`, unchanged.
   - It reads `sys.platform` each time it is called, so a test can simulate
     either platform.
   - It is only for paths: a Windows path cannot contain a `\` that is not a
     separator.
2. **The shared helpers.** `shown()` and `shown_in()` return `path_text(...)`,
   and so does migrate's `_shown` (`tcw/migrate/plan.py:292`) in its
   absolute branch.
3. **Findings.** `Finding.__post_init__` sets `where` to
   `path_text(where)`, through `object.__setattr__` since `Finding` is
   frozen. Every `where` is one of:
   - a path;
   - a constant, such as `SENTINEL` or `"work.jira"`;
   - a slug or folder name;
   - a Jira key.

   Identifiers cannot contain `\` (`ID_PART` and `FOLDER_PART`,
   `tcw/ids.py:44-45`), and a Windows file name cannot either. So one change
   covers every place that builds a finding, and `dataclasses.replace`
   applies it again. migrate's own `Report` and `Blocker`
   (`tcw/migrate/model.py:101`, `:113`) get the same `__post_init__`.
4. **Absolute or relative.** `_located` (`tcw/cli.py:342`) tests
   `os.path.isabs(where)` instead of `where.startswith("/")`. That is true
   for `/…` on POSIX and for `C:/…` and `C:\…` on Windows. The leading copy
   it strips from the message is also tried in `path_text` spelling.
5. **The choke points every message passes through.**
   - `parser.name` in `tcw/store/yaml_source.py:22`, which names the file
     in every PyYAML error;
   - `StateFileProblem` (`tcw/errors.py:43`);
   - `NotAMapping`'s messages (`tcw/store/fs.py:790`, `:803`).

   Each formats `path_text(path)`.
6. **The rest.** A message that formats a `Path` directly is changed to
   `path_text(path)`, or to `shown(path)` where a path relative to the
   current folder is what is meant. There are about 240 candidate f-string
   fields in `tcw/`, many of them not paths. These are changed:
   - every site the Windows suite shows;
   - every site a search of `raise`, `say`, `warn` and stderr prints finds
     formatting a `Path`.

   Each changed site is listed in the implement round. Sites no test
   reaches are covered on a best-effort basis.
7. **`tcw project info`'s `path:` line** (`tcw/project_cli.py:256`) is part of
   a report for reading, so it uses `path_text`.

## Abstraction litmus test

No new operation, and no change to one. This is how messages are shaped,
below the model.

## Use cases

- **S-12, Operating system:** a requirement is added, that text for a
  person names paths with `/` on every system, while a value for a program
  stays native.
- **UC-1 to UC-6:** no change in behavior, only in how messages spell paths
  on Windows, and in findings naming project files relatively there.

The checklist does not apply beyond this: nothing is looked up, written or
moved differently.

## Acceptance criteria

1. On Windows, the reproduction's three messages read
   `created docs/work/2026-12-16-a-b/`,
   `.tcw/tcw-config.local.yaml: id: …` and
   `docs/taxonomy/config.yaml: …`.
2. On Windows, `tcw work path <slug> spec` and `tcw project path` still
   print a path with `\`.
3. Unit tests of `path_text`: under a simulated `win32` it turns `a\b` into
   `a/b`; under a simulated `linux` it returns `a\b` unchanged.
4. A test shows that on a simulated `win32` a `Finding` whose `where` holds
   `\` has `/`, and that `dataclasses.replace` keeps it so.
5. A test shows that on Windows a finding whose `where` is an absolute path
   inside the project is printed relative to the project.
6. On Windows, `tcw project info` and `tcw config show --origin` show
   their paths with `/` (checked by hand, in the implement round).
7. In the Windows suite run at the end of implement, no failing test shows a
   path written with `\` in TCW's message where the test expects `/`, nor
   an absolute path where it expects a path relative to the project. Every
   test still failing is left to TCW-231, and the implement round lists the
   count.
8. On macOS and Linux CI, the suite passes unchanged.

## Risks

- **A Windows test that expects `\`.** Some tests build the expected message
  from `str(tmp_path / …)`, and those now fail the other way. They are fixed
  under this item, by comparing with `path_text` or `as_posix()`, since this
  item's change is what they disagree with.
- **A message copied into cmd.** A user who pastes an absolute path from a
  message into cmd's `dir` gets "Invalid switch". Most message paths are
  relative (`docs/work/...`), and PowerShell, Git Bash and cmd's `cd` all
  accept `/`. A command's result, which is meant to be pasted, stays native.
