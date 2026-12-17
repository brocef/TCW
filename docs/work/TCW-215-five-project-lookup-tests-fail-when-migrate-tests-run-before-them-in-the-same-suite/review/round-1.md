---
verdict: accepted
judges: 2
---

# Review round 1

**Who reviewed.** The change in implement round 1 was reviewed by two
separate read-only adversarial reviews (their findings and how each was
answered are in `review/handoff-20261216T231512Z.md` and implement round 2).
A third read-only reviewer was started on the round 2 fixes and the merge of
`origin/main`, but it delivered no report, so **the author reviewed round 2's
fixes**, reading them afresh against the spec below.

**Checks run just now** (worktree `TCW-wt-tests`, branch `fix/TCW-215`):

- Full suite as CI runs it: bare `pytest` (no `-n`) from the worktree root, with the worktree's `.venv/bin` first on `PATH`, at `256302fdc` (which includes the merge of `origin/main`, `c226d8c62`): **`10054 passed, 199 skipped in 1360.87s (0:22:40)`**, exit 0.
- `documentation-sync`: Any-Code-Change fires (`tcw/migrate/execute.py`);
  `docs/changelogs/upcoming/TCW-215-….md` answers it and now gives the right
  count (nine tests). No other entry fires: nothing a user sees changes, so
  there is no release note.

## Acceptance criteria

1. **Met.** `pytest -q tests/migrate/test_stale_progress_advice.py tests/test_project_lookup.py`:
   `120 passed, 38 skipped`. The spec's "all 85" was the count before
   `origin/main` was merged; the files have grown since, and none fails.
2. **Met.** `pytest -q tests/migrate/ tests/test_project_lookup.py`:
   `564 passed, 40 skipped`.
3. **Met.** `tests/migrate/test_check_after_command.py` has
   `test_check_after_leaves_no_command_open` and
   `test_check_after_keeps_a_command_open` (state still open, without the
   marker put in before), plus, from review,
   `test_check_after_that_raises_leaves_no_command_open`, which covers the
   `finally`. `3 passed`. Removing the `try`/`finally` by hand turned the
   new test red (implement round 2).
4. **Met.** Recorded in implement round 1: with `check_after` put back to
   `main`'s body, the guard failed the seven stale-progress tests with its
   message. The two in `tests/migrate/test_migrate_execute.py` were seen
   failing the same way at spec; the changelog now counts all nine.
5. **Met.** The full-suite line above, with the guard
   `_no_command_left_open` in `tests/conftest.py`.

## Code read against the spec

- `tcw/migrate/execute.py` `check_after` (after the merge): notes whether a
  command was open, ends and begins one inside `try`, runs `_check_after`,
  and in `finally` ends the command only when none was open on entry.
  `_remove_emptied` just above it is main's version (`rmdir`, then
  `retry_read_only` on `PermissionError`); the merge had no conflict and lost
  nothing from either side.
- Decided, not changed: `check_after` tests only `command_state() is None`,
  not `project._OPEN` as well. They differ only when a store-level command is
  open without the configuration one, which no caller does, and neither rule
  is right in that case.

## Records

`capabilities.yaml` lists nothing new, changed or removed, as the spec says:
this is a test-reliability fix with no user-facing behavior.

## Findings from the earlier reviews

All four were answered in implement round 2 (`256302fdc`): the changelog
count, plan step 1's wording, the test for the `finally`, and the
`_OPEN` decision above. None is open.
