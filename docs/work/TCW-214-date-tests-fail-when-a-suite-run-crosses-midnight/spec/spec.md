# Spec — Date tests fail when a suite run crosses midnight

## Capability changes

None. `tcw work new` still names an item's folder by the day it runs on; only
the tests, and the one place the filesystem backend asks for that day, change.

## Reproduction

Reported by TCW-166's review round 1: a full bare-`pytest` run that started on
2026-12-15 and ended on 2026-12-16 gave 23 failures in
`tests/test_state_files.py` and six files under `tests/work/`. For example
`test_a_second_new_the_same_day_is_refused` expected the folder
`2026-12-15-add-a-widget` and the command made `2026-12-16-add-a-widget`.
Rerun after midnight, the same files passed (114).

Not reproduced by waiting for midnight. It is reproduced by making the
command's day differ from the test's: with the backend's day moved one day on
(a temporary `monkeypatch` of `FsWorkBackend`'s `today` default),
`tests/work/test_cli_items.py` fails at the same assertion
(`tests/work/test_cli_items.py:61`). The plan records the exact command.

## Problem

Each affected test file computes the day once, when pytest imports it:
`TODAY = date.today().isoformat()` at `tests/test_state_files.py:17`,
`tests/work/test_cli_config.py:19`, `tests/work/test_cli_installed.py:24`,
`tests/work/test_cli_items.py:24`, `tests/work/test_full_identifiers.py:25`,
`tests/work/test_git_state_unchanged.py:19`,
`tests/work/test_review_findings.py:17`, and also
`tests/test_cli_contract.py:44` (not among the 23, but it computes the day
the same way and would fail the same way if its tests ran after midnight);
`tests/work/test_cli_surface.py:16` computes it and never uses it.

The command computes it again when it makes the folder:
`FsWorkBackend.create` names it `f"{self.today().isoformat()}-{words}"`
(`tcw/work/fs_backend.py:358`), and `self.today` is `date.today` unless a
caller passes another (`tcw/work/fs_backend.py:273`, `284`); the CLI never
does (`tcw/work/open.py:141`, `154`). Collection happens at the start of the
run, so any test that makes an item after midnight disagrees with the day its
file computed before it. Two files imported on either side of midnight can
even disagree with each other.

The tests run the command in two ways:

- **in the same process** (`tcw.cli.main`, through each file's `tcw` fixture):
  `test_state_files.py`, `test_cli_config.py`, `test_cli_items.py`,
  `test_full_identifiers.py`, `test_git_state_unchanged.py`,
  `test_review_findings.py`;
- **as a separate process**: `tests/work/test_cli_installed.py:34-42` and
  `tests/test_cli_contract.py:138-142`.

**The sweep.** `grep -rn "date.today\|datetime.now" tests/` finds these nine
files; `tests/work/test_nested_items.py:174-241`, which computes the day
inside its tests, after the command (added at implement: the spec's first
sweep missed it, see implement round 1), and so is wrong after the pin; and
three that are already safe: `tests/work/test_fs_backend.py:22`
pins its own date (`today=lambda: TODAY`); `tests/work/jira/scenario.py:87`,
`236` uses the time only to make a unique name; and
`tests/migrate/record_3x_listings.py:138` is a recording script, not a test.
In `tcw/`, `date.today` is read only at `tcw/work/fs_backend.py:273`; the
clock (`datetime.now`) is read for comment and handoff stamps
(`tcw/work/fs_backend.py:285`, `tcw/work/layout.py:206`), which no test
compares with a value of its own computed earlier (checked by the same grep).

## Goals

1. A suite run that crosses midnight gives the same result as one that does
   not.
2. Every in-process test and the command it runs agree on one day, fixed for
   the whole run.
3. The tests that run `tcw` as a separate process read the day the command
   used from what it printed, and check that it is the day the command ran
   on (the day before or after the call).
4. `tcw work new` run for real still uses today's date.

## Non-goals

- A way for a user to choose the date an item is created on.
- Tests that compare comment or handoff times; none compares one with a time
  it computed earlier.

## Design

1. **The one place the backend asks the date.** `tcw/work/fs_backend.py`
   gains a module-level function `today()` returning `date.today()`, and
   `FsWorkBackend` defaults to calling it (looked up when called, not bound
   when the backend is made), so a test can replace it for the whole module.
   The `today` argument stays, with the same meaning.
2. **One day for the run.** A test helper module, `tests/day.py`, holds
   `TODAY`, the day the run started, as a `date` and as text. Every test file
   that names today's folder imports it instead of computing its own.
3. **The in-process command sees that day.** An autouse fixture in
   `tests/conftest.py` replaces `tcw.work.fs_backend.today` with one
   returning `TODAY`, for every test.
4. **Separate processes.** The helper module also gives the days a call ran
   across (the day before it and the day after it); the two subprocess files
   take the day from the slug the command printed and check that it is one
   of them, then use it for the rest of the test.

## Abstraction litmus test

No new operation. The date a new item is named with is a filesystem-backend
detail (`FsWorkBackend.create`); the Jira backend names an item by its ticket
key. Design 1 only moves where that detail asks the clock.

## Use cases

None of UC-1 to UC-8 or S-1 to S-12 changes: no command behaves differently,
and no file, key or output changes. S-12 (operating system): the fix uses
nothing that differs between systems. Checklist questions 1-9 do not apply,
for that reason; 10: the separate-process tests still run the real clock, so
the real behavior stays tested.

## Acceptance criteria

1. No test file under `tests/` computes today's date at import time except
   `tests/day.py` (`grep -rn "date.today()" tests/` lists only
   `tests/day.py`, and `tests/migrate/record_3x_listings.py`, which is not a
   test).
2. With the pinned day moved one day away from the real one (the
   reproduction's step), the in-process files listed in Problem pass,
   because the test and the command agree; with the pin removed and the
   backend's day moved, `tests/work/test_cli_items.py` fails (the mutation
   check that the pin is what makes them agree).
3. `tests/work/test_cli_installed.py` and the `fx` tests of
   `tests/test_cli_contract.py` that name today's folder check the day the
   command printed against the days the call ran across, not a day computed
   at import.
4. A test shows that `FsWorkBackend` without a `today` argument calls
   `tcw.work.fs_backend.today` at the moment it names a folder.
5. The full suite, run as CI runs it, passes.

### Coverage

| #   | Design 1 (`today()`)                         | Design 2 (`tests/day.py`)  | Design 3 (the pin)                          | Design 4 (separate processes)                                    |
| --- | -------------------------------------------- | -------------------------- | ------------------------------------------- | ---------------------------------------------------------------- |
| 1   | n/a: a grep of `tests/`                      | the grep                   | n/a: a grep of `tests/`                     | the grep                                                         |
| 2   | the backend's day moved through `today`      | the files import `TODAY`   | the mutation with the pin removed           | n/a: `tests/work/test_cli_installed.py:34` runs a new process, which the pin cannot reach |
| 3   | n/a: the child process uses the real clock   | `days_across`              | n/a: as above                               | `test_new_prints_exactly_the_slug`, `test_piped_text_is_the_request`, `test_the_identity_flags_in_a_project` (with `days_across`); `test_naming_an_item` and `test_the_writing_work_commands_in_a_project` take the day from `new`'s slug and check that a rename keeps it |
| 4   | `test_the_backend_asks_today_when_it_names`  | n/a: no test helper used   | n/a: the test replaces `today` itself       | n/a: in-process                                                  |
| 5   | full suite                                   | full suite                 | full suite                                  | full suite                                                       |

## Risks

- **A test relying on the real date in-process.** With the pin, an
  in-process test sees the day the run started even after midnight. Any test
  that compares a created folder with `date.today()` computed at the time
  would then fail after midnight; criterion 1's grep finds none.
- **Merges.** Several test files change; other open branches that add tests
  with their own `TODAY` will need to import `tests/day.py` instead, and
  criterion 1's grep finds any that slip in.
