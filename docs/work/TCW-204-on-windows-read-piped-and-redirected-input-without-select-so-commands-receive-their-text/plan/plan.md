# Plan — On Windows, read piped and redirected input without select(), so commands receive their text

Follows [the spec](../spec/spec.md); "AC n" is its acceptance criterion n,
"Design n" its design section n. Written in an autonomous run; the decisions
taken in the requester's place are in the spec, each marked **Decision**,
and those taken on the advisors' review are under its "Autonomous
decisions".

**Revised before implementation**, with the spec: the regular-file read is
Windows-only, only error 109 ends a pipe (536 keeps polling, 233 fails),
unreadable input is refused with a new `StdinUnreadable`, and standard input
is set to binary mode on Windows. The tests changed to match.

This item changes TCW's own code (`tcw/stdin.py`), so from step 1 on the
lifecycle is worked by hand (this repository's `CLAUDE.md`: do not drive the
lifecycle with the `tcw` CLI while TCW's own code is being changed). Move the
ticket to `implement` before step 1, and do yourself what the move's checks
would have done.

Each step writes its tests first, runs them and sees them fail for the
reason given, then makes the change, and ends with the suite green. Run the
suite as CI does, with bare `pytest`.

Only one source file changes: `tcw/stdin.py`. Its callers
(`tcw/work/cli.py:276`, `:541`, `tcw/taxonomy/cli.py:111`,
`tcw/capabilities/cli.py:102`) and `read_piped_stdin`'s signature do not.

## Step 1 — refuse unreadable input, on every platform

Covers Design 4, and the macOS and Linux halves of AC 10 and 11, and AC 13.

**Tests first**, in `tests/test_stdin.py`:

- Import `StdinUnreadable` beside `StdinTruncated`.
- `test_a_failed_poll_is_refused(at, monkeypatch, capsys)`: a held-open
  pipe; `select.select` replaced by one raising `OSError(10038, "not a
  socket")`; `pytest.raises(StdinUnreadable)`; the message contains `could
  not read standard input`, `not a socket` and `< /dev/null`; stderr is
  empty. Then the same with `TCW_STDIN_TIMEOUT=0` and `read_piped_stdin()`
  called without an argument. (AC 10)
- `test_unreadable_is_a_valueerror`: `issubclass(StdinUnreadable,
  ValueError)`. (AC 10)
- `test_a_read_that_fails_after_bytes_is_refused(at, monkeypatch)`:
  `first` written to a held-open pipe; `tcw.stdin.os.read` replaced by a
  wrapper that returns the real read the first time and raises
  `OSError(5, "I/O error")` the second; `StdinTruncated` whose message
  contains `could not be read after`, `5 byte` and `I/O error`. (AC 11)
- The two existing tests named in Design 4 change only their result
  assertion (AC 13): in `test_a_closed_descriptor_yields_no_intake` and
  `test_a_descriptor_that_cannot_be_polled_is_not_read_blockingly`, replace
  `assert read_piped_stdin(FAST) == ""` with `with
  pytest.raises(StdinUnreadable): read_piped_stdin(FAST)`. Keep their names
  and docstrings; in the second, add to the docstring that the descriptor
  is refused rather than read blockingly. Nothing else in either changes.

Run them and confirm each fails for the reason given: no `StdinUnreadable`
exists (import error), so first add the class alone and rerun; then the
refusal tests fail because `""` is returned with the old warning, and the
read-failure test fails because no `StdinTruncated` is raised.

**Then change `tcw/stdin.py`:**

- `class StdinUnreadable(ValueError)`, after `StdinTruncated`, with a
  docstring: standard input could not be polled or read, so whether text
  was sent is unknown, and going on without it is how text gets lost; a
  `ValueError` for the same reason as `StdinTruncated`.
- Correct `StdinTruncated`'s docstring: the handler that turns it into
  `tcw <command>: <message>` and exit 1 is `tcw/cli.py:660-663` (the
  `_ERRORS` tuple it names is gone from `tcw/work/cli.py`).
- `_unreadable(error: BaseException, chunks: bytearray) -> NoReturn`: if
  `chunks`, raise `StdinTruncated(f"piped input could not be read after
  {len(chunks)} byte(s) ({error}) — refusing to store a truncated
  intake.")`; otherwise raise `StdinUnreadable(f"could not read standard
  input ({error}) — refusing rather than going on without it. If no text
  was meant, run the command with < /dev/null (< NUL in Windows cmd).")`.
- In the loop, the `except (OSError, ValueError): break` (`:110-113`)
  becomes `except (OSError, ValueError) as error: _unreadable(error,
  chunks)`, keeping its comment that a blocking read is never the fallback.
  Nothing else in the loop changes in this step.
- Module docstring: after the three endings, a paragraph for the fourth
  outcome (standard input that cannot be polled or read is refused, with
  `StdinUnreadable`, or `StdinTruncated` if bytes had arrived).

**Done when:** the new and changed tests pass, every other test in
`tests/test_stdin.py` and `tests/test_stdin_cli.py` passes unchanged, and
`pytest` passes.

## Step 2 — the Windows reader

Covers Design 1, 2, 3 and 5, and AC 1 to 9, the Windows halves of 10 and
11, AC 12, 14 and 15.

**Tests first.** A new helper module `tests/stdin_windows_sim.py` and a new
test file `tests/test_stdin_windows.py`, plus one test in
`tests/test_stdin.py`.

`tests/stdin_windows_sim.py` (no tests of its own; also run as a script):

- `_REAL_SELECT = select.select`, captured at import.
- `fake_peek(fd: int) -> int | None`: imports `fcntl` and `termios` inside
  the function (so the module imports on Windows, where the real-Windows
  tests need it); `n = struct.unpack("i", fcntl.ioctl(fd,
  termios.FIONREAD, b"\0" * 4))[0]`; return `n` if positive; else `None`
  if `_REAL_SELECT([fd], [], [], 0)[0]` (readable with nothing waiting: the
  writer is gone) else `0`.
- `refuse_select(*args, **kwargs)`: raises `AssertionError("the Windows
  path called select")`.
- `binary_calls: list[int]` and `record_binary(fd)`, which appends `fd`.
- `simulate(monkeypatch=None)`: sets `tcw.stdin._WINDOWS = True`,
  `tcw.stdin._peek = fake_peek`, `tcw.stdin._set_binary = record_binary`
  and `select.select = refuse_select`, through `monkeypatch.setattr` when
  given, directly otherwise.
- `if __name__ == "__main__":` — `simulate()`; if the environment variable
  `TCW_SIM_PEEK_FAILS` is set, replace `tcw.stdin._peek` with a function
  raising `OSError("PeekNamedPipe failed (Windows error 6)")`; then
  `sys.exit(tcw.cli.main(sys.argv[1:]))`.

`tests/test_stdin_windows.py`: marks `simulated =
pytest.mark.skipif(sys.platform == "win32", reason="simulates Windows with
fcntl")` and `on_windows = pytest.mark.skipif(sys.platform != "win32",
reason="needs the real PeekNamedPipe")`; every test carries one (not a
module-level `pytestmark`, which would skip both kinds). It imports `_Stdin`
and `FAST` from `tests.test_stdin`, defines an `at` fixture as that file
does, and a `windows(monkeypatch)` fixture that calls
`simulate(monkeypatch)` and clears `binary_calls`. A `counting(monkeypatch,
answers)` helper replaces `tcw.stdin._peek` with a stand-in that records
each call and returns from `answers` (a list, or a callable of `fd`).

Simulated tests:

- AC 1 `test_eof_returns_the_text`: text written, writer closed; returns
  it, stderr empty, `binary_calls == [fd]`; with `_peek` wrapped by
  `counting` around `fake_peek`, the first peek came after the
  `_set_binary` call (record both into one ordered list).
- AC 2 `test_nothing_arrives_proceeds_with_a_warning`: held-open pipe;
  elapsed at least `FAST` and under `FAST + 2`; stderr starts with
  `warning: no piped input`.
- AC 3 `test_a_stalled_stream_is_refused`: `first`, writer open;
  `StdinTruncated` with `5 byte` and `TCW_STDIN_TIMEOUT`.
- AC 4: `test_a_slow_producer_within_the_gap_is_not_dropped`,
  `test_total_duration_may_exceed_the_bound_if_the_gaps_do_not`,
  `test_a_multibyte_character_split_across_writes_survives`, as the
  existing ones.
- AC 5 `test_a_zero_bound_peeks_exactly_once`: `TCW_STDIN_TIMEOUT=0`,
  held-open pipe, `_peek` counted around `fake_peek`; returns `""` in under
  0.2 s, stderr empty, exactly one call.
- AC 6 `test_a_regular_file_is_read_without_peeking`: a file on standard
  input, `_peek` replaced by a raiser; returns the text; `binary_calls ==
  [fd]`.
- AC 7 `test_a_character_device_is_not_read`: `/dev/null`;
  `tcw.stdin.os.read` replaced by a raiser; returns `""` in under `FAST`,
  stderr empty.
- AC 8, five tests of `tcw.stdin._peek_handle(handle, peek_named_pipe,
  get_last_error)`: the stand-in for the Windows call takes `(handle,
  buffer, size, read, available, left)`, sets `available._obj.value` (the
  `ctypes.byref` target) and returns 1 on success, or returns 0; the
  `get_last_error` stand-in returns a chosen code. 42 waiting returns 42;
  109 returns `None`; 536 returns 0; 233 raises `OSError` containing
  `PeekNamedPipe` and `233`; 5 raises `OSError` containing `PeekNamedPipe`
  and `5`.
- AC 9 `test_a_listening_pipe_keeps_waiting`: `_peek` answers `0, 0, 0` and
  then defers to `fake_peek`; a thread writes `late\n` and closes the
  writer after the third call; returns `late\n`.
- AC 10, Windows half: `test_a_failed_peek_is_refused` (`_peek` raises
  `OSError("PeekNamedPipe failed (Windows error 6)")`),
  `test_a_failed_setmode_is_refused` (`_set_binary` raises `OSError(9,
  "bad descriptor")`), `test_a_failed_fstat_is_refused`
  (`tcw.stdin.os.fstat` raises `OSError(9, "bad descriptor")`): each raises
  `StdinUnreadable` whose message contains the error's text and `<
  /dev/null`; stderr empty. The first again with `TCW_STDIN_TIMEOUT=0`.
- AC 11, Windows half `test_a_peek_that_fails_after_bytes_is_refused`:
  `first` written, writer open; `_peek` returns `fake_peek(fd)` the first
  time and raises the second; `StdinTruncated` with `could not be read
  after` and `5 byte`.
- AC 12 `test_the_windows_path_is_never_taken_elsewhere`: not simulated
  (`_WINDOWS` left false); `_peek` and `_set_binary` replaced by raisers;
  text piped, writer closed; returns the text.
- AC 14, end to end, in a section whose comment says these run a real
  subprocess so the descriptor is inherited as from a shell. Fixture
  `project(tmp_path)` built as `tests/test_stdin_cli.py`'s `node` is (git
  init, identity, `tcw project new --id stdin-windows` with
  `stdin=subprocess.DEVNULL`), plus one item from `tcw work new "Example
  item"` with `stdin=subprocess.DEVNULL`, whose printed full id is kept.
  Helper `_sim(root, argv, env_extra=None, **kw)` runs `[sys.executable,
  <absolute path of tests/stdin_windows_sim.py>, *argv]` with `cwd=root`,
  `capture_output=True`, `text=True`, `timeout=30`, and
  `TCW_STDIN_TIMEOUT=2` plus `env_extra` in the environment.
  - `test_a_piped_comment_is_stored`: `["work", "comment", item]`,
    `input="A comment\n"`; exit 0; the item's `comments/` folder (from
    `tcw work path <item>`) holds exactly one file, containing `A comment`.
  - `test_a_redirected_comment_is_stored`: `c.md` holding `A comment\n`,
    passed as `stdin=open(c.md, "rb")` (closed after); the same.
  - `test_a_piped_request_is_stored`: `["work", "new", "Piped item"]`,
    `input="the request\n"`; exit 0; the new item's `request/request.md`
    contains `the request`.
  - `test_an_unreadable_stdin_creates_nothing`: `["work", "new",
    "Unreadable item"]`, `input="lost\n"`, `env_extra={"TCW_SIM_PEEK_FAILS":
    "1"}`; exit 1; stderr contains `could not read standard input`; `tcw
    work list` (stdin `DEVNULL`) does not list `Unreadable item`.

