# Implement — round 1

The lifecycle was worked by hand: `tcw/` was being edited, so the `tcw` CLI
did not drive it (CLAUDE.md's exception). This run made no Jira change: the
ticket's move and the QA plan comment are left to the session that merges
this branch.

Before any code, the spec and plan were revised to the advisors' answers
(the notes at the top of each say what changed and why).

## What was done, by plan step

1. `tcw.exit.INTERRUPTED = 130`; a 130 row in `tcw --help`'s exit codes
   (`tcw/cli_help.py`), `docs/guide/cli.md`, the capability description
   `cli/rely-on-one-output-contract` (row and a sentence on the one line),
   and `skills/work/references/commands.md`. Tests first:
   `test_each_table_has_a_row_for_130` (3 cases) and a 130 assertion in
   `test_top_level_help_carries_the_exit_codes_and_the_stream_rule`; all 4
   red for a missing row, green after.
2. `tcw.cli.main` catches `KeyboardInterrupt` around argument parsing and
   dispatch, prints `<command>: interrupted` (`tcw: interrupted` before the
   command line is read), sets the module flag `_interrupted`, and returns
   130. New `tcw.cli.run`, the console entry point: it calls `main` and,
   when the flag is set, flushes both streams, restores the default SIGINT
   handler and sends SIGINT to its own process. `pyproject.toml` now has
   `tcw = "tcw.cli:run"`, and `python -m tcw.cli` calls `run()`. The venv
   was reinstalled; `.venv/bin/tcw` calls `run`. Tests in the new
   `tests/test_interrupt.py`: before the change the in-process tests stopped
   pytest itself with the escaping `KeyboardInterrupt`, the `run` tests
   failed with "no attribute 'run'", the entry-point test with
   `'tcw.cli:main' == 'tcw.cli:run'`, and the real-interrupt test with a
   traceback ending in `KeyboardInterrupt`.
3. `tcw serve`: SIGTERM raises the new `_Terminated(BaseException)` through
   `_terminate` (was `_interrupt`, raising `KeyboardInterrupt`), still
   `stopped` and exit 0; `KeyboardInterrupt` is no longer caught and leaves
   through the `ExitStack`. New tests `test_ctrl_c_ends_by_sigint_with_one_line`
   (red: return code 0 and `stopped`) and
   `test_an_interrupt_leaves_serve_and_closes_the_port` (red: did not raise);
   `test_the_url_is_flushed_before_serving` and `_raise` now raise
   `_Terminated`. `test_stdout_is_the_url_alone_and_sigterm_exits_0`
   unchanged and passing.
4. `run_generate` kills the hook's process group on any `BaseException`
   while it waits, waits up to one second for it, and raises again. Test
   `test_a_real_interrupt_kills_a_running_generate_hook` was red after
   step 2 for the intended reason ("the hook 59883 is still running"),
   green after.
5. Documentation sync: `docs/guide/web-viewer.md` (what Ctrl-C and SIGTERM
   each do), S-8's known gaps in `docs/use-cases.md`, and both upcoming
   entry files. `README.md` only points to `docs/guide/cli.md` for exit
   codes: no change. No `SKILL.md` describes how a command ends on Ctrl-C
   (`grep -rn -i "ctrl-c\|interrupt" skills/` finds only the unrelated
   pause skill). Jira-Change and Configuration-Key-Change do not fire: no
   ticket behavior and no configuration key changed.

## Test results (run in this session)

- `.venv/bin/pytest -q tests/test_interrupt.py tests/serve/test_process.py
  tests/test_exit_code_tables.py tests/test_cli_guide.py
  tests/test_cli_handler.py tests/test_cli_help_standard.py
  tests/test_generate_hook.py tests/test_store_editor.py`: 117 passed in
  12.01s.
- `.venv/bin/pytest -q tests/test_capabilities_rm.py tests/test_cli_contract.py`
  (the other files reading the help text or the command list): 127 passed,
  1 skipped.
- The signal tests (`tests/test_interrupt.py tests/serve/test_process.py`)
  10 times in a row: 20 passed each time (3.3-3.6s); then 5 times more
  with eight busy-looping processes loading the machine: 20 passed each
  time (4.2-4.5s).
- `.venv/bin/tcw validate`: 0 errors, 0 warnings, 0 unresolved.
- The whole suite was not run here; the main session runs it on the merged
  result.
- By hand, with the installed console command (`.venv/bin/tcw`): a bash
  loop `for i in 1 2 3; do sleep 30 | TCW_STDIN_TIMEOUT=60 tcw work new
  "QA check"; echo "status ..."; done; echo loop-finished`, sent SIGINT to
  its process group after 3 seconds. bash's return code -2 (it died of
  SIGINT too), standard output empty (the loop stopped: no `status` line,
  no `loop-finished`), standard error exactly `tcw work new: interrupted`,
  and `tcw work list` empty afterwards. A real key press in a terminal was
  not possible in this run; the QA plan keeps it.

## What the plan or spec got wrong

- The spec chose a normal exit with 130 and claimed that an interactive
  shell loop stops either way. Wrong, as an advisor showed: a loop carries
  on after a child that exits 130 normally. Replaced by death by SIGINT
  through `run` (both documents revised).
- With death by SIGINT, the spec's "standard output is not specially
  flushed" no longer held: a process killed by a signal does not flush
  Python's buffers, so `run` flushes both streams first
  (`test_run_ends_the_process_by_sigint_after_an_interrupt` checks that
  output printed before the interrupt arrives).
- `run` cannot tell an interrupt from the number 130 alone, so `main`
  records it in a module flag, reset on every call
  (`test_main_reports_no_interrupt_when_none_happened`).
- The plan named `tests/test_cli_handler.py` nowhere but the brief asked
  for it; it passes unchanged. The `generate` hook's own tests are in
  `tests/test_generate_hook.py`, also unchanged and passing.

## Records changed

- Changed description: `tcw.capabilities/cli/rely-on-one-output-contract`
  (a 130 row and the one-line sentence), as `capabilities.yaml` declares.
- No taxonomy change.

## Rejections answered

None (first round).

## Autonomous decisions

- Q1, Ctrl-C on `tcw serve`: both advisors said it should end as an
  interrupt like every other command; chosen. Ctrl-C prints
  `tcw serve: interrupted` and dies by SIGINT; SIGTERM keeps `stopped` and
  exit 0 through its own exception, `_Terminated`.
- Q2, how an interrupted command ends: Codex favored a normal exit with 130;
  the second advisor favored death by SIGINT and showed in a bash loop that
  only death by SIGINT stops the loop; chosen: death by SIGINT, because
  `tcw` already died of SIGINT and a normal exit would change what loops,
  `xargs` and `make` do. `main` still returns 130, since the suite and the
  eval harness call it in-process, and the new console entry point `run`
  re-sends SIGINT.
- Mine: `main` signals the interrupt to `run` through a module flag rather
  than the code 130 alone, so a 130 from anywhere else is never turned into
  a signal.
- Mine: `run` flushes standard output and standard error before killing
  itself, ignoring a closed pipe, so what the command had printed is not
  lost.
- Mine: the test names that said "130" for a real process say "sigint"
  instead (`test_a_real_interrupt_during_advance_ends_with_one_line_and_sigint`,
  `test_ctrl_c_ends_by_sigint_with_one_line`); the plan was updated to match.
- Mine: three tests the plan did not name were added to
  `tests/test_interrupt.py`: the flag reset, `run` exiting normally when
  `main` was not interrupted, and the console entry point being `run` in
  both `pyproject.toml` and `python -m tcw.cli`.
