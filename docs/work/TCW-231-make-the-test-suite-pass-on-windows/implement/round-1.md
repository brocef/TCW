# Implement round 1

This work was done by hand on `fix/windows-sweep`, with TCW-233 and TCW-234,
which hold the product changes this triage found (CLAUDE.md: TCW's own
code is being changed).

## What was done

1. **The three triage patches were applied** (plan step 1).
   - The stores patch's last file held mis-encoded context; its one change
     (`encoding="utf-8"` in `tests/test_validate.py`) was made by hand.
   - So were the hunks that collided with TCW-229 round 2 or with each
     other: `test_migrate_extends`'s A8 split, `test_project_provision`'s
     ac19 expectation, `move_stops.py` and `test_stale_progress_advice.py`.
     The latter keeps the stores version, which quotes for cmd as
     TCW-234's advice does.
2. **The helpers were merged** (plan step 2).
   - `tests/shell_support.py` has:
     - `hook_command` and `python_command`, which quote for `sh`, since
       TCW-233 runs every binding in `sh`;
     - `shell_command`, for the system's own shell, which TCW-234's advice
       is compared with;
     - `sh_path`.
   - The stores patch had written bindings for cmd; under TCW-233 they are
     quoted for `sh`.
   - `tests/_gitbash.py`'s path helper is now `msys_path`, since it returns
     `/c/…`.
   - `tests/removal.py` keeps `remove_tree`.
   - A Python program in a hook names its file with `as_posix()`, because
     Git's `sh` hands `\\` to a native program as `\`.
3. **Product hunks** went to TCW-233 and TCW-234, or were dropped where
   TCW-229 round 2 had already made them: the three `path_text` sites, and
   the unreadable-items join, which `readable` already converts.
4. **`tests/test_shipped_text.py`** allows TCW-233's sentence naming "the
   `sh` that Git for Windows installs" in `skills/configure/references/work.md`,
   with its reason, as the other entries do.
5. **The environment.** The worktree has a second virtual environment,
   `.venv-pip`, made with `python -m venv`, so that `test_shipped_prompts`
   can build a wheel with pip (uv's venv has none). It is excluded through
   `info/exclude`, not `.gitignore`.

## Tests

- **The full suite on Windows** (AC1), `pytest -n 10` from `.venv-pip`:
  `1 failed, 9919 passed, 196 skipped`. The one failure was
  `test_no_shipped_text_names_git[…work.md]`, from TCW-233's wording. It was
  fixed (step 4), and `tests/test_shipped_text.py` gives 257 passed.
- The run before it, in the uv venv while a reviewer ran its own suite on
  the same machine, gave 6 failures, all explained:
  - `test_shipped_prompts`, which needs pip;
  - three `test_security` tests, aborted connections under the load, which
    pass alone and in the quiet run;
  - two hook tests, which needed `as_posix()` (step 2).
- **Skips only Windows takes, added here** (AC2), each with a reason that
  names what Windows lacks:

  | Test                                                     | Reason                                                       |
  | -------------------------------------------------------- | ------------------------------------------------------------ |
  | `serve/test_process` ×3, `serve/test_no_process` ×1      | no `pgrep`; SIGTERM is TerminateProcess; no SIGINT to one child |
  | `test_capabilities_rm`, `test_literal_store_names`       | a Windows file name cannot hold `*`                          |
  | `test_config_environment` (`TCW_user_NAME__APP`)         | Windows environment names ignore case                        |
  | `test_convert_records`, `test_project_provision` ac24    | a folder's mode does not stop writing or listing             |
  | `test_store_editor`, `work/test_review_findings`         | Windows keeps no permission bits but read-only               |
  | `work/test_move` ac11                                    | a read-only folder does not refuse writes (`every_stop` covers it) |
  | `test_project_provision` ac36_d                          | Windows resolves `..` before it follows a link               |
  | `test_generate_hook` grandchild                          | `os.kill(pid, 0)` ends a process; the Windows kill test covers it |
  | `test_stdin` ×3                                          | `select` is not used on Windows; a socket is not a C runtime descriptor |

  The skips that were there before (process groups, symbolic links, the
  eval harness's sandbox, `test_stdin_windows`' simulation) are unchanged.
- **macOS** (AC3) is the Mac session's to run, since CI does not run
  branches. Off Windows, every change is either `.as_posix()` on a POSIX
  path, a helper that returns today's value, or a skip gated on `win32`.
- **S-12** (AC4) is updated.

## Autonomous decisions

- **Split the TCW bugs into TCW-233 and TCW-234** rather than fix them here,
  as this ticket's request asks.
- **Keep POSIX shell in the hook tests**, quoted for `sh`, rather than the
  stores agent's cmd-quoted Python one-liners. Under TCW-233 a binding is
  `sh` on every system, so the tests keep checking what they checked on
  macOS.
- **No advisor was consulted.** Each fix was verified by running it; no
  choice was open.