Real-Windows tests, each marked `on_windows` (AC 15): `test_real_pipe_eof`
(`os.pipe`, write, close the writer: text returned),
`test_real_pipe_held_open` (returns `""` after the bound, with the
warning), `test_real_redirected_file` (a file: text returned). They use the
real `_peek` and `_set_binary`, and cannot be run here.

In `tests/test_stdin.py`, for AC 6's macOS and Linux half:
`test_read_to_end_reads_a_real_file(tmp_path)`: a file holding `from a
file\n` opened with `os.open`; `tcw.stdin._read_to_end(fd)` returns the
text. Not simulated, not through `read_piped_stdin`.

Run them and confirm each fails for the reason given: the simulated pipe
tests and the end-to-end pipe tests fail because `_WINDOWS` changes nothing
yet and `select` is replaced by a raiser, so step 1's `StdinUnreadable` is
raised (exit 1 end to end); the `_peek_handle`, `_read_to_end` and
`binary_calls` assertions fail with `AttributeError` or an empty list; the
redirected-file and character-device tests fail the same way as the pipe
tests. Two pass already, as they should: AC 12 (nothing Windows exists to
be called) and `test_an_unreadable_stdin_creates_nothing`. Fix any test that
fails for another reason.

**Then change `tcw/stdin.py`:**

