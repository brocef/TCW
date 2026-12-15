# Implement — round 1

Worked in a git worktree on branch `fix/TCW-204`, made from `main` at
`46b34486`. This item changes TCW's own code (`tcw/stdin.py`), so the
lifecycle was not driven with the `tcw` CLI from the changed checkout; the
ticket was not moved from here (the run's lead moves it).

**The Windows path is confirmed by simulation only.** Windows cannot be run
here. Every test of it runs on macOS pipes and files with `PeekNamedPipe`,
`msvcrt.setmode` and `_WINDOWS` replaced (`tests/stdin_windows_sim.py`).
The three tests that use the real `PeekNamedPipe` (AC 15) were written but
not run. The plan's Verification section is still to be done on a Windows
machine.

## What was done

### Step 1 — refuse unreadable input, on every platform

- Tests first, in `tests/test_stdin.py`: `test_a_failed_poll_is_refused`
  (with a bound of 0.3 s and with `TCW_STDIN_TIMEOUT=0`),
  `test_unreadable_is_a_valueerror`,
  `test_a_read_that_fails_after_bytes_is_refused`; and the result assertion
  of `test_a_closed_descriptor_yields_no_intake` and
  `test_a_descriptor_that_cannot_be_polled_is_not_read_blockingly` changed
  from `== ""` to `pytest.raises(StdinUnreadable)` (their names kept; the
  second's docstring extended).
- Seen red: first an import error (no `StdinUnreadable`); with the class
  alone, four failures, each for the reason the plan gives — the refusal
  tests "DID NOT RAISE" because `""` came back, and the read-failure test
  got the old "stopped after 5 byte(s)" stall message instead of "could not
  be read after".
- Then `tcw/stdin.py`: `StdinUnreadable(ValueError)`; `_unreadable(error,
  chunks)`, which raises `StdinUnreadable` before any byte and
  `StdinTruncated` after some; the loop's `except ... : break` now calls it;
  `StdinTruncated`'s docstring now names the handler in `tcw/cli.py`; the
  module docstring gains the fourth outcome. Commit `f4dafb70`.

### Step 2 — the Windows reader

- Tests first: `tests/stdin_windows_sim.py` (the simulation, also runnable
  as `tcw` for end-to-end tests), `tests/test_stdin_windows.py`, and
  `test_read_to_end_reads_a_real_file` in `tests/test_stdin.py`.
- Seen red: with empty placeholders for `_WINDOWS`, `_peek` and
  `_set_binary` (needed because `monkeypatch.setattr` refuses a name that
  does not exist), every simulated pipe, file and device test and every
  end-to-end test failed because the reader called `select` — the bug
  itself; the `_peek_handle` and `_read_to_end` tests failed with
  `AttributeError`. AC 12's test passed, as the plan expected.
- Then `tcw/stdin.py`: `_WINDOWS`, `_PEEK_INTERVAL` (20 ms), the codes 109
  and 536 with a comment on why 233 is absent; `_set_binary`,
  `_read_to_end`, `_peek_handle`, `_kernel32_peek` (explicit `argtypes`,
  `restype` `BOOL`, `WinDLL("kernel32", use_last_error=True)`, cached),
  `_peek`, `_peek_wait`, `_select_wait`; and in `read_piped_stdin` the
  Windows branch (`fstat`; a regular file is set to binary and read to its
  end; a non-pipe is not read; a pipe is set to binary and polled) ahead of
  the shared loop. `msvcrt` and `ctypes` are imported only inside the
  Windows functions. Commit `88fb3e60`.
- Checked separately: with `msvcrt`, `ctypes`, `ctypes.wintypes`, `fcntl`
  and `termios` all blocked from importing, `import tcw.stdin` succeeds on
  macOS, `_WINDOWS` is false, neither `ctypes` nor `msvcrt` is loaded, and a
  piped read returns its text. The stdin tests also pass under Python 3.11
  (56 passed, 6 skipped), the oldest version CI runs; `ctypes.wintypes`
  imports there off Windows, which `_peek_handle`'s tests need.
- `git grep -n "import select" tcw` shows only `tcw/stdin.py`.

### Step 3 — documentation

Every entry from `tcw work docs` was evaluated:

- `docs/guide/<topic>.md` — fired: `docs/guide/cli.md` says what happens
  when standard input cannot be read, how to send nothing (`< /dev/null`,
  `< NUL`, `$null | tcw …`), and that it is the same on all three systems.
- `docs/development/use-cases.md` — fired: an "Operating system" row in the
  dimensions table, a new `S-12 Operating system` (with its contents entry),
  its two known gaps marked "No item yet".
- `docs/changelogs/upcoming/<folder>.md` and
  `docs/release-notes/upcoming/<folder>.md` — fired: both written.
- `README.md`, `examples/<setup>/README.md`, `skills/<component>/SKILL.md`,
  `skills/configure/references/<document>.md`, `CONTRIBUTING.md`,
  `docs/development/documentation.md`, `docs/guide/jira.md` — did not fire;
  `git grep` finds no mention of the stdin bound, its warning or
  `TCW_STDIN_TIMEOUT` in any of them.

## Which test checks which criterion

| AC | Test |
| --- | --- |
| 1 | `test_stdin_windows.py::test_eof_returns_the_text` |
| 2 | `::test_nothing_arrives_proceeds_with_a_warning` |
| 3 | `::test_a_stalled_stream_is_refused` |
| 4 | `::test_a_slow_producer_within_the_gap_is_not_dropped`, `::test_total_duration_may_exceed_the_bound_if_the_gaps_do_not`, `::test_a_multibyte_character_split_across_writes_survives` |
| 5 | `::test_a_zero_bound_peeks_exactly_once` |
| 6 | `::test_a_regular_file_is_read_without_peeking`; `test_stdin.py::test_read_to_end_reads_a_real_file`; `test_stdin.py::test_a_regular_file_is_read_to_eof` (unchanged) |
| 7 | `::test_a_character_device_is_not_read` |
| 8 | `::test_peek_handle_*` (five cases) |
| 9 | `::test_a_listening_pipe_keeps_waiting` |
| 10 | `test_stdin.py::test_a_failed_poll_is_refused`, `::test_unreadable_is_a_valueerror`; `test_stdin_windows.py::test_a_failed_peek_is_refused` (both bounds), `::test_a_failed_setmode_is_refused`, `::test_a_failed_fstat_is_refused` |
| 11 | `test_stdin.py::test_a_read_that_fails_after_bytes_is_refused`; `test_stdin_windows.py::test_a_peek_that_fails_after_bytes_is_refused` |
| 12 | `::test_the_windows_path_is_never_taken_elsewhere` |
| 13 | every test in `test_stdin.py` and `test_stdin_cli.py` as at `90ce0fb3`, only the two named assertions changed |
| 14 | `::test_a_piped_comment_is_stored`, `::test_a_redirected_comment_is_stored`, `::test_a_piped_request_is_stored`, `::test_an_unreadable_stdin_creates_nothing` |
| 15 | `::test_real_pipe_eof`, `::test_real_pipe_held_open`, `::test_real_redirected_file` — **written, not run** (Windows only) |
| 16 | the documentation above |
| 17 | the suite result below |

## Test result

The whole suite, run from the worktree's root with its own environment
(`.venv/bin/pytest -q -x`, Python 3.14.6, macOS) at commit `88fb3e60`, which
holds all the code and tests:

```
9314 passed, 118 skipped in 1338.93s (0:22:18)
```

The documentation changes came after that run, so the documentation tests
were run again on them (`test_cli_guide`, `test_doc_samples`,
`test_doc_vocabulary`, `test_docs_describe_3_0`, `test_docs_describe_4_0`,
`test_documentation_config`, `test_documentation_layout`,
`test_documented_cli_surface`, `test_markdown_tables`,
`test_upcoming_entries`, `test_cut_version`, `test_shipped_text`):

```
1717 passed, 5 skipped in 44.69s
```

The stdin tests alone under Python 3.11: 56 passed, 6 skipped. CI runs on
Linux; this run was on macOS, and the simulation's `FIONREAD` and `select`
behave the same way on Linux pipes, but it was not run there.

## What the plan or spec got wrong

1. **Plan step 1's read-failure test could not fail the way it described.**
   With only `first` in the pipe, the reader's second `select` times out
   before a second `os.read` is attempted, so the stand-in that fails on the
   second read was never reached. The test now writes `first, then more` and
   the stand-in's first read takes 5 bytes, so the second read is attempted
   and fails; the assertions are the plan's.
2. **Plan step 2's prediction of how the new tests would first fail.** It
   expected `StdinUnreadable` (exit 1 end to end). In fact they first failed
   at setup, because `monkeypatch.setattr` refuses to set `_WINDOWS`,
   `_peek` and `_set_binary` before they exist; and with placeholders, with
   "the Windows path called select", because the plan's own `refuse_select`
   raises `AssertionError`, which the reader rightly does not catch. Both are
   red for the bug's reason.
3. **Replacing `tcw.stdin.os.fstat` (AC 10) replaces `os.fstat` for the
   whole process,** and pytest's own output capture calls it, so the test
   failed inside pytest. That test gives `tcw.stdin` a private `os` stand-in
   whose `fstat` fails instead. (The tests that replace `os.read` the same
   way are unaffected, but share the weakness.)
4. **The plan's end-to-end fixture runs `tcw` without saying how.** `tcw`
   has no `__main__`, so `python -m tcw` fails; the tests call
   `tcw.cli.main` through `python -c`, with this interpreter, so they run
   the checkout under test rather than whichever `tcw` is first on PATH.

No other departures: the design is the spec's as revised.

## Records changed

None. `capabilities.yaml` declares no capability changes (the spec says
why), and no taxonomy record changes.

## Rejections answered

None; this is the first round.

## Autonomous decisions

From the spec's "Autonomous decisions" (two advisors, the run's lead chose),
all followed:

| Question | Chosen | Why |
| --- | --- | --- |
| Read a regular file straight to its end on every platform, or on Windows only? | Windows only; `_read_to_end` tested directly on macOS and Linux. | `S_ISREG` does not guarantee an input that ends (Linux tracefs `trace_pipe`). |
| Is `ERROR_PIPE_NOT_CONNECTED` (233) the end of the text? | No: only 109 is the end; 233 is a read failure. | Treating 233 as the end could store a fragment as complete. |
| What does `ERROR_PIPE_LISTENING` (536) mean? | Treated as 0 bytes waiting. | A writer that has not connected has sent nothing yet; the bound decides. |
| Unreadable before any byte: warn and go on, or refuse? | Refuse with `StdinUnreadable`; `StdinTruncated` after bytes. | Going on silently loses text; refusing costs one rerun. |
| Set standard input to binary mode on Windows? | Yes, before either Windows read. | A text-mode read could pass the peeked count or stop at Ctrl-Z. |
| How to declare the `ctypes` call? | Explicit `argtypes`, `restype` `BOOL`, `use_last_error=True`, `get_last_error()` read immediately. | A default declaration can cut a 64-bit handle; a late read can report the wrong code. |
| Polling timing? | Monotonic clock; sleep `min(20 ms, time left)`; the gap restarts only after bytes; a wait of 0 peeks once. | `select`'s contract, expressed as a poll. |
| What may the Risks claim? | All three limits stated; QA says "confirmed by simulation only". | They are outside what the bound protects and the tests cannot show them. |
| Convert `\r\n` to `\n`? | No. | Converting on Windows only would make the platforms differ. |

Taken in this round, without the requester:

| Question | Options | Choice | Why |
| --- | --- | --- | --- |
| How to make the step 1 read-failure test reach a second read? | Replace `select` too; leave more bytes in the pipe | More bytes, first read takes 5 | Keeps the real `select` and real pipe, as the suite's rule asks. |
| How to make `fstat` fail for the reader only? | Patch `os.fstat` globally; give `tcw.stdin` a private `os` stand-in | Private stand-in | The global patch breaks pytest's capture. |
| How do the end-to-end tests run `tcw`? | `tcw` on PATH; `python -m tcw`; `python -c` calling `tcw.cli.main` | `python -c` with this interpreter | There is no `__main__`, and PATH may hold an installed release. |
| `_kernel32_peek` caching | Look up each call; cache in a module global | Cache, as the plan says | One `WinDLL` load per process. |
| Where `StdinUnreadable`'s and `_unreadable`'s exceptions chain | Plain raise; `raise ... from error` | `from error` | Keeps the original error in a traceback; the message is the same. |
