# Implement round 1

The work was done by hand on branch `fix/windows-sweep`, after TCW-230's
`44dfa1a4`, because TCW's own code is being changed (CLAUDE.md). The ticket
was moved to In Progress before the first code change.

## What was done

1. **`path_text`** (plan step 1). It is in `tcw/output.py`. On Windows it
   turns each `\` into `/`; elsewhere it returns the text unchanged. A value
   that is not a path is formatted as an f-string would format it, so a
   message can pass any value. `shown` now returns through it.
2. **The choke points** (plan step 2):
   - `Finding.__post_init__` (`tcw/findings.py`), and `Report` and
     `Blocker` in `tcw/migrate/model.py`, pass `where` through `path_text`.
   - So do these:
     - `shown_in` in `tcw/config.py`;
     - `_shown` in `tcw/migrate/plan.py`;
     - `shown` in `tcw/migrate/report.py`;
     - `parser.name` in `tcw/store/yaml_source.py`;
     - `StateFileProblem` in `tcw/errors.py`;
     - both `NotAMapping` messages in `tcw/store/fs.py`;
     - the `path:` and `stores:` lines of `tcw project info`.
3. **`_located`** (plan step 3). It uses `os.path.isabs`, and strips the
   project's root in every spelling it can take.
4. **The rest** (plan step 4):
   - A script found each f-string field in `tcw/` that formats a path-like
     name (`path`, `root`, `file`, `folder`, `target`, `where` and others).
     It passed 300 of them in 46 files through `path_text`.
   - Its output was then read. 26 of the rewrites built a value, not text
     for a person, and were reverted:
     - identifiers (`FullId.__str__`, `tcw://` links), migrate's planned
       relative paths and its comparison keys;
     - a `parent:` line, which names an id, not a folder;
     - `config_cli`'s YAML value lines;
     - a hook's label;
     - Jira wording that names a field;
     - the staging name `fetch_project` renames.
   - Fifteen fields that join or resolve a path (`root / SENTINEL`,
     `folder.resolve()`, `os.getcwd()`) were converted by hand, along with:
     - every `tcw -C <folder>` remedy;
     - the folder in migrate's B7 and B20;
     - the folders in the kept-answer message in `tcw/provision.py`;
     - the unreadable files in `validate`'s note.
   - Four places compared a path they formatted with a message. They now
     accept either spelling:
     - the configuration-problem prefix in `tcw/store/fs.py`;
     - `_config_message` in `tcw/validate.py`;
     - `check_after`'s A8 match in `tcw/migrate/execute.py`;
     - `_located`.
   - Tests that built the expected text with `str(tmp_path / …)` or
     `f"{path}"` now compare with `.as_posix()`: about 165 lines in 51
     files. Off Windows, `.as_posix()` is the same text, so the tests check
     there what they did before.
5. **Hand check** (plan step 5, AC1, AC2, AC6). It was run on Windows 11,
   with this branch's `tcw`, in a new repository:
   - `tcw work new "a b"` printed `created docs/work/2026-12-16-a-b/` and
     `wrote docs/work/2026-12-16-a-b/tcw-work-item.yaml`.
   - `tcw validate` printed:
     - `error: .tcw/tcw-config.local.yaml: id: a shared key; …`;
     - `error: docs/taxonomy/config.yaml: no longer read since TCW 2.5.0; …`.
   - `tcw work path 2026-12-16-a-b spec` and `tcw project path` printed
     `C:\Users\…\hand229\…`, native, as AC2 asks.
   - `tcw project info` showed `path: C:/Users/…/hand229` and each store
     with `/`.
   - `tcw project config --origin` showed
     `# refused: work.tags: [x] (shared key, .tcw/tcw-config.local.yaml)`
     and `name: Someone  # demo, user ../xdg229/tcw/config.yaml`.