- Imports: `stat`, `time`.
- Constants: `_WINDOWS = sys.platform == "win32"`; `_PEEK_INTERVAL = 0.02`;
  `_ERROR_BROKEN_PIPE = 109` (every writer has closed the pipe: the end);
  `_ERROR_PIPE_LISTENING = 536` (a named pipe whose writer has not
  connected: nothing waiting yet). Comment why 233 is deliberately absent
  (spec Design 3).
- `_set_binary(fd)`: `import msvcrt`; `msvcrt.setmode(fd, os.O_BINARY)`.
- `_read_to_end(fd) -> str`: `os.read(fd, _CHUNK)` into a `bytearray` until
  it returns `b""`; decode `utf-8`, `replace`. Its errors propagate to the
  caller.
- `_peek_handle(handle, peek_named_pipe, get_last_error) -> int | None`:
  imports `ctypes` and `ctypes.wintypes` inside; `available =
  wintypes.DWORD(0)`; `ok = peek_named_pipe(handle, None, 0, None,
  ctypes.byref(available), None)`; if not `ok`, `code = get_last_error()`
  as the very next statement; then: `ok` → `available.value`; 109 →
  `None`; 536 → `0`; otherwise raise `OSError(f"PeekNamedPipe failed
  (Windows error {code})")`.
