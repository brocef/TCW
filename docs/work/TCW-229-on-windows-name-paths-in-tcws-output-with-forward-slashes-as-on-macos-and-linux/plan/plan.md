# Plan — On Windows, name paths in TCW's messages with forward slashes

Starts from TCW-230's commit on `fix/windows-sweep`.

## Steps

1. **`path_text`** (spec Design 1). Add it to `tcw/output.py`. New tests in
   `tests/test_path_text.py` (spec AC3), each simulating the platform with
   `monkeypatch.setattr(sys, "platform", …)`. **Done when** they pass on
   Windows.
2. **The shared helpers and the choke points** (Design 2, 3, 5, 7):
   - `shown` in `tcw/output.py`, `shown_in` in `tcw/config.py`, and `_shown`
     in `tcw/migrate/plan.py`;
   - `Finding.__post_init__` in `tcw/findings.py`, and the same for
     `Report` and `Blocker` in `tcw/migrate/model.py`;
   - `parser.name` in `tcw/store/yaml_source.py`;
   - `StateFileProblem` in `tcw/errors.py`;
   - `NotAMapping`'s two messages in `tcw/store/fs.py`;
   - the `path:` line in `tcw/project_cli.py`.

   Tests for spec AC4, in the same file. **Done when** they pass and the
   Windows suite's backslash-path failures fall.
3. **`_located`** (Design 4) in `tcw/cli.py`. A test for spec AC5 in
   `tests/test_path_text.py`, which runs only on Windows, through the real
   `tcw validate` on a project with a retired `docs/taxonomy/config.yaml`.
4. **The rest** (Design 6). From the Windows suite run after step 3, take
   each failure whose message shows a backslash path or an absolute path
   where a relative one is expected:
   - when the message is TCW's, change its site to `path_text` or `shown`;
   - when the test builds the expected text with `str(tmp_path / …)`,
     compare with `.as_posix()` instead (spec Risks).

   Then search `tcw/` for `raise`, `say(`, `warn(` and `file=sys.stderr`
   f-strings that format a `Path`, and change those too. List every site in
   the implement round. **Done when** spec AC7 holds.
5. **Hand check** (AC1, AC2, AC6) on Windows, in a scratch project:
   - `tcw work new`;
   - a local config setting `id:`, then `tcw validate`;
   - a retired taxonomy config;
   - `tcw work path`, `tcw project path`, `tcw project info`,
     `tcw config show --origin`.

   Record what each printed.
6. **Documentation Sync:**
   - `docs/changelogs/upcoming/<folder>.md` [Any-Code-Change], `## Changed`;
   - `docs/release-notes/upcoming/<folder>.md` [Public-API];
   - `docs/development/use-cases.md` [Project-Setup-Change], S-12: the new
     requirement.

   These do not fire:
   - README, CONTRIBUTING, the guides and the skills: none of them prints a
     Windows path;
   - the configure references: no key changes;
   - examples: they run on POSIX in CI.
7. **Full suite on Windows.** Compare it with TCW-230's run, which is
   `C:/Users/brian/Projects/tcw-wt/sweep230.fails`, made in TCW-230's step 6.
   No test may newly fail.

## Verification beyond the tests

On macOS and Linux, CI shows `path_text` is the identity there. The AC3 test
that simulates `linux` is the local evidence.
