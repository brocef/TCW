---
verdict: accepted
judges: 2
---

# Review round 1

Two separate read-only reviewers (`tcw:reviewer`), neither of which wrote the code: the first over implement round 1 (the whole difference of `fix/TCW-204` up to `0bc45dce`), the second over implement round 2 (`c186b84f`, a follow-up written by the coordinating session to settle the first reviewer's one finding). Recorded by the coordinating session of the autonomous bug run on 2026-12-15.

## Checks run for this round

- **Suite, as CI runs it**, over implement round 1: `.venv/bin/pytest -q` from the worktree root: `9316 passed, 118 skipped in 1092.01s`, exit 0.
- **Suite after the round-2 code change** (before the test fix): `1 failed, 9316 passed, 118 skipped`; the failure was `test_a_listening_pipe_keeps_waiting`, a test bound too tight under load (see implement round 2), fixed in round 2. After round 2: `tests/test_stdin.py` and `tests/test_stdin_windows.py` `52 passed, 3 skipped` (the second reviewer's run), and the fixed test 0 failures in 25 runs. Round 2 touched only `tcw/stdin.py`'s file read and these two test files plus the simulator, so the whole suite was not run again.
- **Documentation entries** (`tcw work docs`, read entry by entry; the `documentation-sync` skill itself was not invoked by a subagent): fired and answered: the changelog entry, the release-notes entry, the guide (`docs/guide/cli.md`), and the setups document (`docs/development/use-cases.md`, S-12 and the operating-system dimension). Not fired: README, skills (`skills/taxonomy/SKILL.md:129`, `skills/work/references/commands.md:107` mention only the bound and truncation, still true), examples, configure, Jira, layout, contributing.

## Acceptance criteria

- **1–14, 16, 17 — met**, with the tests the first reviewer named (`tests/test_stdin_windows.py` from `test_eof_returns_the_text` to `test_a_character_device_is_not_read`; the four `test_peek_handle_*`; `test_a_listening_pipe_keeps_waiting`; `test_a_failed_poll_is_refused`; the after-bytes refusals; `test_the_windows_path_is_never_taken_elsewhere`; the end-to-end tests; the documentation).
- **15 — met as written, not exercised.** The three tests that use the real `PeekNamedPipe` exist and are skipped off Windows. CI runs only on Linux, so they run nowhere; the Windows path is **confirmed by simulation only**. A Windows CI job is filed as TCW-207.
- The first reviewer read `tcw/stdin.py`'s Windows path against Design 1–5 and the advisors' decisions (only 109 ends; 536 keeps polling; 233 and others fail; error captured at once with `use_last_error`; binary mode first; never more than the peeked count; monotonic timing, sleeps of at most 20 ms, the gap reset only after bytes, a zero wait peeking once; the direct file read only on Windows; the macOS and Linux pipe path unchanged but for Design 4's refusal) and found no way to block or spin beyond the two the Risks section names.

## Capability records

`capabilities.yaml` declares empty lists, which is right: the records already promise piped text on every platform.

## Findings and what was done

- **Settled in implement round 2:** a Windows file read failing part-way raised `StdinUnreadable` instead of `StdinTruncated` (Design 2). Fixed; the second reviewer found no defect.
- **Noted, not acted on:** on macOS and Linux the after-bytes test fails `os.read` rather than the poll (the same handler); the simulation cannot show the `ctypes` declaration on 64-bit Windows, nor which error each shell's pipe gives at its end. Other timing tests in the two stdin files use the 0.3 s bound with delayed writers and passed in every full run; they could flake on a heavily loaded machine.

## Autonomous decisions

- The first reviewer offered its finding as a fold-in or a rejection; it was folded in (implement round 2), and round 2 reviewed by a second reviewer rather than by its author. Verdict recorded by the coordinating session in the requester's absence (autonomous run authorised by Brian on 2026-12-15).