6. **Documentation** (plan step 6):
   - the changelog entry, under `## Changed`;
   - the release note;
   - in S-12, the new requirement, and the known gap's count of failing
     Windows tests (about 250 now), which no longer names paths written
     with `/`.

   `tcw work docs` fires nothing else: no guide, README or skill shows a
   Windows path, and no key changed.

## Tests

- `tests/test_path_text.py`, 6 tests: AC3, AC4 and AC5.
  - The AC5 test was seen red (`C:/Users/…`) before `_located` changed.
- **Mutants:**

  | Mutant                                          | Red                                                                                                    |
  | ----------------------------------------------- | ------------------------------------------------------------------------------------------------------ |
  | `path_text` returns the text unchanged on win32 | 4 of 6 in `tests/test_path_text.py`                                                                    |
  | `Finding.__post_init__` does nothing            | `test_a_finding_names_its_file_with_slashes_on_windows`                                                |
  | `_located` tests a leading `/` again            | the AC5 test                                                                                           |
  | `project info` passes a reason through too      | `test_ac16_a_store_not_fetched_reads_its_reason` (seen before the fix)                                 |
  | `check_after` matches the native spelling only  | `test_tcw_4_reads_the_migrated_family` (seen before the fix)                                           |
  | the 26 reverted value rewrites                  | `test_config_show`'s round-trip tests, `test_manifest_worktree`'s `project path` and the `tcw -C` ones |

- **The full suite on Windows** (AC7), run with `pytest -n 10`, against
  TCW-230's run (`611 failed`):
  - result: `250 failed, 9658 passed, 177 skipped`;
  - no test fails that passed there, and 361 that failed there pass;
  - one more test was then fixed: `test_set_of_the_parent_the_view_does_not_show_is_refused`.
- **The 250 still failing** are left to TCW-231. They run POSIX shell
  scripts, the extensionless stand-in git, `$TCW_CONFIG_DIR` hooks,
  `chmod(0)` and symbolic links.
  - Six tests build a list by splitting a line at `:`, which a drive letter
    breaks (`test_migrate_extends`, `test_migrate_monorepo`).
  - `tests/move_stops.py` and `test_no_3x_inheritance` compare their own
    native paths.
  - `scripts/cut_version.py` prints `\` (`test_cut_version`).
  - None is a message of TCW's printed with `\` where the test expects `/`.
- **Other checks:**
  - `test_static_guards`, `test_subprocess_stdin`,
    `test_documentation_layout`, `test_tree_store_raises` and
    `test_path_text`: 137 passed;
  - `tcw validate`: 0 errors, 0 warnings, 0 unresolved;
  - Prettier: the three Markdown files pass.
- **macOS and Linux (AC8)** were not run here. `path_text` is the identity
  there, and every test change is `.as_posix()` on a POSIX path. CI runs it
  on push.

## Autonomous decisions

- **Which paths change** (spec, open question). The advisor, a read-only
  Opus `Plan` subagent, answered: "A, with changes".
  - Draw the line by reader, not by stream: text for a person uses `/`, and
    a value for a program stays native. `tcw serve`'s findings count as
    messages.
  - Fix `_located` with `isabs`.
  - Name the choke points: `parser.name`, `StateFileProblem`, `NotAMapping`,
    and migrate's `Report`, `Blocker` and `_shown`.
  - Correct the citation to `tcw/ids.py:44-45`.
  - Cover the rest of the about 240–271 candidate f-strings as best effort.

  All of it was adopted into the spec. Codex is not installed, so there was
  one advisor; its answer was weighed against the code.
- **The rewrite went beyond best effort.** A script touched every matching
  field, rather than only the ones a failing test showed. Each of its
  changes was then read, and those that built a value were reverted. A
  message found only by a test would have left most of them as they were.
- **`tcw -C <folder>` remedies use `/`.** It is a command a person copies,
  and Windows' `tcw` accepts `C:/…`. It is text for a person, not a value a
  program reads.
