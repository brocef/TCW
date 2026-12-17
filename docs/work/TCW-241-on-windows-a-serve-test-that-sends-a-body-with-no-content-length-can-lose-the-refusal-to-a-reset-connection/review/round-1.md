---
verdict: accepted
judges: 1
---

# Review round 1

**Who reviewed.** Implement round 1 was reviewed by a fresh read-only
reviewer subagent, given the `tcw:reviewer` instructions and the review
stage text. The first reviewer was stopped by the pause before it reported.
The verdict is written by the session that resumed the item, which is not the
session that wrote the change. The lifecycle is worked by hand because
`tcw work` has no Jira credentials on this machine.

**Checks run just now**, at `9636f4a3` in the worktree
`C:/Users/brian/Projects/tcw-wt/sweep`, using its own `.venv`:

- Full suite as CI runs it: bare `pytest`, no `-n`, from the worktree root:
  **`1 failed, 10050 passed, 196 skipped in 2451.61s (0:40:51)`**.
  - The one failure was
    `tests/test_shipped_prompts.py::test_the_wheel_carries_exactly_the_prompts_and_procedures`.
  - It was environmental. The test runs `python -m pip wheel`, and the
    worktree's venv was created by uv, so it had no pip (`No module named pip`).
  - After `python -m ensurepip` in that venv, the test passed on its own:
    `1 passed in 4.31s`.
  - The change touches no packaging, prompts or `tcw/` code.
- The changed test on its own: `1 passed in 0.89s`. It also passed 20 of 20
  times in a loop while the full suite ran.
- `documentation-sync`: only Any-Code-Change fires, and
  `docs/changelogs/upcoming/TCW-241-….md` records the change under
  `## Internal`. Public-API does not fire, since nothing a user sees changes,
  so there is correctly no release note. No other entry fires.

## Acceptance criteria

1. **Met.** `connection.send(...)` is gone. The test sends the headers, calls
   `endheaders()` and then `getresponse()`. It passes on Windows (above).
2. **Met.**
   - Implement round 1 records the mutation: a server that reads one byte
     before refusing made the test raise `TimeoutError` after 10.5 s.
   - Re-checked by reading the code:
     - `tcw/serve/server.py:381-382` refuses without reading, and nothing
       there sets a socket timeout.
     - The client sends no body and keeps its socket open, so a read on the
       server would block until the client's 10 s timeout.
     - The new `< 5` s assertion also catches a shorter wait.
3. **Met.**
   - Implement round 1 records 40 of 40 passes alongside the full suite at
     `-n 10`.
   - This review saw 20 of 20 passes alongside a serial full-suite run.
4. **Met.** The changelog entry above.

## Beyond the spec

Nothing. The docstring explains why no body is sent, and the timing assertion
is the one the spec's design asks for.

## Records

`capabilities.yaml` lists nothing, which is right for a change to one test.