- `_kernel32_peek()`, cached in a module global after the first call:
  imports `ctypes` and `ctypes.wintypes`; `kernel32 = ctypes.WinDLL(
  "kernel32", use_last_error=True)`; `peek = kernel32.PeekNamedPipe`;
  `peek.argtypes = [wintypes.HANDLE, wintypes.LPVOID, wintypes.DWORD,
  ctypes.POINTER(wintypes.DWORD), ctypes.POINTER(wintypes.DWORD),
  ctypes.POINTER(wintypes.DWORD)]`; `peek.restype = wintypes.BOOL`;
  returns `(peek, ctypes.get_last_error)`. Runs only on Windows.
- `_peek(fd) -> int | None`: `import msvcrt`; `return
  _peek_handle(msvcrt.get_osfhandle(fd), *_kernel32_peek())`. An `OSError`
  from `get_osfhandle` propagates.
- `_peek_wait(fd, wait) -> int | None`:

  ```python
  deadline = time.monotonic() + wait
  while True:
      available = _peek(fd)        # a module global, looked up each call
      if available is None or available > 0:
          return available         # ended, or that many bytes waiting
      left = deadline - time.monotonic()
      if left <= 0:
          return 0                 # the gap passed with nothing
      time.sleep(min(_PEEK_INTERVAL, left))
  ```

  With `wait` 0 the first `left` is not positive, so it peeks exactly once.
