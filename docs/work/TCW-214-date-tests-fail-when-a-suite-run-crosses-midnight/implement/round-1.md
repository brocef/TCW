# Implement round 1

Done on branch `fix/TCW-215` in the worktree `TCW-wt-tests`, with TCW-215 and
TCW-96, in commit `31e56c93c`.

## What was done

1. **Plan step 1.** `test_the_backend_asks_today_when_it_names` was added to
   `tests/work/test_fs_backend.py` first; it failed with
   `AttributeError: … has no attribute 'today'`. Then
   `tcw/work/fs_backend.py` gained `today()` and `_today_now()`, and
   `FsWorkBackend`'s `today` defaults to None, meaning `_today_now`, which
   looks `today` up when called. The test replaces `today` after building
   the backend, so it would fail if the lookup were bound at construction.
   `tests/work/test_fs_backend.py`: 50 passed.
2. **Plan step 2.** `tests/day.py` (`TODAY_DATE`, `TODAY`, `DAY`,
   `days_across`); `_one_day_per_run` in `tests/conftest.py`; the in-process
   files import `TODAY` from `tests.day`. `tests/work/test_nested_items.py`
   was added to the list (below). Mutation checks, on the seven in-process
   files:
   - the pin one day ahead of the tests' `TODAY`: **25 failed, 105 passed**,
     for example `tests/work/test_cli_items.py` at the slug assertion — the
     reported defect;
   - `TODAY` in `tests/day.py` and the pin both one day ahead of the real
     date: **130 passed** — the tests and the command agree whatever the
     clock says.
3. **Plan step 3.** `tests/work/test_cli_installed.py` and
   `tests/test_cli_contract.py` take the day from what the separate process
   printed. The two `test_cli_installed` tests still compare the whole
   output, against each day `days_across` returns. In `test_cli_contract`,
   the rename tests take the day from the slug `new` printed (a rename keeps
   it); the identity-flag test matches the slug with a date pattern and
   checks the day with `days_across`. `grep -rn "date.today()" tests/` now
   lists only `tests/day.py` and `tests/migrate/record_3x_listings.py`
   (criterion 1).
4. **QA scenario 1, by hand.** In a scratch project,
   `tcw work new "Something"` printed `qa.work/2026-12-16-something`;
   `date +%F` printed `2026-12-16`.
5. **Documentation Sync.** `docs/changelogs/upcoming/TCW-214-….md`
   (Any-Code-Change). No other entry fires.

## Test results (run just now)

- The eleven affected files (the nine named in the spec,
  `tests/work/test_nested_items.py` and `tests/work/test_fs_backend.py`):
  356 passed.
- Full suite as CI runs it, at `31e56c93c`: **9995 passed, 139 skipped**.

## What the plan or spec got wrong

- **The spec's sweep missed `tests/work/test_nested_items.py`.** Its grep
  listed the file, but it was dismissed without being read. Its tests
  computed `date.today()` inside the test, after the command: correct
  without the pin, wrong with it once a run crosses midnight. It now uses
  `TODAY`. The spec's sweep paragraph and plan step 2 were corrected to say
  so.

## Records changed

None.

## Rejections answered

None; this is the first round.
