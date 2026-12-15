# Spec — On Windows, read piped and redirected input without select(), so commands receive their text

Written in an autonomous run with no requester present. Every decision taken
in the requester's place is marked **Decision**, with its reason and the
option not taken, so it can be reversed. Code references are to `main` at
`90ce0fb3` (2026-12-15).

**Revised before implementation**, after two advisors (a separate Opus
agent and Codex) read the first version. The decisions taken on their
advice are listed, with each advisor's view, under "Autonomous decisions"
near the end. The main changes: the direct read of a regular file is
Windows-only; only error 109 ends a Windows pipe; standard input that
cannot be read is refused rather than skipped with a warning; standard
input is set to binary mode on Windows; and the Risks are stated more
plainly.

## Capability changes

None. `capabilities.yaml` declares empty lists.

The capabilities that take piped text already promise it on every platform
and name none: `work/comment-on-a-work-item` ("The text comes from stdin"),
`work/open-a-work-item` ("Text I pipe in is the item's request"),
`taxonomy/add-a-term` and `capabilities/add-a-capability` ("piped on
standard input"). On Windows TCW breaks those promises today; this change
makes it keep them, so no record's wording changes. No capability record
mentions the waiting bound or its warning (`grep -rn TCW_STDIN_TIMEOUT
docs/capabilities` finds nothing); the user guide does (Design 6).

## Reproduction

Windows cannot be run in this environment, so the defect was reproduced on
macOS (CPython 3.14.6) by making `select.select` raise the error Windows
raises for a descriptor that is not a socket
(`OSError(10038, "An operation was attempted on something that is not a
socket")`), then running the reporter's steps through `tcw.cli.main` in a
fresh project with one item:

```
$ echo "A comment" | TCW_STDIN_TIMEOUT=30 python winsim.py work comment example.work/2026-12-15-example-item
warning: no piped input after 30s — proceeding without it (close stdin, or set TCW_STDIN_TIMEOUT to wait longer)
tcw work comment: pipe the comment text on stdin
exit=2            real 0m0.244s

$ python winsim.py work comment example.work/2026-12-15-example-item < c.md
warning: no piped input after 2s — proceeding without it (close stdin, or set TCW_STDIN_TIMEOUT to wait longer)
tcw work comment: pipe the comment text on stdin
exit=2
```

Both match the report exactly: exit 2, nothing written, a warning that claims
a 30-second wait which took a quarter of a second. The same command without
the patch, on macOS, writes `comments/20261215T163612Z.md` and exits 0.

What should happen: on Windows, as on macOS, the comment is stored and the
command exits 0.

## Problem

1. **The reader polls standard input with `select`.** `read_piped_stdin`
   (`tcw/stdin.py:71`) takes the descriptor (`:86`) and, before every chunk,
   calls `select.select([fd], [], [], wait)` (`:107`). On Windows, `select`
   accepts only network sockets; on a pipe or a file it raises `OSError` at
   once (the report gives `WinError 10093` and `10038`).
2. **The failure is read as "nothing arrived".** The `except (OSError,
   ValueError): break` (`:110-113`) leaves the loop with no bytes, and the
   code after it (`:118-127`) takes the "nothing arrived" ending: it returns
   `""` and prints `warning: no piped input after {wait}s` (`:124`). So the
   text is never read, and the warning describes a wait that did not happen.
   The comment beside the `except` is right that a blocking read must never
   replace the poll; what is wrong is that nobody is told the poll failed.
3. **Every command that takes piped text is affected**, because all four go
   through this one reader:
   - `tcw work new` (`tcw/work/cli.py:276`): the item is created without its
     request, silently except for the false warning.
   - `tcw work comment` (`tcw/work/cli.py:541-543`): refused with exit 2,
     `pipe the comment text on stdin`.
   - `tcw taxonomy add` (`tcw/taxonomy/cli.py:111`) and `tcw capabilities
     add` (`tcw/capabilities/cli.py:102`): the record is created without its
     description or body.
4. **A redirected file fails the same way**, although it needs no waiting at
   all: a file always ends, so it can never be the held-open pipe the bound
   exists for (`tcw/stdin.py:1-11`). On macOS and Linux `select` always
   reports a regular file as readable, so today it is read straight to its
   end there; only Windows fails on it.

**The sweep for the same defect, repository-wide.** The defect is a
POSIX-only way of waiting on a file descriptor. Searched `tcw/`, `scripts/`
and `evals/` for `import select`, `selectors`, `fcntl`, `termios`, `tty`,
`pty`, `set_blocking`, `O_NONBLOCK`, `signal.alarm`, `SIGALRM`, `os.fork` and
`resource`: the only hit is `tcw/stdin.py:38`. Every other place that reads
standard input is either this reader's four callers above, or a child
process TCW starts with its standard input given explicitly
(`tests/test_subprocess_stdin.py` enforces that). `tcw/work/generate.py`
writes to a child's standard input from a thread (`:253-264`), which works
on Windows. Nothing else to fix. The sweep did not cover Windows problems of
other kinds (paths, signals, console encoding); see Non-goals.

## Goals

1. On Windows, text piped to a command (`echo … | tcw …`) or redirected from
   a file (`tcw … < file`) reaches the command whole, as on macOS and Linux.
2. On Windows, the reader keeps the guarantees it gives on macOS and Linux,
   with the same three endings (`tcw/stdin.py:13-20`): the producer finished
   (return the text); nothing arrived within the bound (proceed without it,
   with the same warning); something arrived and then stalled for longer than
   the bound (refuse with `StdinTruncated`). The bound is a gap between
   chunks, not a total duration.
3. When standard input cannot be read or polled at all, on any platform, the
   command refuses, says what failed, and says how to run it with no input,
   rather than going on as though nothing had been sent.
4. On macOS and Linux, the reader keeps the `select` loop for every kind of
   input, and everything a user or a script can see stays as it is: the text
   returned, the timing, the warning and refusal texts, and exit codes. The
   one exception is Goal 3, which applies there only when `select` or `read`
   itself raises on descriptor 0 (Design 4).
5. No new dependency: only CPython's standard library (`ctypes` and `msvcrt`
   on Windows).