- `_select_wait(fd, wait) -> int`: `_CHUNK` if `select.select([fd], [], [],
  wait)[0]` else `0`. This is today's poll, moved into a function; it never
  returns `None` (an end shows as `os.read` returning `b""`).
- In `read_piped_stdin`, after the no-descriptor path:

  ```python
  chunks = bytearray()
  wait_for = _select_wait
  if _WINDOWS:
      try:
          mode = os.fstat(fd).st_mode
          if stat.S_ISREG(mode):
              _set_binary(fd)
              return _read_to_end(fd)          # a file on Windows always ends
          if not stat.S_ISFIFO(mode):
              return ""                        # a character device such as NUL
          _set_binary(fd)
      except (OSError, ValueError) as error:
          _unreadable(error, chunks)
      wait_for = _peek_wait
  while True:
      try:
          size = wait_for(fd, wait)
          if size is None:
              return chunks.decode("utf-8", "replace")   # the writer is gone
          if size == 0:
              break                                      # the bound expired
          block = os.read(fd, min(size, _CHUNK))
      except (OSError, ValueError) as error:
          _unreadable(error, chunks)
      if not block:
          return chunks.decode("utf-8", "replace")       # EOF: the complete end
      chunks += block
  ```

  The `break` falls through to the existing "stalled" and "nothing
  arrived" code (`:118-127`), unchanged. On macOS and Linux this is today's
  loop exactly: `_select_wait` returns `_CHUNK` or `0`, and `os.read(fd,
  _CHUNK)` is today's read. A file read on Windows that fails part-way has
  no bytes counted in `chunks` (they are inside `_read_to_end`), so it
  refuses with `StdinUnreadable`; that is acceptable, since nothing is
  stored either way, and the message still names the error.
- Module docstring: on Windows a file is read to its end, a pipe is polled
  with `PeekNamedPipe` because `select` there accepts only sockets,
  standard input is set to binary mode first, and a character device that
  is not a terminal is not read; on macOS and Linux nothing changed.

**Done when:** every simulated test in `tests/test_stdin_windows.py` and the
new `tests/test_stdin.py` test pass, step 1's tests still pass, and
`pytest` passes.

## Step 3 — Documentation Sync

One block, after the code. Invoke the `documentation-sync` skill to evaluate
every entry; the expected outcome of each:

- `docs/guide/<topic>.md` (Guide-Topic-Change) — **fires.** In
  `docs/guide/cli.md`, the paragraph at `:488-492` gains: "If standard input
  cannot be read at all, the command refuses and creates nothing; when no
  text is meant, run it with `< /dev/null` (`< NUL` in Windows cmd; in
  PowerShell, `$null | tcw …`)." and "This works the same way on Windows,
  macOS and Linux." (AC 16)
