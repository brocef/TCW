---
verdict: rejected
judges: 2
---

# Review round 2

Reviewed by a separate read-only agent (`tcw:reviewer`), judging implement round 2. Recorded by the coordinating session of the autonomous bug run on 2026-12-15.

## Checks run for this round

- The implementer's full suite after round 2: `9358 passed, 118 skipped`, no failures. The reviewer ran `tests/migrate` with the documentation tests: `1105 passed, 3 skipped`.
- Hands-on: a run stopped after phase C wrote `tcw-capability.yaml` and deleted `meta.yaml`, the written file edited; `tcw migrate` exited 3 with the "written" advice. Followed with tcw's own Python: the file came back exactly, `tcw migrate` then exited 0, and re-applying the edit gave a file identical to the kept copy.
- What migrate refuses and writes is unchanged; `tcw validate` repeats migrate's advice word for word.

## Review round 1's list

1. Done: "written" for a write whose input changed or is gone, with a test that follows it to exit 0. AC 16 corrected.
2. Done: only the "before" advice says the kept copy is in the old format.
3. Done, but too broadly (defect A).
4. Done: "digests of the files the run read".
5. Done, but fragile (defect B).

## Why rejected

- **A. False advice when a move has not happened yet.** The "gone too" sentence was added whenever a move's new place was missing, including before the run made the move: stopped before moving `ov` to `auth`, an edit to `ov` got "docs/capabilities/auth, where the run had moved docs/capabilities/ov, is gone too… delete docs/capabilities/auth again", which is untrue.
- **B. The write-back command cannot be followed as written.** It began `python3 -c '…'`: a plain `python3` (system or pyenv) has no PyYAML, since tcw is installed with pipx, and fails with `ModuleNotFoundError`; `cmd` does not treat single quotes as quoting and older PowerShell strips the inner double quotes; and a path holding an apostrophe broke the shell quoting. Every failure wrote nothing, but most users would fail on the first try.

## What implement must do

1. Add "gone too" only when both places are gone, with a test where the move has not yet happened.
2. Name the interpreter tcw runs under (`shlex.quote(sys.executable)`) and quote the program with `shlex.quote`; say the line is for a POSIX shell, with a Windows note in the guide. Make the test run the exact command the advice prints, not substitute its own interpreter.

## Autonomous decisions

- Rejected on the reviewer's recommendation. The reviewer suggested the two changes could be folded in; the coordinating session made them as implement round 3 instead, so that they get a review of their own.
