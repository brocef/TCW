---
verdict: accepted
judges: 2
---

# Review round 2

A check of implement round 2 (`e190afe2..c6c722ad`) by the Mac session. It answers review round 1's two lows, which were folded in after that round accepted. It also fixes a test that failed on Windows only in a plain run.

- The `grep` now accepts `python[0-9.]*\.exe` only, as the `case` pattern does, so `pythonw` is refused by both.
- It needs a closed pair of quotes, or a path without spaces, and takes the last match (`tail -n 1`). On macOS, against a made-up launcher holding a decoy `#!C:\nowhere\python.exe` before the real quoted line, the same `grep -a -o -E … | tail -n 1` returns the real line.
- The test's launcher holds the same decoy, and the editable cases go red with `head -n 1` (the Windows session's mutation check).
- `test_real_editable_checkout_is_left_alone` joins `PATH` with `os.pathsep`, and asks the script's own `tcw_interpreter` for the owner of `tcw`. The Windows session reports 34 passed, both plainly and under `-n`.

Off Windows nothing changes: the edited lines are inside the `MZ` branch.