## Non-goals

- **The console encoding of the `—` in TCW's messages.** On Windows
  PowerShell 5.1 and Git Bash it prints as `�` because standard error uses
  the console's code page. It affects every non-ASCII character TCW prints,
  not this reader, and is left for its own item (the request's Out of scope).
  The new message in Design 4 uses the same dash as the existing ones, so it
  is no worse.
- **Converting `\r\n` line endings to `\n`.** Text piped on Windows often
  ends its lines with `\r\n`. The reader returns the bytes it was given, as
  it does today on macOS and Linux for the same bytes, and the store writes
  them unchanged (`tcw/store/fs.py:984`, `newline=""`). Converting on
  Windows only would make the platforms store different text for the same
  input; converting everywhere would change what the commands store on
  macOS and Linux. Either is its own decision, not this fix.
- **Any other Windows support**: paths, signals, symbolic links, the tests
  already skipped on Windows (`tests/test_interrupt.py:30`,
  `tests/test_object_folders.py:74`), and running the suite on Windows in CI
  (see Notes).
- **Standard input that is a network socket on Windows.** Windows reports a
  socket handle as a pipe, `PeekNamedPipe` refuses it, and the command then
  refuses as Design 4 describes. No shell gives a command a socket as
  standard input; no caller of TCW is known to.
- **`TCW_STDIN_TIMEOUT=inf`.** Today it crashes on macOS (`select` raises
  `OverflowError`, which nothing catches). It is unchanged on macOS and Linux
  by Goal 4; on Windows the new waiter treats it as "wait for ever between
  chunks". Noticed while writing this spec; not in this item.

## Design

All of it is inside `tcw/stdin.py`. Its callers, and `read_piped_stdin`'s
signature and return value, do not change. It gains one exception class
(Design 4), in the same `ValueError` family as `StdinTruncated`, so every
caller already reports it.

### 1. On Windows, decide how to read from what standard input is

After the terminal check (`tcw/stdin.py:78-83`) and the no-descriptor path
(`:85-102`), both unchanged, the Windows reader asks the operating system
what the descriptor is, with `os.fstat(fd).st_mode`. macOS and Linux do not:
they keep today's `select` loop for every kind of input (Design 2 says why).

| What it is | macOS and Linux | Windows |
| --- | --- | --- |
| A regular file (`S_ISREG`) | the `select` loop, as today | read straight to the end (2) |
| A pipe (`S_ISFIFO`) | the `select` loop, as today | the `PeekNamedPipe` loop (3) |
| Anything else that is not a terminal | the `select` loop, as today | not read; no text, no message (5) |
| `fstat` fails | (not called) | refused (4) |

Windows' `os.fstat` reports a disk file as `S_IFREG`, a pipe as `S_IFIFO` and
a character device, such as the console or `NUL`, as `S_IFCHR` (CPython maps
`GetFileType` to these). A module-level `_WINDOWS = sys.platform == "win32"`
makes the choice, so tests can set it.

Before either Windows read, the reader calls `msvcrt.setmode(fd,
os.O_BINARY)` (through a small function, `_set_binary`, so tests can see
the call). CPython normally sets standard input to binary mode at start-up
already; setting it again costs nothing and guarantees that the C runtime
never reads in text mode, where it could read past the peeked count looking
for a `\n` after a `\r`, or stop at a Ctrl-Z. A failure of `setmode` is a
failure to read (Design 4).

### 2. On Windows, a regular file is read to its end

A file on Windows always ends, so it needs no bound. The read is
`os.read(fd, _CHUNK)` until it returns `b""`, then decoded as today
(`utf-8`, `replace`), in a helper `_read_to_end(fd)`. An `OSError`
part-way follows Design 4.

**Decision:** Windows only. macOS and Linux keep the `select` loop for
regular files. `S_ISREG` does not guarantee an input that ends: on Linux,
tracefs's `trace_pipe` is a regular-file inode that blocks like a stream,
and reading it without a bound would turn a bounded wait into a hang. The
option not taken, the same path on every platform, would have let CI
exercise it through `read_piped_stdin` on real descriptors; instead
`_read_to_end` is tested directly on macOS and Linux with a real file, and
the Windows branch that calls it is tested by simulation.

### 3. A pipe on Windows is polled with `PeekNamedPipe`

The `select` call is replaced, on Windows only, by a wait of the same
meaning: return as soon as there is something to read or the pipe has
ended, or report that the gap of `wait` seconds passed with nothing.

- `msvcrt.get_osfhandle(fd)` gives the pipe's Windows handle.
  `kernel32.PeekNamedPipe(handle, NULL, 0, NULL, &available, NULL)` says how
  many bytes are waiting without taking them. It is called through `ctypes`
  with explicit `argtypes` (the handle as `wintypes.HANDLE`, which is
  pointer-sized, so a 64-bit handle is not cut to 32 bits; the `DWORD`
  out-parameters by reference) and `restype` `wintypes.BOOL`, loaded with
  `use_last_error=True`, and `ctypes.get_last_error()` is read immediately
  after a failed call, before anything else can change it.
- **Bytes are waiting** (`available > 0`): read `min(available, _CHUNK)`
  with `os.read`, so the read never blocks. `os.read` is never called when
  nothing is waiting.
- **It fails with `ERROR_BROKEN_PIPE` (109)**: every writer has closed the
  pipe and nothing is left in it. That is the end of the text (the EOF
  ending). Ordinary shell pipes are anonymous pipes, which end this way.
- **It fails with `ERROR_PIPE_LISTENING` (536)**: a named pipe whose writer
  has not connected yet. Nothing is waiting, so it is treated exactly as
  `available == 0`: keep polling until the gap passes.
- **It fails with any other code**, `ERROR_PIPE_NOT_CONNECTED` (233)
  included: an `OSError` naming `PeekNamedPipe` and the code, handled as
  Design 4. **Decision** on 233: it says no process is on the other end, not
  that the text was delivered in full, so treating it as the end could store
  a fragment as though it were whole.
- **Nothing is waiting and the pipe is open**: sleep, then peek again, until
  the gap passes; then report that nothing came (the "nothing arrived" or
  "stalled" ending, exactly as when `select` returns empty).

Timing: the gap is measured with `time.monotonic()`. Each sleep is
`min(_PEEK_INTERVAL, time left in the gap)`, with `_PEEK_INTERVAL` 20
milliseconds. The gap restarts only after bytes arrive, so a producer that
streams for longer than the bound in total is still read in full, as on
macOS and Linux. With `wait` of 0, it peeks exactly once and does not sleep,
as `select` with a timeout of 0 polls once.

**Decision:** polling, not a background reading thread (the reporter's
other option). A thread blocked in `os.read` on a pipe nobody closes cannot
be stopped, so it would still be reading descriptor 0 after the reader had
returned, and any bytes arriving later would be taken by a thread nobody
listens to. This module is written on the rule that it alone reads
descriptor 0, and only inside the call (`tcw/stdin.py:22-25`). A
20-millisecond poll costs at most 100 wake-ups for the default two-second
bound, and only while waiting.

`ctypes` and `msvcrt` are imported only when the Windows path runs, so
nothing changes in what macOS and Linux load.

### 4. When standard input cannot be read: refuse, and say how to send nothing

Today, any `OSError` or `ValueError` from polling or reading ends the loop as
though nothing came (`tcw/stdin.py:110-113`), which is this bug's symptom:
`tcw work new` then turns `""` into no request and creates the item
(`tcw/work/cli.py:276-277`). Instead, on every platform, a failure of the
poll (`select`, or on Windows `fstat`, `setmode`, `get_osfhandle` or
`PeekNamedPipe`) or of `os.read`:

- **before any byte arrived**: raise a new `StdinUnreadable(ValueError)`
  with the message `could not read standard input (<the error>) — refusing
  rather than going on without it. If no text was meant, run the command
  with < /dev/null (< NUL in Windows cmd).` It is raised whatever the bound,
  `0` included: `0` opts out of waiting, not out of reading.
- **after some bytes arrived**: raise `StdinTruncated` with `piped input
  could not be read after <n> byte(s) (<the error>) — refusing to store a
  truncated intake.` Intake was plainly intended and the rest is lost, as in
  the "stalled" ending.

It never falls back to a blocking read, as today. Both exceptions are
`ValueError`s, which `tcw.cli.main` reports as `tcw <command>: <message>`
with exit 1 (`tcw/cli.py:660-663`); every caller reads standard input
before it creates anything (`tcw/work/cli.py:276`, `:541`,
`tcw/taxonomy/cli.py:111`, `tcw/capabilities/cli.py:102`), so nothing is
created. `StdinTruncated`'s docstring, which names a `_ERRORS` tuple that no
longer exists in `tcw/work/cli.py`, is corrected to name `tcw/cli.py:660`.

**Decision:** refuse, rather than warn and go on. A failed poll proves
nothing about whether text was sent, and going on is exactly the defect
being fixed: text that was sent is silently lost. After this fix the
failure is exceptional, and refusing with a message that says how to send
nothing costs one rerun. The option not taken, a warning and an empty
result, treats the case like "nothing arrived"; it was argued for because
intent is unclear, and rejected because guessing "nothing was meant" loses
data when the guess is wrong.

On macOS and Linux this changes only the path where `select` or `read`
raises on descriptor 0. That is close to unreachable there: when descriptor
0 is closed before Python starts, `sys.stdin` is `None` and the reader
returns at `tcw/stdin.py:80`, and Python retries `select` and `read` by
itself when a signal interrupts them (PEP 475). The suite reaches it in two
existing tests, which close the descriptor under the test or make `select`
raise, and both assert today that the result is `""`
(`tests/test_stdin.py`, `test_a_closed_descriptor_yields_no_intake` and
`test_a_descriptor_that_cannot_be_polled_is_not_read_blockingly`). Those two
assertions change to expect `StdinUnreadable`; what the tests exist to show,
that an unusable descriptor neither hangs nor is read blockingly, still
holds and is still asserted.

### 5. A character device on Windows is not read

On Windows, a descriptor that is neither a file nor a pipe, and is not a
terminal, is a character device: `NUL` (where Git Bash sends `</dev/null`)
or a device such as a serial port. **Decision:** return `""` without
reading and without a message. Reading `NUL` would end at once with no text,
which is exactly that result and what macOS and Linux give for `/dev/null`
(`test_devnull_is_immediate_eof`); reading any other device could block for
ever, which this module exists to prevent; and there is no way to poll a
device that is not a pipe. Whether CPython's `isatty()` reports `NUL` as a
terminal on Windows varies by version; either way the result is `""` with
nothing printed. This is also what makes `< NUL`, which Design 4's message
recommends, work.

### 6. Documentation

- `docs/guide/cli.md:488-492` describes the bound and two of the endings.
  It gains: "If standard input cannot be read at all, the command refuses
  and creates nothing; run it with `< /dev/null` (`< NUL` in Windows cmd;
  in PowerShell, `$null | tcw …`) when no text is meant." and says the
  behaviour is the same on Windows, macOS and Linux.
- `docs/development/use-cases.md` does not describe the operating system as
  something that varies between setups, and this defect is traced to that
  setup. It gains an "Operating system" row in its table of dimensions and a
  situation `S-12 Operating system` (Seen: Windows 11, macOS, Linux), whose
  requirements are this item's guarantees with their file, and whose known
  gaps are the console encoding of non-ASCII messages and the suite not
  running on Windows (both "No item yet"). S-6's line about standard input
  (`:633-635`) is unchanged; it holds on every platform after this change.
- Changelog and release-notes entries under `upcoming/`, named by this
  item's folder.

## Abstraction litmus test

No new operation, and no change to an operation. Reading the command's
standard input happens in the command layer before any backend is involved;
the text then reaches `create` and `comment` through the backend interface
exactly as today, for files and Jira alike.

## Use cases

- **S-2 Which harness**: unaffected in mechanism; it matters in effect,
  because an agent on Windows (Claude Code, Codex or Pi) passes text to `tcw`
  by piping it, as the skills instruct. After this change those instructions
  work on Windows. Nothing new is carried by a Claude-only feature.
- **S-6 Unattended and automated runs**: its requirement that nothing waits
  on standard input for longer than `TCW_STDIN_TIMEOUT` now holds on
  Windows by polling (Design 3), where today it holds only because reading
  fails at once. A Windows CI job that holds standard input open still gets
  "no piped input after 2s" and carries on. Its requirement that a command
  refuses with a clear message and an exit code, rather than guessing, is
  what Design 4 does when standard input cannot be read.
- **New S-12 Operating system** (Design 6): added by this change.
- **UC-1 to UC-8, S-1, S-3 to S-5, S-7 to S-11**: none. The reader knows
  nothing of projects, stores, backends, inheritance or repositories; it is
  the same for every setup. Checklist: 1 (where it looks) no lookup; 2
  (whose things) none; 3 (across projects) no; 4 (backends) same for both,
  as above; 5 (who is present) unchanged: a terminal is never read; 6
  (harness) above; 7 (stops halfway) a partial or unreadable input is
  refused and creates nothing; 8 (single project) costs nothing on macOS or
  Linux, and on Windows the bound it already promised; 9 (older or newer
  TCW) no file format or key changes; 10 (tests the setup it claims)
  Windows is simulated (see Risks).

## Acceptance criteria

"Simulated Windows" below means `tcw.stdin._WINDOWS` set true,
`tcw.stdin._set_binary` replaced by a recorder (`msvcrt` does not exist off
Windows), and `tcw.stdin._peek` (the function that wraps `PeekNamedPipe`)
replaced by a stand-in that answers from the real pipe on macOS or Linux:
the bytes waiting (from the `FIONREAD` ioctl), "ended" when the pipe is
readable with nothing waiting (checked with the real `select.select`,
captured before any test replaces it), otherwise 0. Unless a criterion says
otherwise, simulated tests also replace `select.select` with a function that
raises, which shows the Windows path does not use it. Every test uses real
pipes and files, not mocked reads.

1. Simulated Windows, text written to a pipe whose writer then closes:
   `read_piped_stdin` returns the text whole and prints nothing on stderr;
   the `_set_binary` recorder was called once, with the descriptor, before
   the first peek.
2. Simulated Windows, a pipe held open with nothing written, bound 0.3 s:
   returns `""` after at least 0.3 s and less than 2.3 s; stderr starts with
   `warning: no piped input`.
3. Simulated Windows, `first` written and the writer left open:
   `StdinTruncated` whose message contains `5 byte` and `TCW_STDIN_TIMEOUT`.
4. Simulated Windows, the streaming cases of `tests/test_stdin.py` pass: a
   producer slower than half the bound, three chunks whose total time
   exceeds the bound, a multi-byte character split across two writes.
5. Simulated Windows, `TCW_STDIN_TIMEOUT=0` and a pipe held open: returns
   `""` in under 0.2 s with nothing on stderr, and the stand-in for `_peek`
   was called exactly once.
6. Simulated Windows, a regular file on standard input, with `_peek` also
   replaced by a raiser: the text is returned whole and `_set_binary` was
   called. Separately, on macOS and Linux, `_read_to_end` called directly on
   a real file's descriptor returns its contents. And the existing
   `test_a_regular_file_is_read_to_eof` (macOS and Linux, through `select`)
   still passes.
7. Simulated Windows, `/dev/null` on standard input (a character device that
   is not a terminal): returns `""` in under the bound, nothing on stderr,
   and `os.read` is not called.
8. The `PeekNamedPipe` wrapper `_peek_handle`, given a stand-in for the
   Windows call and for `get_last_error`: returns the byte count on success;
   returns "ended" (`None`) on failure code 109; returns 0 on failure code
   536; on failure codes 233 and 5 raises `OSError` whose message contains
   `PeekNamedPipe` and the code (the message, because `OSError.winerror`
   exists only on Windows).
9. Simulated Windows, the `_peek` stand-in answering 0 for the first three
   calls (as 536 is mapped) and then the real pipe, with text written and
   the writer closed after those three: the text is returned whole.
10. Unreadable before any byte, on both platforms (`select.select` made to
    raise on macOS and Linux; on simulated Windows, separately, `_peek`,
    `_set_binary` and `os.fstat` each made to raise): `StdinUnreadable` is
    raised, it is a `ValueError`, and its message contains `could not read
    standard input`, the error's text and `< /dev/null`. The same with
    `TCW_STDIN_TIMEOUT=0`. Nothing is printed on stderr.
11. Unreadable after bytes, on both platforms (the poll answers once with
    data, then raises): `StdinTruncated` whose message contains `could not
    be read after`, the byte count and the error's text.
12. With `_WINDOWS` false, `_peek` and `_set_binary` replaced by raisers,
    and a pipe read to its end: the text is returned (the Windows path is
    never taken on macOS or Linux).
13. Every test in `tests/test_stdin.py` and `tests/test_stdin_cli.py` that
    exists at `90ce0fb3` passes with its existing assertions unchanged,
    except the two named in Design 4, whose `== ""` assertions become
    `pytest.raises(StdinUnreadable)`.
14. End to end, in a subprocess with a real inherited descriptor and
    simulated Windows, in a project made by `tcw project new`: the
    reporter's step 3 (`A comment` piped, writer closed) and step 4
    (`< c.md`) each exit 0 and leave exactly one file in the item's
    `comments/` folder containing `A comment`; `work new` with piped text
    stores it as the item's request; and `work new` with the `_peek`
    stand-in made to raise exits 1, prints `could not read standard input`
    on stderr, and creates no item.
15. Tests that use the real `PeekNamedPipe` and `msvcrt` exist for an end,
    a held-open pipe and a redirected file, skipped unless
    `sys.platform == "win32"`. They cannot be run here (Risks).
16. `docs/guide/cli.md` says what happens when standard input cannot be
    read and how to send nothing; `docs/development/use-cases.md` has the
    Operating system dimension and `S-12`; both `upcoming/` entries exist.
17. The whole suite passes when run as CI runs it, with bare `pytest`.

## Risks

- **The Windows path has never run on Windows.** Every test of it is a
  simulation built on macOS and Linux pipes, faithful to `PeekNamedPipe`'s
  documented contract, not to Windows itself. Mocked tests cannot prove
  Windows timing, that the `ctypes` declaration is right on 64-bit Windows,
  or which error code a given shell's pipe gives at its end. The
  Windows-only tests (AC 15) and the manual check in the plan's Verification
  section are the mitigation. Until someone runs them on Windows, QA must
  record the Windows path as "confirmed by simulation only".
- **What the bound cannot protect against.** `PeekNamedPipe` can itself
  block on a handle opened for synchronous use while another thread of the
  same process is blocked reading it; `tcw` is single-threaded when it reads
  standard input, so this should not arise, but nothing enforces it. And if
  another process reads the same pipe handle, it can take bytes between the
  peek and the read, which could then block. Both are outside what the gap
  bound can see.
- **Refusing when standard input cannot be read** (Design 4) means an
  environment whose standard input `tcw` cannot poll now gets exit 1 from
  every command that reads it, where before it got a false warning and went
  on. The message says how to run with no input. On macOS and Linux this is
  close to unreachable; on Windows, a socket handle as standard input is the
  one known way in (Non-goals).
- **Git Bash's own terminal, without ConPTY.** When mintty runs a native
  program interactively without a console, its standard input is a pipe,
  not a terminal. Today such a run fails at once with the false warning;
  after this change it waits the bound (two seconds by default), then gives
  the true one. That is the behaviour macOS and Linux already have for a
  held-open pipe, and `</dev/null` or `TCW_STDIN_TIMEOUT=0` avoids the wait.
- **PowerShell 5.1 changes piped text before TCW sees it**: it encodes it
  with `$OutputEncoding` (ASCII by default), so non-ASCII characters arrive
  as `?`. TCW cannot undo that; it is outside this item. PowerShell also has
  no `<` operator, which is why Design 4's message names `/dev/null` and
  cmd's `NUL` and the guide adds PowerShell's form.

## Autonomous decisions

Each question below was put to two advisors who read the first version of
this spec independently: advisor 1, a separate Opus agent; advisor 2,
Codex. The run's lead chose.

| Question | Advisor 1 (Opus) | Advisor 2 (Codex) | Chosen | Why |
| --- | --- | --- | --- | --- |
| Read a regular file straight to its end on every platform, or on Windows only? | Every platform is fine: no visible change in ordinary cases. | Windows only: `S_ISREG` does not guarantee an input that ends (Linux tracefs `trace_pipe` is a regular-file inode that blocks like a stream). | Windows only; `_read_to_end` tested directly on macOS and Linux. | The counterexample is real and advisor 1 did not address it; removing the bound there trades a bounded wait for a hang. |
| Is `ERROR_PIPE_NOT_CONNECTED` (233) the end of the text? | Not raised. | No: it means no process is on the other end, not that the text was delivered in full; ordinary shell pipes are anonymous and end with 109. | Only 109 is the end; 233 is a read failure. | Treating 233 as the end could store a fragment as complete. |
| What does `ERROR_PIPE_LISTENING` (536) mean? | Nothing waiting yet: keep polling until the gap passes. | Agreed. | Treated as 0 bytes waiting. | A writer that has not connected has sent nothing yet; the bound decides. |
| When standard input cannot be read before any byte arrives: warn and go on, or refuse? | Warn and go on: whether text was meant is unclear. | Refuse: a failed poll proves nothing about whether text was sent, and going on is this bug's symptom. | Refuse with `StdinUnreadable`, naming the error and how to send nothing; `StdinTruncated` after bytes, as before. | After the fix the failure is exceptional; refusing costs one rerun, going on silently loses text. On macOS and Linux it changes only a path reached when `select` itself raises. |
| Set standard input to binary mode on Windows? | Yes, `msvcrt.setmode(fd, os.O_BINARY)` before reading, even though CPython normally does it. | Not raised. | Yes, before either Windows read. | A text-mode read could pass the peeked count looking for `\n` after `\r`, or stop at Ctrl-Z. |
| How to declare the `ctypes` call? | Not raised. | Explicit `argtypes` (handle as `wintypes.HANDLE`, `DWORD` out-parameters by reference), `use_last_error=True`, and `get_last_error()` read immediately. | As Codex. | A default declaration can cut a 64-bit handle, and a late `GetLastError` can report the wrong code. |
| Polling timing? | Monotonic clock; sleep `min(20 ms, time left)`; restart the gap only after bytes; a wait of 0 peeks once. | Agreed. | As both. | It is `select`'s contract, expressed as a poll. |
| What may the Risks section claim? | — | `PeekNamedPipe` can block on a synchronous handle in a multi-threaded program; another reader could take bytes between peek and read; mocked tests cannot prove Windows timing. | All three stated plainly; QA says "confirmed by simulation only" until run on Windows. | They are outside what the bound protects, and the tests cannot show them. |
| Convert `\r\n` to `\n`? | Yes. | Not raised. | No (Non-goals). | Piped text keeps its line endings on macOS and Linux today; converting on Windows only would make the platforms differ. |

## Notes

- **Not done here, recommended:** a narrow Windows job in CI that runs
  `tests/test_stdin.py` and the Windows-only tests on `windows-latest`, so
  the real `PeekNamedPipe` path is checked on every change. It is left out
  because a release is published on a tag push gated on the suite, and an
  unproven Windows job could block releases for reasons unrelated to this
  reader; it deserves its own item.
- The QA plan for this item was drafted with the spec and is to be posted as
  a comment on the ticket by whoever moves it.
