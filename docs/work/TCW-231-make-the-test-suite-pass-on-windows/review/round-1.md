---
verdict: rejected
judges: 1
---

# Review round 1

A multi review of implement round 1, run by the Mac session (Brian, 2026-12-16: "You can do the review stage yourself with multi-reviews"), on `1cd5aeb4..6faa380b`. It drew on four sources: an adversarial-code-reviewer subagent (read-only; it ran 14 related test files on macOS, 313 passed and 7 skipped, and probed the quoting and timing by hand); Codex (`codex exec`, header `sandbox: read-only`, tree unchanged); the local model (`bllm`, two slices, each with its own contract); and the Windows session's own read-only reviewer, whose report was taken as a fourth input. Every finding below was checked against the code before it was accepted. The full suite on Windows reports 0 failures; that was not re-run here.

## What holds

- Every new `skipif` is for Windows only, or for everything except Windows on the new Windows tests. None skips on every platform (my reviewer, checked every one).
- `_shell_path` and `pwd -P`, `parts[-2:]` and the `resolve()` helper are as strict as before on macOS, or stricter.

## Findings that belong to this change

1. **`tests/work/test_advance.py:352` weakens the check on macOS and Linux** (Windows reviewer, confirmed in the diff). It now compares `cd "$TCW_ITEM_PATH" && pwd -P` on every system, so a wrongly formed `TCW_ITEM_PATH` that resolves to the same folder passes. Keep the exact string comparison off Windows.
2. **`tests/test_store_bounds.py`'s links now use native separators** (Windows reviewer). This removed the only coverage of a link target written with `/`, which is what TCW-234's walk fix guards. Answer it together with TCW-234 finding 4.
3. **`tests/shell_support.py:30`: the docstring holds the invalid escape `\``** (my reviewer, confirmed: `python -W error` refuses to compile it). It warns on every run, and becomes an error in a later Python. Make it a raw docstring.

## Low, fold in if convenient

- `tests/test_unpushed_version_script.py:49` dropped the `st_mode & 0o111` check off Windows. Keep it under `os.name != "nt"`, as `test_remote_session_setup` does.
- The implement round says every change is `as_posix`, a helper or a skip. But several `sh` hooks became Python one-liners: `test_cli_contract::test_hooks`, `test_require_artifact`, `test_run_in_folder` and `test_project_files_cli`'s `CONFIG_DIR`. Correct the round. `test_hooks` no longer checks shell variable expansion on macOS, though other tests do.
- `_posix_sh()` is unused in `test_stale_progress_advice.py:315`.
- `test_migration_guide_4_0.py:241` leaks a `mkdtemp` folder per call.
- Script tests run `[BASH, script]`, which is `/bin/bash` 3.2 on a Mac, rather than the shebang's `env bash`.

## Needs a separate change

- `CONTRIBUTING.md`: how to run the suite on Windows (optional).
