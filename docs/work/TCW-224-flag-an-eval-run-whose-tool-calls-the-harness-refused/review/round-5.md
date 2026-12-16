---
verdict: accepted
judges: 5
---

# Review round 5

**Who reviewed.** A separate read-only reviewer agent (`tcw:reviewer`),
which wrote none of the code, judging implement round 5 at `6c8b3565`. It
read the generic `tcw work stage prompt review` (102 lines). The session
that wrote the code wrote this record from its report.

## Checks

- **`git diff bcb02da5..HEAD --stat`:** no product code changed. The round
  touches only:
  - the changelog entry;
  - the release-note entry;
  - `implement/round-5.md`;
  - `tests/test_child_output_encoding.py`.
- **Touched tests:** `38 passed`. The new tests passed ten runs in a row
  under `-n 4`.
- **`tcw validate`:** `0 errors, 0 warnings, 0 unresolved`.
- **Prettier:** passes on the changed Markdown.
- **Mutants**, checked in a `git archive` copy that `tcw` was confirmed to
  import from. Each turned exactly its own test red, for the reason it
  names:
  - stdout decoded with `replace`: `DID NOT RAISE _GitFailed`;
  - stderr decoded strictly: `UnicodeDecodeError`;
  - `core.sshCommand` decoded strictly: `GIT_SSH_COMMAND` was set.
- **The suite, as CI runs it:** bare `pytest` (`-n 8`) on Windows 11, at
  round 4's code, which round 5 leaves unchanged:
  `669 failed, 9215 passed, 167 skipped`. No test fails there that passes on
  `main`, apart from the 79 in `tests/test_convert_records.py` and
  `tests/test_project_provision.py`, which `main` cannot load on Windows
  (TCW-207 covers running the suite on Windows in CI).
- **`documentation-sync`:** the entries were checked by hand against
  `tcw work docs`.
  - These fire and are written: Any-Code-Change (the changelog entry),
    Public-API (the release note) and Project-Setup-Change
    (`docs/development/use-cases.md` S-12).
  - No other entry fires: no guide, skill or README describes process
    groups or output encoding.

## Round 4's findings

All three are resolved:

1. **Missing tests.** Three new tests run on real git. The two clone calls'
   `errors="replace"` stays untested, which is acceptable because that
   output is only shown, and round 5 says so.
2. **The hook bullet.** It now matches what Python 3.12 does on Windows.
3. **The git bullet.** Reworded, and it now names the right calls.

The PowerShell note now limits itself to captured output.

## Acceptance criteria

1–7, 9 (as the spec's note frames it) and 10 are met. 8 was met on the Mac in
round 1.

## Findings

1. **Info.** The changelog says a path that is not UTF-8 "is refused by
   name", but the message gives the reason and not the path. "Refused,
   saying why" would be exact.
2. **Info.** `test_a_users_ssh_command_that_is_not_utf8_is_still_theirs`
   isolates the global git config but not the system one
   (`GIT_CONFIG_NOSYSTEM`). On a machine whose system config sets
   `core.sshCommand`, the test would pass whatever the code did.
