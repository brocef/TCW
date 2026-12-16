# Implement round 2

Worked by hand on Windows 11, in a worktree with its own virtual environment,
on branch `fix/TCW-224-windows`, which then became `fix/TCW-224`; the `tcw`
CLI built from it did not drive the lifecycle. Review round 1 accepted the
item's own change. This round adds two things to the branch.

**Why these are here.** While this item was reviewed, the user asked that
every pre-existing problem found on the way be fixed now, folded into
whichever fix branch would reach `main` soon. Running this item's checks on
Windows found the problems below. None is part of TCW-224's spec; each is
recorded here, in the changelog entry and (where a user sees it) the release
note, so that review round 2 judges it.

## 1. `fix/TCW-223` and `main` merged in

- `fix/TCW-223` (`8b50dd67`). The two branches conflicted only in
  `AGENTS.md`, where each adds a paragraph to "Measuring the skill layer".
  Both are kept: TCW-223's sandbox paragraph, then this item's refusals
  paragraph. So `fix/TCW-224` now carries TCW-223's change, and is to be
  merged into `main` after `fix/TCW-223`.
- `main` at `edba3ef0` (the v4.4.0 cut). No conflicts.

## 2. Pre-existing problems fixed

Each one was seen failing before it was fixed.

1. **`tcw` crashed writing to a pipe or file on Windows** (`15a22709`).
   With stdout or stderr redirected, Python writes in the locale's code page
   (cp1252), so any output holding a character outside it (the `→` in every
   `tcw work stage prompt`, an item title with `é`) stopped `tcw` with
   `'charmap' codec can't encode`. `tcw/cli.py:run()` now calls
   `_write_utf8()` first, which reconfigures a stream not already UTF-8.
   `tests/test_output_encoding.py` runs `python -m tcw.cli` under
   `PYTHONIOENCODING` cp1252, ascii and unset; red first with the `charmap`
   error, green after. Checked live: a redirected
   `tcw work stage prompt implement` gives exit 0 and 225 lines with `→`.
2. **A `generate` hook that timed out crashed `tcw` on Windows**
   (`f3695424`, `852d39e3`). `_kill_group` called `os.killpg`, which Windows
   lacks: `AttributeError`, uncaught. Where it is missing, the hook's tree
   is ended with `taskkill /F /T` (stdin declared, as
   `test_every_subprocess_declares_its_stdin` requires) and the hook killed.
   New test `test_a_timed_out_hook_is_killed_where_there_are_no_process_groups`
   removes `os.killpg` and was red with the same `AttributeError`; a real
   2 s timeout through `run_generate` now reports
   `exceeded the 2s timeout (work.hooks.timeout)` after 3.2 s.
3. **`tcw serve` lost a refusal to a reset connection** (`a23bfb25`). A
   write refused before its body was read (Host, Origin, content type) left
   the body in the socket, or still arriving; the close reset the
   connection, and on Windows the client got `ConnectionAbortedError`
   instead of the 400 or 403. This is the
   `test_a_write_that_is_not_json_is_refused_and_creates_nothing` failure
   seen now and then on `main`. `_handle` now calls `_drop_unread_body()`
   before answering a failure, bounded at twice `MAX_BODY_BYTES` like the
   413. New test `test_a_refused_write_s_body_is_read_so_its_answer_arrives`
   (content type and Host) sends the headers, then the body half a second
   later as `http.client` can, then reads: red twice in a row with
   `WinError 10053` before, green after.
4. **The eval harness read and wrote files in the locale encoding**
   (`f3695424`, `71616ac6`). On Windows a seeded fixture failed its own
   `tcw work advance` (`review has no usable verdict`), erroring 82 tests
   on `main` and this item's six `grade.main` tests. Every `read_text`,
   `write_text` and `open` in `evals/grade.py`, `evals/seed_fixture.py` and
   `evals/run_evals.py` names `encoding="utf-8"`.
5. **Tests decoded a child's output in the locale encoding** (`852d39e3`).
   With item 1, `tcw` writes UTF-8, so a test decoding it as cp1252 read
   mojibake (`test_axis_procedures` `[capabilities]`, `test_procedure_verb`).
   Every call in `tests/` and `evals/` with `text=True` and no encoding now
   names `encoding="utf-8"`: 112 calls, found with the AST, not by line.
   `test_documented_cli_surface._help` runs `main()` directly, not `run()`,
   so its child calls `_write_utf8()` first.
6. **Tests that could not load or run on Windows.**
   - `tests/test_convert_records.py` and `tests/test_project_provision.py`
     called `os.geteuid()` at import; now only where it exists. Both files
     now load; 79 of their tests then fail on Windows, which is TCW-207's
     subject, not mended here.
   - `test_eval_files_changed`: the gitconfig names its ignore file with
     forward slashes (git reads a backslash as an escape); the carriage
     return file name test skips on Windows, which forbids it.
   - `test_eval_runner`: the two tests of the `tcw` trace skip on Windows,
     where `tcw` is an `.exe` launcher, not a script naming its Python, and
     where the harness cannot run anyway (no sandbox).

## 3. Review round 1's low findings

- Rule 4's order (refusals after the `ISOLATION` lines, before the
  assertions) and the 100-character cut on the input line are now pinned by
  `test_refusals_follow_the_isolation_lines_and_inputs_are_cut`.
  Mutation-checked: removing the input's cut, and moving the refusal loop
  above the `ISOLATION` loop, each turn it red for that reason.
- `AGENTS.md` now says each refusal is listed with "the call's input (a Bash
  call's command)".

## Checks

- **Full suite, bare `pytest -n 10`** on Windows 11, Python 3.12, no UTF-8
  mode, on this branch with `main` merged:
  `669 failed, 9203 passed, 167 skipped`, no errors. `main` (`edba3ef0`) on
  the same machine: `609 failed, 9027 passed, 165 skipped, 90 errors`.
  Compared test by test: no test fails here that passes on `main`, except
  the 79 in the two files that `main` cannot load (item 6); 90 of `main`'s
  failures and errors are gone. The suite is not Windows-clean on `main`
  (TCW-207); CI runs it on Linux.
- `tests/test_eval_grading.py`, `test_eval_fixture.py`,
  `test_eval_runner.py`, `test_eval_files_changed.py`,
  `test_eval_coverage.py`, `test_output_encoding.py`,
  `test_generate_hook.py` (7 failures, all on `main`: POSIX shell commands
  run through `shell=True`), `tests/serve` (12 failures, `main` 13).
- Prettier 3.10.2 `--check` on every changed Markdown file.

## Documentation

- The changelog entry gains `## Fixed` (items 1 to 3) and an `## Internal`
  line (items 4 to 6). They are under `upcoming/`, for 4.4.1, which nobody
  has cut yet.
- A release-note entry for items 1 and 2, which a user sees. Item 3 is not
  in it: the web app always sends JSON from loopback.
- No other entry fires. No document described the hook kill or the output
  encoding (searched).

`capabilities.yaml` still declares no change: these are fixes to behaviour
already described, on one platform.
