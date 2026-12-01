# Plan — An interrupted tcw command (Ctrl-C) prints a Python traceback

Follows [the spec](../spec/spec.md); "AC n" is its acceptance criterion n.
Written in an autonomous run; the decisions taken in the requester's place
are in the spec's Design, each marked **Decision**.

**Revised at implementation.** The advisors settled the spec's open
questions (see the note at the top of the spec): Ctrl-C on `tcw serve` is an
interrupt like any other (unchanged here), and the process now ends by
SIGINT rather than with a normal exit 130. Step 2 gains a console entry
point, `run`, that does that; the tests that start a real process assert a
return code of `-signal.SIGINT` where this plan first said 130; in-process
tests of `main` still assert 130.

This item changes TCW's own code, so from step 1 on the lifecycle is worked
by hand (this repository's `CLAUDE.md`, "do not drive the lifecycle with the
`tcw` CLI while TCW's own code is being changed"): move the ticket to
`implement` before step 1, and do the checks a move would have run yourself.

Every step writes its tests first, runs them to see them fail for the reason
expected, then makes the change; the whole suite passes at the end of each
step. Run the tests as CI does, with bare `pytest`.

## Step 1 — the exit code, documented where the codes are listed

Changes:

- `tcw/exit.py`: add `INTERRUPTED = 130`, commented "stopped by an interrupt
  (Ctrl-C): 128 plus the number of SIGINT, 2, as shells report it".
- `tcw/cli_help.py`, `EXIT_CODES`: add a line
  `  130  interrupted: stopped by Ctrl-C`.
- `docs/guide/cli.md`, the table under `## Exit codes`: a row `130`,
  meaning "Interrupted: the command was stopped by Ctrl-C (SIGINT).",
  examples "Ctrl-C pressed while a command waits on piped input or on a hook,
  or while `tcw serve` is serving. Standard error says
  `<command>: interrupted`. What the command had already written stays."
- `docs/capabilities/cli/rely-on-one-output-contract/description.md`: a row
  `130 | interrupted: the command was stopped by Ctrl-C` in its table, and in
  the "Standard error" paragraph, after the sentence on error lines: "A
  command stopped by Ctrl-C prints one line, `<command>: interrupted`, and no
  traceback." This is the record change `capabilities.yaml` declares; it is a
  repository file, edited directly (there is no `tcw capabilities` verb that
  replaces a body).
- `skills/work/references/commands.md`, its `## Exit codes` table: a row
  `130 | interrupted by Ctrl-C; whatever the command had done before it stays`.

Tests first:

- `tests/test_exit_code_tables.py`: add
  `test_each_table_has_a_row_for_130` (parametrized over `TABLES`): the row
  `130` exists and contains `interrupt`.
- `tests/test_cli_help_standard.py`,
  `test_top_level_help_carries_the_exit_codes_and_the_stream_rule`: also
  assert a line matching `^\s+130\s+interrupted`.
- `tests/test_cli_guide.py::test_the_exit_table_has_one_row_per_code` needs no
  change: it fails once `INTERRUPTED` exists without the guide's row, which is
  the check that the row was added.

Done when: those tests pass (AC 6, documentation part).

## Step 2 — one handler in `main`

Tests first, in a new file `tests/test_interrupt.py`:

- `test_main_turns_an_interrupt_into_one_line_and_130(monkeypatch, capsys, tmp_path)`:
  `monkeypatch.chdir(tmp_path)`; replace `tcw.cli._dispatch` with a function
  that `os.chdir`s somewhere else and raises `KeyboardInterrupt`; call
  `main(["work", "list"])`. Assert it returns 130, `capsys` standard error is
  exactly `"tcw work list: interrupted\n"`, standard output is empty, and
  `os.getcwd()` is `tmp_path` again (AC 5).
- `test_an_interrupt_before_the_command_line_is_read_says_tcw`: replace
  `tcw.cli.build_parser` with a function that raises `KeyboardInterrupt`;
  `main(["work", "list"])` returns 130 and standard error is exactly
  `"tcw: interrupted\n"` (AC 5).
- `test_a_real_interrupt_during_advance_ends_with_one_line_and_sigint(tmp_path)`
  (AC 1), using a helper `_interrupted(argv, cwd, ready)` defined in the same
  file:
  - Project: `make_project(tmp_path, "p", config={"stages": {"spec": {"pre":
    [{"command": f"printf %s $$ > {tmp}; mv {tmp} {ready}; exec sleep 60"}]}}})`
    from `tests/work/projects.py`, where `ready = tmp_path / "ready"` and `tmp`
    is a sibling name. The `mv` makes the file appear complete in one step.
  - Item: `python -m tcw.cli work new Thing` run in the project with
    `stdin=subprocess.DEVNULL` and `TCW_STDIN_TIMEOUT=0`; take the identifier
    from its standard output. It starts at `request`; its next stage is
    `spec` (checked by hand with `--dry-run` while writing this plan).
  - `_interrupted`: `subprocess.Popen([sys.executable, "-m", "tcw.cli", *argv],
    cwd=cwd, stdin=DEVNULL, stdout=PIPE, stderr=PIPE, text=True,
    process_group=0)` (its own process group, like a terminal's foreground
    job; `process_group` needs Python 3.11, the project's floor). Poll every
    50 ms until `ready` exists, failing with the child's output if the child
    exits first or 60 seconds pass. Then `os.killpg(child.pid, SIGINT)`, the
    same thing a terminal's Ctrl-C does, and `communicate(timeout=60)`. In a
    `finally`, if the child is still running, `os.killpg(child.pid, SIGKILL)`
    and reap it. Return the exit code, standard output and standard error.
  - Assert: return code `-signal.SIGINT` (the process died of SIGINT);
    standard output `""`; the last line of standard
    error is `tcw work advance: interrupted`; neither `Traceback` nor
    `KeyboardInterrupt` appears in standard error; `tcw work show <item>`
    still says `stage: request`.
  - There is no fixed sleep anywhere: the test waits for the hook to say it
    is running, which keeps it reliable on a loaded machine.

Change, `tcw/cli.py`, `main`:

```python
def main(argv: list[str] | None = None) -> int:
    command = "tcw"
    start = os.getcwd()
    try:
        argv = list(sys.argv[1:] if argv is None else argv)
        args = build_parser().parse_args(argv)
        command = getattr(args, "_command", "tcw")
        code = _dispatch(args, command)
        sys.stdout.flush()            # (existing comment kept)
        return code
    except KeyboardInterrupt:
        # Ctrl-C: one line, no traceback, and the shell's code for it
        # (TCW-139). Whatever the command had written stays.
        print(f"{command}: interrupted", file=sys.stderr)
        return INTERRUPTED
    except BrokenPipeError:
        ...                           # unchanged
    finally:
        os.chdir(start)
```

`start = os.getcwd()` moves above the `try` before argument parsing, so the
`finally` has it whatever happens; the `except KeyboardInterrupt` sits before
`except BrokenPipeError` (they never overlap; the order is for reading).
Import `INTERRUPTED` from `tcw.exit`. Update `_dispatch`'s docstring to say an
interrupt is left to `main`, as a closed standard output already is.

`main` also records that it ended because of an interrupt, in a module flag
reset at its start. A new function `run()`, the console entry point:

```python
def run() -> None:
    code = main()
    if _interrupted:
        # flush stdout and stderr (a closed pipe is ignored), then end the
        # way Python does after an unhandled KeyboardInterrupt
        signal.signal(signal.SIGINT, signal.SIG_DFL)
        os.kill(os.getpid(), signal.SIGINT)
    sys.exit(code)
```

`pyproject.toml`'s `tcw = "tcw.cli:main"` becomes `tcw = "tcw.cli:run"`, and
`if __name__ == "__main__"` calls `run()`. Reinstall the editable install
after the change (`pip install -e .`).

Two more tests in `tests/test_interrupt.py`:

- `test_run_ends_the_process_by_sigint_after_an_interrupt`: in a child
  Python process, replace `tcw.cli.main` with one that sets the flag and
  returns 130, call `run()`; the child's return code is `-signal.SIGINT`.
- `test_run_exits_normally_when_main_was_not_interrupted`: the same with a
  `main` that returns 130 without the flag; the child exits 130.

Done when: the five tests pass. AC 1 and AC 5.

## Step 3 — `tcw serve`: Ctrl-C and SIGTERM part ways

Tests first, in `tests/serve/test_process.py`:

- New `test_ctrl_c_ends_by_sigint_with_one_line(project, tmp_path)` (AC 2): start
  with the existing `_launch(project, tmp_path, "--port", "0")`, read the URL
  with `_first_line`, `process.send_signal(signal.SIGINT)`,
  `communicate(timeout=20)` (kill on timeout, as `_stop` does). Assert
  return code `-signal.SIGINT`, standard output `""` after the URL line, standard error exactly
  `"tcw serve: interrupted\n"`.
- New `test_an_interrupt_leaves_serve_and_closes_the_port(project, monkeypatch, capsys)`
  (AC 2, in process): replace `TcwServer.serve_forever` with a function that
  records `self.server_port` and raises `KeyboardInterrupt`; assert
  `server.serve(project, port=0, open_browser=False)` raises
  `KeyboardInterrupt` (`pytest.raises`), standard error is `""`, and
  `socket.create_connection(("127.0.0.1", port), timeout=2)` raises
  `ConnectionRefusedError`.
- Change `test_the_url_is_flushed_before_serving`: its `forever` raises
  `server._Terminated()` in place of `KeyboardInterrupt`; it still expects
  return 0 and `"stopped\n"`.
- Change `_raise` (used by `test_the_browser_opens_unless_no_open`) to raise
  `server._Terminated()`.
- `test_stdout_is_the_url_alone_and_sigterm_exits_0` stays exactly as it is
  (AC 3).

Change, `tcw/serve/server.py`:

- Add `class _Terminated(BaseException)`, docstring: "SIGTERM: a request to
  stop, answered with `stopped` and exit 0. A `BaseException`, like
  `KeyboardInterrupt`, so nothing on the way out of `serve_forever` catches
  it."
- `_interrupt` (rename it `_terminate`) raises `_Terminated`.
- In `serve`, `except KeyboardInterrupt: pass` becomes
  `except _Terminated: pass`; `print("stopped", ...)` and `return 0` stay.
  `KeyboardInterrupt` now leaves through the `with ExitStack()` block, which
  closes the server and restores the SIGTERM handler, and `main` prints the
  line.
- `serve`'s docstring: "Serve until SIGTERM, which ends with `stopped` and
  exit 0, or Ctrl-C, which is left to `tcw.cli.main` (an interrupt, status 130 in a shell)."

Done when: the serve tests pass. AC 2 and AC 3.

## Step 4 — a `generate` hook dies with the command

Test first, in `tests/test_interrupt.py`:

- `test_a_real_interrupt_kills_a_running_generate_hook(tmp_path)` (AC 4):
  project from `make_project` with `config={"stages": {"spec": {"prompt":
  [{"generate": f"printf %s $$ > {tmp}; mv {tmp} {ready}; exec sleep 60"}]}}}`;
  an item made as in step 2; run `_interrupted(["work", "stage", "prompt",
  "spec", <item>], project, ready)`. Read the process number from `ready`.
  Assert return code `-signal.SIGINT`, the last line of standard error is
  `tcw work stage prompt: interrupted`, and that within 10 seconds
  (polling `os.kill(pid, 0)` every 50 ms) it raises `ProcessLookupError`.
  Because the hook runs in its own session, the group SIGINT never reaches
  it: only the change below can make this pass, which is the point of the
  test. Confirm while writing it that it fails today with the hook still
  alive (Reproduction 3 in the spec), and kill the leftover `sleep` in the
  test's `finally` with `os.kill(pid, SIGKILL)`, ignoring
  `ProcessLookupError`, so a failing run leaves nothing behind.

Change, `tcw/work/generate.py`, `run_generate`: wrap the `while True` wait
loop (lines 148-164 at `83b64925`) in

```python
    try:
        while True:
            ...                       # unchanged
    except BaseException:
        # An interrupt (Ctrl-C) while waiting. The hook has its own session,
        # so the terminal's interrupt never reached it: kill it, and what it
        # started, before the interrupt goes on to `tcw.cli.main` (TCW-139).
        _kill_group(proc)
        try:
            proc.wait(timeout=1)
        except BaseException:
            pass
        raise
```

Done when: the test passes. AC 4.

## Step 5 — Documentation Sync

Run the `documentation-sync` skill; the entries expected to fire, from
`tcw work docs`:

- **Any-Code-Change** — write
  `docs/changelogs/upcoming/TCW-139-an-interrupted-tcw-command-ctrl-c-prints-a-python-traceback.md`:
  `## Added`: `tcw.exit.INTERRUPTED = 130`, the row in `EXIT_CODES`, and
  `tcw.cli.run`, the console entry point.
  `## Fixed`: `tcw.cli.main` catches `KeyboardInterrupt` around argument
  parsing and dispatch, prints `<command>: interrupted` and returns 130, and
  `run` then ends the process by SIGINT;
  `run_generate` kills the hook's process group when interrupted while it
  waits. `## Changed`: `tcw serve` tells SIGTERM (`_Terminated`, `stopped`,
  exit 0) from Ctrl-C (left to `main`, exit 130); before, both were
  `stopped`, exit 0.
- **Public-API** — write
  `docs/release-notes/upcoming/TCW-139-an-interrupted-tcw-command-ctrl-c-prints-a-python-traceback.md`,
  under `## Fixes`: pressing Ctrl-C during any `tcw` command now prints one
  line, such as `tcw work advance: interrupted`, instead of a Python
  traceback, and exits with code 130; a prompt-generating script still
  running at that moment is stopped too. Under `## Changes` (or with the fix):
  Ctrl-C on `tcw serve` now exits 130 with `tcw serve: interrupted`; stopping
  it with SIGTERM (`kill <pid>`, a process manager) still prints `stopped`
  and exits 0. `README.md`: no change; it only points to
  `docs/guide/cli.md` for the exit codes (line 299 at `83b64925`). Confirm.
- **Guide-Topic-Change** — `docs/guide/cli.md`'s row (step 1), and
  `docs/guide/web-viewer.md` line 15: replace "Ctrl-C stops it." with "Ctrl-C
  stops it, with `tcw serve: interrupted` on standard error and exit code
  130; SIGTERM, which `kill <pid>` and process managers send, stops it with
  `stopped` and exit code 0." (AC 7)
- **Skill-Driven-Component** — `skills/work/references/commands.md` (step 1).
  No `SKILL.md` describes how a command ends on Ctrl-C; confirm with
  `grep -rn -i "ctrl-c\|interrupt" skills/`.
- **Project-Setup-Change** — `docs/use-cases.md`, S-8's "Known gaps": add
  "A command stopped by Ctrl-C says only `<command>: interrupted`, not how
  far a multi-step operation had got (TCW-139 left this out of scope). No
  item yet."
- **Jira-Change**, **Configuration-Key-Change**: do not fire; no ticket
  behavior and no configuration key changes. Say so in the review.

## Verification

- The whole suite with bare `pytest`, as CI runs it, on this machine (macOS);
  CI runs Linux on Python 3.11 and 3.14 (AC 8).
- Run the signal tests 20 times in a row with a shell loop,
  `for i in $(seq 20); do pytest -q tests/test_interrupt.py tests/serve/test_process.py || break; done`,
  while another full `pytest` run loads the machine, to check they do not
  depend on timing.
- By hand, in a terminal, what no test can do: a real Ctrl-C key press on
  `sleep 30 | TCW_STDIN_TIMEOUT=60 tcw work new "QA check"` and on
  `tcw serve`; read the single line, `echo "${PIPESTATUS[1]}"` / `echo $?`
  shows 130, and `ps` shows no `sleep` left behind. This is the QA plan's
  scenario list, run once by the implementer before review.
- Grep the diff for private project names before pushing (the repository is
  public).
