---
verdict: rejected
judges: 3
---

# Review round 3

A multi review of implement round 3, run by the Mac session (Brian, 2026-12-16: "You can do the review stage yourself with multi-reviews"). TCW-229's five commits were cherry-picked onto main `a523e62b` to give the item alone (HEAD `c144d427` in a scratch worktree), and reviewed as `origin/main..HEAD`. Three sources: an adversarial-code-reviewer subagent, which ran the full suite on macOS (9960 passed, 132 skipped, 0 failed) and simulated Windows by setting `sys.platform`; Codex (`codex exec`, header `sandbox: read-only`, tree unchanged); and the local model (`bllm`, one slice on output.py, provision.py, fs_backend.py and cli.py). Every finding below was checked against the code.

## What holds

- Off Windows `path_text` returns its input unchanged, and `_located`'s `os.path.isabs` is `startswith("/")` on POSIX, so macOS and Linux output cannot change. The suite confirms it.
- Round 3 answers review round 2's findings 2, 3 (the sites it named), 4 and 5, and finding 1's `extends` message.
- No `path_text` result is written to a file, passed to a subprocess, or put in a `--json` path field. The comparisons and deduplication keys that see a converted `where` work in either spelling on Windows.

## Findings that belong to this change

1. **The override line, `tcw/cli.py:324-325`, stays native on a false premise** (adversarial reviewer, confirmed). Round 3 says the locator is the variable's value as the user set it. But `_resolve_override` (`tcw/store/project.py:1508-1512`) expands it, joins it to the current folder and resolves it, so it is an absolute path TCW computed. In one `tcw validate` run on Windows the override line prints `C:\…\x`, and the finding about the same folder prints `C:/…/x`. Use `path_text(override.locator)`.
2. **Messages in `tcw/provision.py` still mix separators, the defect this item exists to fix** (adversarial reviewer and the local model, confirmed):
   - `:121`: `f"{asker}/.tcw/tcw-manifest.local.yaml"` prints `C:\repos\core/.tcw/…` in the same sentence as `tcw -C C:/repos/core`. `tests/test_project_provision.py:547` expects that mixed spelling, so it passes on Windows because of the bug.
   - `:156` and `:170`: `'{owner}'`, where `owner = Path(placement.owner)`, sits beside paths that are converted.
3. **Windows behavior has almost no test that fails on macOS or Linux** (adversarial reviewer, confirmed). CI is Ubuntu only. Removing the conversion from any of these leaves every test green: `shown`, `StateFileProblem`, the YAML parser's file name, `NotAMapping`, `Report` and `Blocker.__post_init__`, and `_config_message`'s prefix at `tcw/validate.py:328`. `test_a_config_error_loses_the_file_name_its_finding_gives` cannot fail on POSIX, because a POSIX temporary path holds no `\`. Add unit tests that set `sys.platform` to `win32`, as `tests/test_path_text.py` does, with inputs that hold `\`. For example, `StateFileProblem("a\\b", "x")` gives `"a/b: x"`, and a `Report` with `where="a\\b"` gives `"a/b"`.

## Low, fold in

- `tcw/work/fs_backend.py:108` applies `path_text` to the whole `where`, which includes the state-file key as written. With `sys.platform = "win32"`, a key `a\b` prints as `a/b`. Codex and the adversarial reviewer both found this. Drop the outer call; the path is already converted on `:107`.
- Two "must not appear" assertions can no longer fail on Windows, because they build a `\` spelling TCW no longer prints: `tests/test_project_provision.py` ac27 and ac32. Use `.as_posix()`, as their positive neighbours do.
- Release notes and changelog:
  - Say what someone parsing TCW's output on Windows will see. `tcw validate`'s standard-output findings change, from `\` to `/`, and absolute paths inside the project become relative. So do `tcw project info`'s `path:` line and the `where` of `tcw serve`'s findings.
  - "About 300 messages" overstates it: there are about 237 call sites.
  - The `--json` claim holds for path fields only; message text inside `--json` now carries `/`.
- `path_text` still wraps text that is not a path, with no change in output today: `tcw/store/base.py:1703-1742` and `:1788-1829`, `tcw/migrate/legacy.py:632-724`, `tcw/provision.py:570`'s outer call, and `tcw/work/resolve.py:363`. One case is more than noise: `tcw/store/fs.py:4416` and `:4685-4695` quote `declaration.path`, the configuration text as written, so `path: trees\work` is quoted as `'trees/work'`. That goes against the spec's non-goal of leaving a quoted configuration value as written.
- `Finding` and `Report` convert `where` when they are built (Codex). That is harmless on Windows, but say in their docstrings that `where` is display text.
- Unused imports of `path_text` in `tcw/capabilities/cli.py:26` and `tcw/serve/records.py:26`, which round 3 says it removed. There are also repeated local imports in `tcw/findings.py` and `tcw/cli.py:349`.

## Rejected

- **The `tcw -C <folder>` advice uses `/` on Windows** (Codex). Round 3 keeps a `-C` argument the user typed native. These lines are advice that names a folder TCW computed. `tcw` reads `C:/work/project` correctly, so the advice works when pasted.

## Needs a separate change

- Windows in CI (TCW-207). Until then, the simulated-Windows unit tests in finding 3 are the only guard.

## Where this stops

This is the third rejection. Findings 1 and 2 are messages round 3 should have converted. Finding 3 adds tests that pin what the item already does. None is a hole in a previous round's fix. A fourth round that answers these three, plus the low items it can, should be the last. If it answers them, it is accepted without a fresh full review: the reviewer checks those findings and runs the suite.
