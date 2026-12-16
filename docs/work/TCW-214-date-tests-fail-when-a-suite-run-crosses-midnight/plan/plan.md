# Plan — Date tests fail when a suite run crosses midnight

All work in the worktree `/Users/brian/Projects/TCW-wt-tests`, branch
`fix/TCW-215` (shared with TCW-215 and TCW-96), using its own virtual
environment.

## Steps

1. **One place the backend asks the date.**
   - Change `tcw/work/fs_backend.py`: add a module-level `today() -> date`
     returning `date.today()`; `FsWorkBackend.__init__`'s `today` argument
     defaults to None, and None means "call the module's `today` each time"
     (`self.today = today or (lambda: today_module_function())`, written so
     the lookup happens at call time).
   - Add to `tests/work/test_fs_backend.py`:
     `test_the_backend_asks_today_when_it_names` — a backend made without
     `today`, then `monkeypatch.setattr(fs_backend, "today", ...)` to a fixed
     date, then `create`; the folder carries the fixed date.
   - Done when: that test passes and `tests/work/test_fs_backend.py` passes.

2. **One day for the run, and the pin.**
   - Create `tests/day.py`: `TODAY_DATE = date.today()` (the day the run
     started), `TODAY = TODAY_DATE.isoformat()`, and
     `days_across(call)`: runs `call()`, returns `(result, {day before,
     day after})` as ISO texts.
   - Change `tests/conftest.py`: autouse fixture `_one_day_per_run`
     replacing `tcw.work.fs_backend.today` with `lambda: TODAY_DATE`.
   - Change the in-process files to import `TODAY` from `tests.day` and
     drop their own: `tests/test_state_files.py`,
     `tests/work/test_cli_config.py`, `tests/work/test_cli_items.py`,
     `tests/work/test_full_identifiers.py`,
     `tests/work/test_git_state_unchanged.py`,
     `tests/work/test_review_findings.py`, and (added at implement)
     `tests/work/test_nested_items.py`, whose tests computed the day
     themselves. Remove the unused one from
     `tests/work/test_cli_surface.py`.
   - Done when: those files pass, and spec criterion 2's mutation holds: with
     the fixture changed to return `TODAY_DATE + timedelta(days=1)` and each
     file's `TODAY` left as is, they fail; with both `TODAY` in
     `tests/day.py` and the pin moved one day, they pass (both run once by
     hand and recorded).

3. **Separate processes read the day from the output.**
   - `tests/work/test_cli_installed.py`: drop its `TODAY`;
     `test_new_prints_exactly_the_slug` and `test_piped_text_is_the_request`
     run the command through `days_across`, take the day from the printed
     slug, assert it is one of the two, and use it for the folder.
   - `tests/test_cli_contract.py`: drop its `TODAY`;
     `test_naming_an_item` and `test_the_writing_work_commands_in_a_project`
     take the day from the slug `new` printed (a rename keeps the day);
     `test_the_identity_flags_in_a_project` matches the printed slug with a
     date pattern and checks the day with `days_across`.
   - Done when: both files pass, and `grep -rn "date.today()" tests/` lists
     only `tests/day.py` and `tests/migrate/record_3x_listings.py` (spec
     criterion 1).

4. **Documentation Sync** (one block, with the `documentation-sync` skill):
   - `docs/changelogs/upcoming/TCW-214-date-tests-fail-when-a-suite-run-crosses-midnight.md`
     (**Any-Code-Change**): `## Internal` for `today()`, `tests/day.py` and
     the pin.
   - **Public-API**: does not fire; `tcw work new` names folders as before.
   - **Contributor-Workflow-Change**: does not fire; `tests/day.py`'s own
     docstring says to import it, and spec criterion 1's grep is how a
     reviewer finds a stray one. (`CONTRIBUTING.md` is also being edited by
     TCW-238 on another machine.)
   - All other entries: do not fire.

## Verification

- An actual run across midnight is not made; step 2's mutation is the
  stand-in, as the spec says.
- One manual `tcw work new` in a scratch project, printing today's date
  (the QA plan's scenario 1), at implement.
- The full suite as CI runs it, once for the branch, at review.