- `docs/development/use-cases.md` (Project-Setup-Change) — **fires.** Add a
  row `Operating system | macOS; Linux; Windows (Git Bash, PowerShell, cmd)`
  to the table under "What varies between setups", and after S-11 a new
  `### S-12 Operating system`: **Seen.** TCW is used on macOS and Linux,
  and reported on Windows 11 (GitHub issue #89). Requirements: text piped
  or redirected on standard input reaches the command, with the same bound
  and endings, on all three (`tcw/stdin.py`; on Windows a pipe is polled
  with `PeekNamedPipe`, because `select` accepts only sockets there);
  standard input that cannot be read is refused, never skipped
  (`tcw/stdin.py`). Known gaps: messages with non-ASCII characters print
  wrongly in a Windows console that does not use UTF-8 (No item yet); the
  suite does not run on Windows in CI, so the Windows reading path is tested
  only by simulation (No item yet). Follow the document's "Adding a case"
  form. (AC 16)
- `docs/changelogs/upcoming/TCW-204-on-windows-read-piped-and-redirected-input-without-select-so-commands-receive-their-text.md`
  (Any-Code-Change) — **fires.** `## Fixed`: on Windows `tcw/stdin.py` no
  longer polls standard input with `select`, which raises on pipes and
  files there; it reads a regular file to its end and polls a pipe with
  `PeekNamedPipe` through `ctypes`, keeping the gap bound and the three
  endings; standard input is set to binary mode first (GitHub #89).
  `## Changed`: on every platform, a failure to poll or read standard input
  raises the new `StdinUnreadable` (exit 1, nothing created) instead of
  warning `no piped input after Ns` and going on; after some bytes it
  raises `StdinTruncated`. (AC 16)
- `docs/release-notes/upcoming/TCW-204-on-windows-read-piped-and-redirected-input-without-select-so-commands-receive-their-text.md`
  (Public-API) — **fires.** `## Fixes`: on Windows, text you pipe or
  redirect into `tcw work new`, `tcw work comment`, `tcw taxonomy add` and
  `tcw capabilities add` now reaches the command; before, it was dropped
  with a misleading "no piped input" warning. If standard input cannot be
  read at all, the command now stops and says so, rather than going on
  without your text; run it with `< /dev/null` when you mean to send
  nothing. (AC 16)
- `README.md` (Public-API) — does not fire: installation and what each part
  is for do not change.
- `examples/<setup>/README.md` (Public-API) — does not fire: no example's
  listed commands or behaviour change.
- `skills/<component>/SKILL.md` (Skill-Driven-Component) — does not fire:
  agents pipe text exactly as before.
- `skills/configure/references/<document>.md` (Configuration-Key-Change) —
  does not fire: `TCW_STDIN_TIMEOUT` keeps its meaning.
- `CONTRIBUTING.md` (Contributor-Workflow-Change) — does not fire.
- `docs/development/documentation.md` (Documentation-Layout-Change) — does
  not fire: the new Markdown files go where existing folder-map rows put
  them.
- `docs/guide/jira.md` (Jira-Change) — does not fire.

**Done when:** `pytest` passes (it includes the documentation layout and
near-copy tests) and `tcw validate` passes.

## Step 4 — full run and record

- Run bare `pytest` from the repository root; it must pass (AC 17).
- `git grep -n "import select" tcw` shows only `tcw/stdin.py`.
- Record in the implement round which test checks which AC, and state
  plainly that AC 15's tests were written but not run.

## Verification

What the tests cannot check, because Windows cannot be run here:

1. **On a Windows machine** (Windows 10 or 11, CPython 3.11 or later, the
   branch installed with `pip install -e .`), in Git Bash, PowerShell and
   cmd, in a scratch project with one item:
   - `echo "A comment" | tcw work comment <item>`: exit 0, one file in
     `comments/`.
   - `tcw work comment <item> < c.md` (Git Bash and cmd; in PowerShell
     `Get-Content c.md | tcw work comment <item>`): exit 0.
   - `echo "the request" | tcw work new "Piped"`: the item's
     `request/request.md` holds the text.
   - `tcw work new "Bare" </dev/null` (Git Bash), `< NUL` (cmd), and
     `$null | tcw work new "Bare"` (PowerShell): exit 0, no warning. The
     PowerShell form is an assumption in the guide text until this passes.
   - `pytest tests/test_stdin_windows.py -k real`: the three AC 15 tests
     pass.
   - In Git Bash, `(echo "first"; sleep 5) | TCW_STDIN_TIMEOUT=1 tcw work
     comment <item>`: refused, naming 6 bytes, no file written.
2. Until someone runs that, the qa findings must record the Windows path as
   "confirmed by simulation only". The reporter of GitHub issue #89 is the
   natural person to confirm it after release; closing the issue waits for
   publication in any case (this repository's `CLAUDE.md`).

## Traceability

| AC | Step |
| --- | --- |
| 1-9, 12, 14, 15 | 2 |
| 10, 11 | 1 (macOS/Linux half), 2 (Windows half) |
| 13 | 1 |
| 16 | 3 |
| 17 | 4 |
