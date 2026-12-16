---
verdict: rejected
judges: 3
---

# Review round 3

**Who reviewed.** A separate read-only reviewer agent (`tcw:reviewer`),
which wrote none of the code, judging implement round 3 at `6952fd04`. It
read the generic `tcw work stage prompt review` (102 lines) and the repo's
review rules. The session that wrote the code wrote this record from its
report.

## Checks

- **Full suite, bare `pytest -n 8`**, Windows 11:
  `669 failed, 9210 passed, 167 skipped`.
  - Its failures are identical to round 3's own list.
  - Against `main`, nothing new fails, apart from the 79 tests in the two
    files `main` cannot load on Windows.
- **Touched files:** 8 failures, all also on `main`.
- **The two Windows tree-kill tests:** passed six runs in a row, and inside
  the full suite.
- **`tcw validate`:** clean.
- **Prettier:** passes on the 19 changed Markdown files.
- **Mutations, each red as intended:**
  - the `isatty` skip;
  - `errors=`;
  - both hook arguments;
  - both git decodings;
  - `/T`;
  - `taskkill`'s path.

## Acceptance criteria

- **1–7 and 10:** met.
- **8:** met on the Mac in round 1.
- **9:** met as the spec's new note frames it. Against `fix/TCW-223`, 10
  lines of the runner changed, each only gaining `encoding="utf-8"`.

## Round 2's findings

All are resolved:

- **The error handler:** live, a surrogate name piped or sent to
  `/dev/null` gives exit 0.
- **Criterion 9:** recorded in the spec.
- **S-12:** updated.
- **The wording.**
- **The tree-kill test:** reliable.
- **The three writes.**

The info points were taken up. The reviewer's notes on them:

- Round 3 says "all eight git calls" and then lists ten; all ten are fixed.
- An AST scan finds no text-mode subprocess call in `tcw/` without an
  encoding.

## Findings

1. **Medium (M1): output sent to `NUL` on Windows still crashes.**
   - On Windows, `isatty()` is true for every character device, `NUL`
     included, so round 3's terminal skip leaves `NUL` in cp1252.
   - `tcw work stage prompt implement > /dev/null` (Git Bash), or `> NUL`
     (cmd), stops with `'charmap' codec can't encode`, exit 1. Round 2's
     code handled this case.
   - A real Windows console never reaches the check: its stream is already
     UTF-8.
   - Fix: on Windows, treat only a real console as a terminal, with a test.
2. **Low (L1): PowerShell 5.1 garbles the output.** It reads a program's
   output in `[Console]::OutputEncoding` (IBM437 here), so `→` arrives as
   `ΓåÆ`. That is better than a crash, but the release note's "come out
   whole" and S-12 overstate the fix.
3. **Low (L2): the hook wording.** "On every platform … stopped `tcw`" is
   wrong for Windows. There, a decoding error in `subprocess`'s reader
   thread is swallowed and the output silently dropped. On macOS and Linux
   it raised.
4. **Low (L3): S-12 overstates the fix.** Its "a pipe or a file is written
   in UTF-8, whatever the locale" did not hold for `NUL` (M1).
5. **Info: strict decoding of git output.**
   - Strict UTF-8 can still fail where git prints bytes that are not UTF-8:
     a server's `remote:` lines, or an ANSI-saved `core.sshCommand`.
   - On Windows that leaves `stdout` or `stderr` as `None`.
     `tcw/migrate/plan.py:205` would then raise `AttributeError`.
   - Fix: `errors="replace"` on the calls whose output is only diagnostic.
