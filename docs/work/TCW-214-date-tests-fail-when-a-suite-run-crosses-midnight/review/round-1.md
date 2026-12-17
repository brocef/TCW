---
verdict: accepted
judges: 2
---

# Review round 1

**Who reviewed.** Implement round 1 was reviewed by two separate read-only
adversarial reviews (findings in `review/handoff-20261216T231512Z.md`). A
third reviewer was started on round 2's fix but delivered no report, so
**the author reviewed round 2's fix**, reading it afresh against the spec.

**Checks run just now:**

- Full suite as CI runs it: bare `pytest` (no `-n`) from the worktree root, with the worktree's `.venv/bin` first on `PATH`, at `256302fdc` (which includes the merge of `origin/main`, `c226d8c62`): **`10054 passed, 199 skipped in 1360.87s (0:22:40)`**, exit 0.
- `documentation-sync`: Any-Code-Change fires (`tcw/work/fs_backend.py`);
  `docs/changelogs/upcoming/TCW-214-….md` answers it. No other entry fires.

## Acceptance criteria

1. **Met.** `grep -rn "date.today()" tests/` lists `tests/day.py` and
   `tests/migrate/record_3x_listings.py` only (the latter is a recording
   script, not a test, as the criterion allows).
2. **Met.** Both directions were checked by hand and recorded in implement
   round 1 (the pinned day moved: the in-process files pass; the pin removed
   and the backend's day moved: `tests/work/test_cli_items.py` fails).
   `tests/work/test_cli_items.py` with the pin in place passes now
   (`89 passed` with `test_fs_backend.py` and `test_cli_installed.py`).
3. **Met.** `tests/work/test_cli_installed.py` and the `fx` tests of
   `tests/test_cli_contract.py` that name today's folder use `days_across`
   and check the printed day against it; review found two
   (`test_naming_an_item`, `test_the_writing_work_commands_in_a_project`)
   that could not fail on the date, and round 2 fixed them. With
   `fs_backend.today()` changed by hand to return 2001-01-01, both failed on
   the new assertion; restored, both pass. The coverage table now matches.
4. **Met.** `tests/work/test_fs_backend.py`
   `test_the_backend_asks_today_when_it_names` passes (in the 89 above).
5. **Met.** The full-suite line above.

## Records

`capabilities.yaml` lists nothing; no user-facing behavior changes.
